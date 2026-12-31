"""EN locale content discovery and metadata.

EN pages are translated derivatives of the RU pages written by
scripts/build_english_course.py — same filenames, same page order, just under
site/en/chapters/chapter-NN/ instead of site/chapters/glava-NN/ (and
correspondingly for front matter/projects). There is no EN equivalent of
data/chapters.json (RU's canonical chapter metadata source), so this reuses
locale_ru's own page discovery purely for page identity (slugs, filenames,
ordering — all locale-neutral) and rewrites the site path prefix; EN titles
are read back from the already-translated EN HTML itself (each page's own
<h1>, via book_shared.extract_page_title), never re-derived independently,
so the book can never drift from what an EN reader actually sees on the page.

Contains only what docs/contracts/BOOK-BUILD-PIPELINE-CONTRACT.md section 4
permits a language edition to contribute — no rendering, packaging, or
pagination logic.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

import book_shared as bs
from build_english_course import FRONT_MATTER_NAMES

from book_pipeline import locale_ru
from book_pipeline.config import BookLocaleConfig, ProjectEntry

ROOT = Path(__file__).resolve().parent.parent.parent
SITE = ROOT / "site" / "en"

BOOK_TITLE = "Python from Scratch"
BOOK_SUBTITLE = "programming, graphics, apps and games"
BOOK_AUTHOR = "Siergej Sobolewski"
BOOK_AUTHOR_ROLE = "Software & AI Engineer, founder of Cartesian School"
BOOK_DESCRIPTION = (
    "A book for beginners: Python 3.14, Turtle graphics, Tkinter apps, "
    "Pygame games, and building websites with Flask."
)
SITE_URL_DISPLAY = "cartesianschool.org"

RIGHTS_HOLDER = "Siergej Sobolewski / Cartesian School"
CONTENT_LICENSE_NAME = (
    "Creative Commons Attribution-NonCommercial-ShareAlike 4.0 "
    "International (CC BY-NC-SA 4.0)"
)
CONTENT_LICENSE_URL = "https://creativecommons.org/licenses/by-nc-sa/4.0/deed.en"

RIGHTS_NOTICE_PLAIN = (
    f"© {RIGHTS_HOLDER}. "
    f"Book text and original teaching materials: {CONTENT_LICENSE_NAME}. "
    f"{CONTENT_LICENSE_URL} "
    "Source code — including code snippets and listings in the book text, not "
    "only separate projects and scripts — unless stated otherwise, is "
    "available under the MIT license."
)

RIGHTS_NOTICE_PARAGRAPHS_HTML = (
    f"<p>© {RIGHTS_HOLDER}</p>"
    "<p>Book text and original teaching materials: "
    f'<a href="{CONTENT_LICENSE_URL}">{CONTENT_LICENSE_NAME}</a>.</p>'
    f"<p>{CONTENT_LICENSE_URL}</p>"
    "<p>Source code — including code snippets and listings in the book text, "
    "not only separate projects and scripts — unless stated otherwise, is "
    "available under the MIT license.</p>"
)


def _en_path(ru_rel_path: str) -> str:
    """chapters/glava-NN/x.html -> chapters/chapter-NN/x.html (relative to
    site/en/); a bare front-matter/x.html gets its EN-named counterpart via
    FRONT_MATTER_NAMES."""
    if ru_rel_path.startswith("chapters/glava-"):
        rest = ru_rel_path[len("chapters/glava-"):]
        num, _, tail = rest.partition("/")
        return f"chapters/chapter-{num}/{tail}"
    if ru_rel_path.startswith("front-matter/"):
        fname = ru_rel_path.split("/", 1)[1]
        return f"front-matter/{FRONT_MATTER_NAMES[fname]}"
    raise ValueError(f"no EN path mapping for {ru_rel_path!r}")


def _extract_title(rel_path: str) -> str:
    return bs.extract_page_title((SITE / rel_path).read_text(encoding="utf-8"))


FRONT_MATTER: list[tuple[str, str]] = [
    (en_rel_path, _extract_title(en_rel_path))
    for en_rel_path in (_en_path(ru_rel_path) for ru_rel_path, _ru_title in locale_ru.FRONT_MATTER)
]


@cache
def chapter_pages(num: int) -> list[tuple[str, str]]:
    return [
        (en_rel_path, _extract_title(en_rel_path))
        for en_rel_path in (_en_path(ru_rel_path) for ru_rel_path, _ru_title in locale_ru.chapter_pages(num))
    ]


def chapter_title(num: int) -> str:
    return chapter_pages(num)[0][1]


def chapter_canonical_url(num: int) -> str:
    return f"/en/chapters/chapter-{num:02d}/index.html"


PROJECT_ENTRIES = [
    ProjectEntry(
        slug=entry.slug,
        title=_extract_title(f"projects/{entry.slug}/index.html"),
    )
    for entry in locale_ru.PROJECT_ENTRIES
]

CONFIG = BookLocaleConfig(
    language="en",
    html_lang="en",
    site=SITE,
    assets_root=locale_ru.SITE,  # site/en/ has no assets of its own; shared verbatim from RU
    book_title=BOOK_TITLE,
    book_subtitle=BOOK_SUBTITLE,
    book_author=BOOK_AUTHOR,
    book_author_role=BOOK_AUTHOR_ROLE,
    book_description=BOOK_DESCRIPTION,
    site_url_display=SITE_URL_DISPLAY,
    rights_holder=RIGHTS_HOLDER,
    content_license_name=CONTENT_LICENSE_NAME,
    content_license_url=CONTENT_LICENSE_URL,
    rights_notice_plain=RIGHTS_NOTICE_PLAIN,
    rights_notice_paragraphs_html=RIGHTS_NOTICE_PARAGRAPHS_HTML,
    chapter_word="Chapter",
    title_page_kicker="PYTHON 3.14 · FROM SCRATCH",
    page_abbrev="P.",
    toc_title="Contents",
    toc_intro_label="Front matter",
    toc_projects_label="Projects",
    toc_reference_label="Reference",
    toc_index_label="Subject index",
    copyright_edition_line="Cartesian School edition, 2026. Python 3.14.",
    copyright_electronic_line=(
        "Electronic edition. The online course, interactive in-browser practice\n"
        f"      and source code of all projects — {SITE_URL_DISPLAY}"
    ),
    projects_intro_html=(
        "<h1>Projects</h1><p>Twelve finished mini-projects with open source "
        "code — from tic-tac-toe to a full-blown space shooter. The source "
        "code and a working version of each are on the course site.</p>"
    ),
    epub_copyright_title="Legal information",
    epub_identifier="cartesian-school-python-from-scratch-2026",
    url_path_prefix="/en",
    index_relpath="subject-index.html",
    pdf_output_path=ROOT / "book" / "pdf" / "python-from-scratch-en.pdf",
    pagination_output_path=ROOT / "data" / "book-pagination-en.json",
    cover_pdf_path=ROOT / "design" / "exports" / "cover_concept_v1_en.pdf",
    epub_output_path=ROOT / "book" / "epub" / "python-from-scratch-en.epub",
    cover_png_path=ROOT / "design" / "exports" / "cover_concept_v1_en.png",
    front_matter=FRONT_MATTER,
    project_entries=PROJECT_ENTRIES,
    chapter_pages=chapter_pages,
    chapter_title=chapter_title,
    chapter_canonical_url=chapter_canonical_url,
)
