"""Regression tests for the print/localization defects fixed after the
"Python od zera" PDF audit.

Each test pins one defect class so it cannot silently return:

* root-absolute ``/assets/...`` images resolving to ``file:///assets/...``
  and degrading to their alt text in both PDFs (279 images in the PL book);
* page-relative RU asset paths breaking once pages are merged;
* unsized ``<svg class="cs-icon">`` web icons (broken headings, a five-file
  directory tree spread over four pages);
* host-installed web fonts (Inter) leaking into layout and embedded fonts;
* the PL website printing RU page numbers;
* the reviewer placeholder shipped in the front matter;
* MT defects in the PL translation memory ("Project:" titles, practice links
  that lost their Markdown target).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import book_shared as bs  # noqa: E402

os.environ.setdefault("FONTCONFIG_FILE", str(bs.FONTCONFIG_POLICY_PATH))

from bs4 import BeautifulSoup  # noqa: E402

from book_pipeline import pdf_adapter  # noqa: E402
from book_pipeline.locales import get_locale  # noqa: E402

TM_PATH = ROOT / "manifest/i18n/content/pl/course_translation_memory.json"


# ---------------------------------------------------------------------------
# Asset resolution
# ---------------------------------------------------------------------------


def test_fetcher_maps_root_absolute_assets_into_the_site_tree() -> None:
    fetcher = pdf_adapter.SiteAssetFetcher(bs.SITE_ASSETS_ROOT)
    mapped = fetcher.map_url("file:///assets/img/logo.png")
    assert mapped == (bs.SITE_ASSETS_ROOT / "assets/img/logo.png").resolve().as_uri()
    assert "assets/img/logo.png" in fetcher.fetched_assets


def test_fetcher_strips_svg_fragment_from_file_urls() -> None:
    fetcher = pdf_adapter.SiteAssetFetcher(bs.SITE_ASSETS_ROOT)
    mapped = fetcher.map_url("file:///assets/icons/cartesian/icons.svg#icon-file")
    assert mapped.endswith("/site/assets/icons/cartesian/icons.svg")


def test_fetcher_refuses_traversal_out_of_the_site_tree() -> None:
    fetcher = pdf_adapter.SiteAssetFetcher(bs.SITE_ASSETS_ROOT)
    with pytest.raises(ValueError, match="escapes the site root"):
        fetcher.map_url("file:///assets/../../etc/passwd")


def test_fetcher_never_uses_the_network_and_records_the_failure() -> None:
    fetcher = pdf_adapter.SiteAssetFetcher(bs.SITE_ASSETS_ROOT)
    with pytest.raises(ValueError):
        fetcher.fetch("https://example.com/image.png")
    assert fetcher.failures and fetcher.failures[0].startswith("https://example.com/image.png")


def test_render_fails_closed_on_a_missing_image() -> None:
    config = get_locale("pl")
    html = "<html><body><img src='/assets/img/does-not-exist.png' alt='x'></body></html>"
    with pytest.raises(RuntimeError, match="failed to load"):
        pdf_adapter.render_document(html, config)


def test_render_honours_html_size_attributes() -> None:
    """presentational_hints: a width/height-attributed logo keeps 28px."""
    config = get_locale("pl")
    html = (
        "<html><body><img id='logo' src='/assets/img/brand/vscode-logo.png' "
        "width='28' height='28' alt=''></body></html>"
    )
    doc = pdf_adapter.render_document(html, config)
    boxes = [doc.pages[0]._page_box]
    widths = []
    while boxes:
        box = boxes.pop()
        element = getattr(box, "element", None)
        if element is not None and element.get("id") == "logo" and type(box).__name__.endswith("ReplacedBox"):
            widths.append(box.width)
        boxes.extend(getattr(box, "children", []) or [])
    assert widths and abs(widths[0] - 28) < 0.5


def test_rewrite_asset_refs_normalizes_page_relative_paths() -> None:
    soup = BeautifulSoup(
        '<div><img src="../../assets/img/a.png"><img src="assets/img/b.png">'
        '<svg><use href="../assets/icons/x.svg#i"></use></svg>'
        '<img src="data:image/png;base64,AA"><img src="https://x.org/assets/c.png">'
        '<a href="../../assets/files/d.zip">d</a></div>',
        "lxml",
    )
    bs.rewrite_asset_refs(soup)
    imgs = [img["src"] for img in soup.find_all("img")]
    assert imgs == ["/assets/img/a.png", "/assets/img/b.png", "data:image/png;base64,AA", "https://x.org/assets/c.png"]
    assert soup.find("use")["href"] == "/assets/icons/x.svg#i"
    assert soup.find("a")["href"] == "../../assets/files/d.zip"


@pytest.mark.parametrize("language", ["ru", "pl"])
def test_every_book_asset_reference_resolves(language: str) -> None:
    from book_pipeline.model import CanonicalBookLoader

    config = get_locale(language)
    full_html, *_ = pdf_adapter.build_full_html(CanonicalBookLoader.load(config), config)
    # Relative resource paths would resolve against the merged document's
    # base URL, not their original page; only root-absolute ones are valid.
    relative = re.findall(r'<(?:img|use|image)\b[^>]*?(?:src|href)="(\.\./[^"]+|assets/[^"]+)"', full_html)
    assert relative == []
    records = bs.referenced_asset_records(full_html)
    assert len(records) > 50


def test_fingerprint_binds_referenced_asset_bytes(tmp_path, monkeypatch) -> None:
    asset = tmp_path / "assets" / "img" / "probe.png"
    asset.parent.mkdir(parents=True)
    asset.write_bytes(b"one")
    monkeypatch.setattr(bs, "SITE_ASSETS_ROOT", tmp_path)
    monkeypatch.setattr(bs, "ROOT", tmp_path)
    html = '<img src="/assets/img/probe.png">'
    first = bs.referenced_asset_records(html)
    asset.write_bytes(b"two")
    second = bs.referenced_asset_records(html)
    assert first[0][0] == second[0][0] == "assets/img/probe.png"
    assert first[0][1] != second[0][1] == hashlib.sha256(b"two").hexdigest()


def test_fingerprint_fails_closed_on_missing_asset() -> None:
    with pytest.raises(FileNotFoundError):
        bs.referenced_asset_records('<img src="/assets/img/does-not-exist.png">')


# ---------------------------------------------------------------------------
# Print stylesheet
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def print_css() -> str:
    return bs.build_print_css(book_title="Any Title", page_abbrev="p.")


def test_unsized_web_icons_are_hidden_in_print(print_css: str) -> None:
    assert "svg.cs-icon { display: none; }" in print_css


def test_raster_figures_are_capped(print_css: str) -> None:
    assert "figure img { width: auto !important; max-width: 100% !important;" in print_css
    assert "max-height: 50mm" in print_css


def test_tall_diagrams_are_clamped_to_the_text_block(print_css: str) -> None:
    assert "figure svg[data-diagram] { max-height: 120mm; max-width: 112mm;" in print_css


def test_web_code_result_rows_are_laid_out_as_blocks(print_css: str) -> None:
    assert 'div[style^="display:flex;gap:"][style*="flex-wrap:wrap"] { display: block !important; }' in print_css


def test_chapter_section_list_is_a_compact_toc_not_boxed_cards(print_css: str) -> None:
    rule = re.search(r"\.section-item \{([^}]*)\}", print_css).group(1)
    assert "border-bottom: 1px dotted" in rule
    assert "border-radius" not in rule
    assert "padding: 5pt 7pt" not in rule


# ---------------------------------------------------------------------------
# Fontconfig policy
# ---------------------------------------------------------------------------


def test_fontconfig_policy_rejects_web_font_families() -> None:
    policy = bs.FONTCONFIG_POLICY_PATH.read_text(encoding="utf-8")
    for family in ("Inter", "Sora", "JetBrains Mono"):
        assert f"<string>{family}</string>" in policy
    assert bs.validate_fontconfig_policy()["sha256"] == bs.FONTCONFIG_POLICY_SHA256


@pytest.mark.skipif(shutil.which("fc-match") is None, reason="fc-match not installed")
@pytest.mark.parametrize("family", ["Inter", "Sora", "JetBrains Mono"])
def test_web_font_names_resolve_to_the_pinned_set(family: str) -> None:
    env = {**os.environ, "FONTCONFIG_FILE": str(bs.FONTCONFIG_POLICY_PATH)}
    result = subprocess.run(["fc-match", "-f", "%{family}", family], capture_output=True, text=True, env=env, check=True)
    assert family not in result.stdout.split(",")


# ---------------------------------------------------------------------------
# PL website page numbers come from the PL PDF
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def build_polish_course():
    import build_polish_course as module

    return module


def _pagination() -> dict:
    return {
        "total_pages": 1730,
        "chapters": {f"{n:02d}": {"start_page": 100 + n} for n in range(1, 25)},
        "pages": {"/pl/chapters/rozdzial-20/20-01-a.html": 1301},
    }


def test_localize_book_pagination_rewrites_every_ru_page_number(build_polish_course) -> None:
    document = (
        '<div class="chapter-num"><img src="/x.svg"/>ROZDZIAŁ 20 · STRONA 1318</div>'
        '<a class="section-item" href="/pl/chapters/rozdzial-20/20-01-a.html"><span><span class="si-num">20.1</span>A</span><span class="si-page">1320</span></a>'
        '<a class="section-item" href="/pl/chapters/rozdzial-20/20-01-a.html#x"><span><span class="si-num"></span>Sub</span></a>'
        '<a class="section-item" href="/pl/chapters/rozdzial-20/20-02-b.html"><span><span class="si-num">20.2</span>B</span><span class="si-page">1321</span></a>'
        '<div class="about-stat about-stat--pages">\n<span class="about-stat__code">BOOK / PDF</span>\n'
        '<div class="about-stat__number-zone"><div class="num">1767</div></div>\n'
        '<div class="about-stat__copy"><div class="lbl">Stron w książce</div></div>\n</div>'
    )
    out = build_polish_course.localize_book_pagination(document, _pagination())
    assert "ROZDZIAŁ 20 · STRONA 120" in out and "1318" not in out
    assert '<span class="si-page">1301</span>' in out and "1320" not in out
    # A section whose page is unknown loses the number instead of keeping RU's.
    assert "1321" not in out and "20-02-b.html" in out
    assert '<div class="num">1730</div>' in out and "1767" not in out


def test_published_pl_openers_match_the_pl_pdf(build_polish_course) -> None:
    pagination = build_polish_course.load_pl_pagination()
    for number in range(1, 25):
        chapter = pagination["chapters"][f"{number:02d}"]
        opener = ROOT / "site" / chapter["url"].lstrip("/")
        text = opener.read_text(encoding="utf-8")
        assert f"ROZDZIAŁ {number} · STRONA {chapter['start_page']}" in text
    home = (ROOT / "site/pl/index.html").read_text(encoding="utf-8")
    assert f'<div class="num">{pagination["total_pages"]}</div>' in home


# ---------------------------------------------------------------------------
# Content: reviewer placeholder, PL translation memory
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "scripts/build_front_matter.py",
        "site/front-matter/o-tehnicheskom-recenzente.html",
        "site/pl/front-matter/o-recenzencie-technicznym.html",
    ],
)
def test_reviewer_placeholder_is_not_published(path: str) -> None:
    text = (ROOT / path).read_text(encoding="utf-8")
    for marker in ("Открытый пункт", "Otwarty punkt", "Product Owner"):
        assert marker not in text


@pytest.fixture(scope="module")
def translation_memory() -> dict:
    return json.loads(TM_PATH.read_text(encoding="utf-8"))


def test_generic_project_word_is_polish_projekt(translation_memory: dict) -> None:
    entries, sources = translation_memory["entries"], translation_memory["sources"]
    offenders = [
        (sources[key], target)
        for key, target in entries.items()
        if re.match(r"^(?:Домашний |Мини-)?[Пп]роект", sources[key])
        and re.match(r"^(?:Home |Mini[ -])?Project", target)
    ]
    assert offenders == []


def test_notebook_practice_links_keep_their_markdown_target(translation_memory: dict) -> None:
    entries, sources = translation_memory["entries"], translation_memory["sources"]
    link = re.compile(r"^Практика к разделу \[«.+?»\]\((?P<url>[^)\s]+)\)")
    broken = []
    for key, source in sources.items():
        match = link.match(source)
        if match and f"]({match.group('url')})" not in entries[key]:
            broken.append(entries[key])
    assert broken == []
