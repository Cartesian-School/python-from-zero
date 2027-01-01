#!/usr/bin/env python3
"""Build the complete English web course from canonical RU outputs and EN resources.

The repository's historical builders render one complete RU document at a time.
This adapter is the locale boundary for those builders: human-facing strings are
resolved through a committed translation memory, while code, identifiers and
machine-readable payloads are retained verbatim.  ``site/en`` and localized
notebooks are delivery artifacts, never translation sources.

``--collect`` updates the translation memory with untranslated source strings.
It never runs in production.  A normal invocation is entirely offline and
fails closed when a visible source string has no EN resource.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup, Comment, NavigableString

sys.path.insert(0, str(Path(__file__).resolve().parent))

from localization import source_hash

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
EN_ROOT = SITE / "en"
TM_PATH = ROOT / "manifest/i18n/content/en/course_translation_memory.json"
IDENTIFIERS_PATH = ROOT / "manifest/i18n/en_identifiers.json"
ROUTES_PATH = ROOT / "manifest/i18n/routes.json"
PRACTICE_MANIFEST = ROOT / "manifest/practice_manifest.json"

CYRILLIC = re.compile(r"[\u0400-\u04ff]")
SKIP_TEXT_PARENTS = {"code", "pre", "script", "style"}

# Russian-transliterated identifiers in code examples are renamed to English
# in the EN edition only; the RU source keeps its own names.  The map is a
# committed resource so prose (translation memory), theory code copied from
# RU pages and localized notebooks all use the same names.
_IDENTIFIER_MAP: dict[str, str] | None = None
_IDENTIFIER_RE: re.Pattern[str] | None = None


def _rename_identifiers(text: str) -> str:
    global _IDENTIFIER_MAP, _IDENTIFIER_RE
    if _IDENTIFIER_MAP is None:
        _IDENTIFIER_MAP = json.loads(IDENTIFIERS_PATH.read_text(encoding="utf-8"))
        keys = sorted(_IDENTIFIER_MAP, key=len, reverse=True)
        _IDENTIFIER_RE = re.compile(r"\b(?:" + "|".join(map(re.escape, keys)) + r")\b")
    assert _IDENTIFIER_RE is not None
    return _IDENTIFIER_RE.sub(lambda match: _IDENTIFIER_MAP[match.group(0)], text)
TRANSLATED_ATTRIBUTES = ("alt", "title", "aria-label", "aria-description", "placeholder", "data-label")
FRONT_MATTER_NAMES = {
    "vvedenie.html": "introduction.html",
    "ob-avtore.html": "about-author.html",
    "o-tehnicheskom-recenzente.html": "about-technical-reviewer.html",
    "litsenziya.html": "license.html",
}


@dataclass(frozen=True)
class PagePair:
    page_id: str
    ru_file: Path
    en_file: Path
    source_path: str
    dependencies: tuple[str, ...] = ()
    practice_id: str | None = None
    project_id: str | None = None

    @property
    def ru_url(self) -> str:
        return "/" + self.ru_file.relative_to(SITE).as_posix()

    @property
    def en_url(self) -> str:
        return "/" + self.en_file.relative_to(SITE).as_posix()


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def page_pairs() -> list[PagePair]:
    """Return every stable RU/EN page identity in deterministic order."""
    practice = _read_json(PRACTICE_MANIFEST)
    projects = _read_json(ROOT / "manifest/projects_manifest.json")["projects"]
    project_by_slug = {item["slug"]: item for item in projects}
    pairs: list[PagePair] = [
        PagePair(
            "home", SITE / "ru" / "python-s-nulya" / "index.html", EN_ROOT / "python-from-scratch" / "index.html",
            "scripts/build_site_index.py",
            ("scripts/author_profile.py", "data/chapters.json", "data/book-pagination.json",
             "manifest/practice_manifest.json", "manifest/projects_manifest.json",
             "manifest/projects_presentation.json"),
        ),
        PagePair(
            "reference-index", SITE / "predmetnyj-ukazatel.html",
            EN_ROOT / "subject-index.html", "scripts/build_index.py",
            ("data/chapters.json",),
        ),
    ]

    for source in sorted((SITE / "front-matter").glob("*.html")):
        name = FRONT_MATTER_NAMES[source.name]
        logical = {
            "vvedenie.html": "front-matter-introduction",
            "ob-avtore.html": "front-matter-author",
            "o-tehnicheskom-recenzente.html": "front-matter-technical-reviewer",
            "litsenziya.html": "front-matter-license",
        }[source.name]
        if source.name == "litsenziya.html":
            source_path = "scripts/build_license_page.py"
            deps = ("LICENSE.md", "LICENSE-CODE.md", "LICENSE-CONTENT.md")
        else:
            source_path = "scripts/build_front_matter.py"
            deps = ("scripts/author_profile.py",) if source.name == "ob-avtore.html" else ()
        pairs.append(PagePair(logical, source, EN_ROOT / "front-matter" / name, source_path, deps))

    for chapter_dir in sorted((SITE / "chapters").glob("glava-[0-9][0-9]")):
        chapter = chapter_dir.name[-2:]
        builder = f"scripts/build_chapter_{chapter}.py"
        for source in sorted(chapter_dir.glob("*.html")):
            if source.name == "index.html":
                logical = f"chapter-{chapter}"
            else:
                # Most lessons start with NN-NN.  Chapter 23 additionally has
                # named Git/GitHub theory units; the complete canonical stem is
                # already their stable identity and avoids inventing IDs.
                if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", source.stem):
                    raise ValueError(f"Chapter page has no stable lesson identity: {source}")
                logical = f"chapter-{chapter}-lesson-{source.stem}"
            pairs.append(PagePair(
                logical, source, EN_ROOT / "chapters" / f"chapter-{chapter}" / source.name,
                builder, ("scripts/site_lib.py", "scripts/chapter_metadata.py", "data/chapters.json"),
            ))

    for practice_id, entry in sorted(practice.items()):
        source = SITE / "practice" / practice_id / "index.html"
        if not source.is_file():
            raise FileNotFoundError(source)
        pairs.append(PagePair(
            f"practice-{practice_id}", source, EN_ROOT / "practice" / practice_id / "index.html",
            f"notebooks/{entry['notebook']}",
            ("scripts/build_practice_pages.py", "manifest/practice_manifest.json", "web/src/practice-app.js"),
            practice_id=practice_id,
        ))

    for source in sorted((SITE / "projects").glob("*/index.html")):
        project = project_by_slug[source.parent.name]
        pairs.append(PagePair(
            f"project-{project['id']}", source,
            EN_ROOT / "projects" / project["id"] / "index.html",
            "manifest/projects_manifest.json",
            ("manifest/projects_presentation.json", "scripts/build_projects.py"),
            project_id=project["id"],
        ))

    ids = [pair.page_id for pair in pairs]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate logical page ID")
    return sorted(pairs, key=lambda item: item.page_id)


# Pipeline-generated pagination labels are structured metadata, not prose:
# site_lib.py's chapter-opener renderer produces "ГЛАВА {n} · СТР. {page}"
# purely from the chapter/page numbers (see its f-string). A pagination
# change must not create new TranslationMemory requirements for every
# chapter/page-number combination it happens to produce — that would mean
# hand-translating dozens of one-off numeric strings on every repagination.
_CHAPTER_OPENER_LABEL_RU = re.compile(r"^ГЛАВА (\d+) · СТР\. (\d+)$")

GENERATED_LABEL_TEMPLATES: dict[str, dict[str, str]] = {
    "en": {
        "chapter_opener": "CHAPTER {chapter} · PAGE {page}",
    },
}


def translate_generated_text(source: str, target_locale: str) -> str | None:
    """Deterministically localize a recognized generated-label pattern.

    Returns the localized equivalent (with numeric values preserved
    exactly) for the small, explicitly supported set of structural,
    pipeline-generated strings — currently just the chapter-opener
    "ГЛАВА N · СТР. X" label. Returns ``None`` for everything else
    (ordinary human-authored prose, or a locale with no generated-label
    wording defined), in which case the caller must fall back to
    ``TranslationMemory.translate()``. Never raises.
    """
    templates = GENERATED_LABEL_TEMPLATES.get(target_locale)
    if not templates:
        return None
    match = _CHAPTER_OPENER_LABEL_RU.match(source.strip())
    if match and "chapter_opener" in templates:
        chapter, page = match.group(1), match.group(2)
        return templates["chapter_opener"].format(chapter=chapter, page=page)
    return None


class TranslationMemory:
    def __init__(self, *, collect: bool, target_locale: str = "en") -> None:
        self.collect = collect
        self.target_locale = target_locale
        if TM_PATH.is_file():
            raw = _read_json(TM_PATH)
            self.entries: dict[str, str] = raw.get("entries", {})
            self.sources: dict[str, str] = raw.get("sources", {})
        else:
            self.entries = {}
            self.sources = {}
        self.missing: set[str] = set()

    @staticmethod
    def _key(source: str) -> str:
        return hashlib.sha256(source.encode("utf-8")).hexdigest()

    def translate(self, source: str) -> str:
        if not CYRILLIC.search(source):
            return source
        generated = translate_generated_text(source, self.target_locale)
        if generated is not None:
            return generated
        key = self._key(source)
        self.sources[key] = source
        target = self.entries.get(key)
        if target:
            return target
        self.missing.add(source)
        if self.collect:
            return source
        raise KeyError(f"Missing English translation resource for {source!r}")

    def save_pending(self) -> None:
        for source in sorted(self.missing):
            self.entries.setdefault(self._key(source), "")
        payload = {
            "schema_version": 1,
            "source_locale": "ru",
            "target_locale": "en",
            "entries": dict(sorted(self.entries.items())),
            "sources": dict(sorted(self.sources.items())),
        }
        TM_PATH.parent.mkdir(parents=True, exist_ok=True)
        TM_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _preserve_outer_space(source: str, target: str) -> str:
    leading = source[: len(source) - len(source.lstrip())]
    trailing = source[len(source.rstrip()):]
    return leading + target.strip() + trailing


_SCRIPT_BLOCK = re.compile(r"(<script\b[^>]*>)(.*?)(</script>)", re.S)
_JS_STRING_LITERAL = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'')
_JS_ESCAPE = re.compile(r"\\u([0-9a-fA-F]{4})|\\n|\\t|\\r|\\\\|\\'|\\\"")
_JS_ESCAPE_MAP = {"\\n": "\n", "\\t": "\t", "\\r": "\r", "\\\\": "\\", "\\'": "'", '\\"': '"'}


def _decode_js_literal(raw: str) -> str:
    body = raw[1:-1]

    def repl(match: re.Match[str]) -> str:
        if match.group(1):
            return chr(int(match.group(1), 16))
        return _JS_ESCAPE_MAP[match.group(0)]

    return _JS_ESCAPE.sub(repl, body)


def _translate_script_literals(rendered: str, tm: TranslationMemory) -> str:
    """Translate human-facing string literals embedded inside <script> blocks.

    ``_translate_html_document`` deliberately treats <script> as opaque so the
    BeautifulSoup text-node walker never mangles executable JS. But practice
    pages inline JS-object config (chapterTitle/lessonTitle), manual-completion
    status text, and JSON-LD SEO payloads directly as quoted string literals —
    those still need EN text. Any literal containing Cyrillic is human-facing
    (protected identifiers/paths/enum values in this codebase are all ASCII),
    so it is safe to run every such literal through the same translation
    memory used for visible prose, keyed on its unescaped content.
    """

    def translate_block(block_match: re.Match[str]) -> str:
        open_tag, body, close_tag = block_match.group(1), block_match.group(2), block_match.group(3)

        def translate_literal(lit_match: re.Match[str]) -> str:
            raw = lit_match.group(0)
            decoded = _decode_js_literal(raw)
            if not CYRILLIC.search(decoded):
                return raw
            stripped = decoded.strip()
            translated = _preserve_outer_space(decoded, tm.translate(stripped))
            # Re-escape "<" defensively (mirrors build_seo_meta.py's JSON-LD
            # payload escaping) so translated text can never be mistaken for
            # a closing </script> tag by an HTML parser.
            return json.dumps(translated, ensure_ascii=False).replace("<", "\\u003c")

        return open_tag + _JS_STRING_LITERAL.sub(translate_literal, body) + close_tag

    return _SCRIPT_BLOCK.sub(translate_block, rendered)


def _namespace_svg_ids(soup: BeautifulSoup) -> None:
    """Make inline-SVG fragment identifiers unique within the HTML page.

    The RU generators legitimately reuse short marker identifiers such as
    ``arrow`` in independent SVG elements.  HTML, unlike a standalone SVG,
    has one document-wide ID namespace.  BeautifulSoup also normalizes the
    original single-quoted attributes, exposing those collisions to the
    navigation validator.  Prefix every SVG-local ID and update its local
    references so fragment resolution remains deterministic.
    """
    for svg_index, svg in enumerate(soup.find_all("svg"), 1):
        replacements: dict[str, str] = {}
        for element in svg.find_all(id=True):
            old_id = element["id"]
            new_id = f"en-svg-{svg_index}-{old_id}"
            element["id"] = new_id
            replacements[old_id] = new_id
        if not replacements:
            continue
        for element in svg.find_all(True):
            for attr, value in list(element.attrs.items()):
                if not isinstance(value, str):
                    continue
                for old_id, new_id in replacements.items():
                    value = value.replace(f"url(#{old_id})", f"url(#{new_id})")
                    if value == f"#{old_id}":
                        value = f"#{new_id}"
                element[attr] = value


_PROTECTED_WHITESPACE_BLOCK = re.compile(
    r"(<(?:pre|code|script|style|textarea)\b[^>]*>.*?</(?:pre|code|script|style|textarea)>)",
    re.I | re.S,
)
_INTERTAG_WHITESPACE_RUN = re.compile(r">([ \t\r\n]+)<")


def _canonicalize_intertag_run(match: "re.Match[str]") -> str:
    run = match.group(1)
    canonical = "\n" if "\n" in run else " "
    return ">" + canonical + "<"


def normalize_generated_html_whitespace(rendered: str) -> str:
    """Canonicalize insignificant inter-tag whitespace in generated HTML.

    ``BeautifulSoup(source, "html.parser")`` reparses and reserializes the
    RU source's whitespace-only text nodes (``str(soup)``). PR #117 found
    that stdlib ``html.parser`` does not treat the exact character count of
    such a node as part of any stable contract: a literal two-space run
    between ``</div>`` and ``<button>`` in the RU source came back out of
    the parser as a single space locally — confirmed directly via
    ``BeautifulSoup(...).find(...).previous_sibling`` — and a *separate*
    whitespace-only node elsewhere (around the same generated nav-toggle
    button, once a newline is involved) drifted between zero and one space
    across CPython patch releases (3.14.6 local vs 3.14.7 CI). Both are the
    same class of bug: the parser, not this codebase, decides how many
    whitespace characters survive, and that decision isn't guaranteed
    stable.

    Every whitespace-only text node sitting directly between two tags is
    layout formatting, never meaningful content — HTML's own whitespace-
    collapse rule already renders any such run as at most one visible
    space regardless of how many characters it contains. So this collapses
    every one of them to a single fixed representative — a bare newline if
    the run contained one, otherwise a single space — which changes zero
    rendered pixels while making the serialized bytes independent of
    whatever the parser happened to decide. Runs are canonicalized by
    length category (has-newline vs. no-newline), not simply dropped,
    preserving the "some gap vs. no gap at all" distinction in case a
    future template ever puts meaningful adjacent-inline-element spacing
    directly between two tags (none does today: this codebase's one actual
    inline separator, " | ", lives inside a single ``<span>``, never as a
    bare text node between two tags).

    This is scoped to ``_translate_html_document``'s own output only — it
    cannot see whitespace that a *later* pipeline stage newly splices
    together (see inject_language_switchers.py's own narrower,
    locale-agnostic fix for that specific case).

    Content inside pre/code/script/style/textarea, where whitespace is
    significant, is never touched.

    Idempotent: ``normalize_generated_html_whitespace`` applied twice
    yields the same result as applied once (a canonical single-space or
    single-newline run matches the same pattern and re-canonicalizes to
    itself).
    """
    parts = _PROTECTED_WHITESPACE_BLOCK.split(rendered)
    # re.split with a capturing group yields alternating
    # [unprotected, protected, unprotected, protected, ...]; only the
    # even-indexed (unprotected) segments are eligible for normalization.
    for index in range(0, len(parts), 2):
        parts[index] = _INTERTAG_WHITESPACE_RUN.sub(_canonicalize_intertag_run, parts[index])
    return "".join(parts)


def _translate_html_document(source: str, tm: TranslationMemory, ru_url: str,
                             route_map: dict[str, str]) -> str:
    soup = BeautifulSoup(source, "html.parser")
    if soup.html:
        soup.html["lang"] = "en"

    for node in list(soup.find_all(string=True)):
        if isinstance(node, Comment) or node.parent is None or node.parent.name in SKIP_TEXT_PARENTS:
            continue
        value = str(node)
        if CYRILLIC.search(value):
            stripped = value.strip()
            node.replace_with(NavigableString(_preserve_outer_space(value, tm.translate(stripped))))

    for tag in soup.find_all(True):
        for attr in TRANSLATED_ATTRIBUTES:
            value = tag.get(attr)
            if isinstance(value, str) and CYRILLIC.search(value):
                tag[attr] = tm.translate(value)
        if tag.name == "meta" and tag.get("name") == "description":
            value = tag.get("content")
            if isinstance(value, str) and CYRILLIC.search(value):
                tag["content"] = tm.translate(value)

        for attr in ("href", "src"):
            value = tag.get(attr)
            if not isinstance(value, str) or value.startswith(("#", "mailto:", "tel:", "data:")):
                continue
            raw_url = urlsplit(value)
            if raw_url.scheme or raw_url.netloc:
                # External references are locale-neutral.  Rewriting by path
                # alone would, for example, confuse git-scm.com's "/" with
                # the course homepage route.
                continue
            absolute = urljoin(ru_url, value)
            parsed = urlsplit(absolute)
            counterpart = route_map.get(parsed.path)
            if counterpart is None and parsed.path.endswith("/"):
                counterpart = route_map.get(parsed.path + "index.html")
            if counterpart:
                tag[attr] = counterpart + (("?" + parsed.query) if parsed.query else "") + (("#" + parsed.fragment) if parsed.fragment else "")
            elif parsed.path.startswith(("/assets/", "/book/", "/notebooks/", "/projects/")):
                tag[attr] = parsed.path + (("?" + parsed.query) if parsed.query else "") + (("#" + parsed.fragment) if parsed.fragment else "")

    # Rename Russian-transliterated identifiers in visible text (prose and
    # code alike) and in human-facing attributes.  href/src and script/style
    # payloads are identity-based and stay untouched.
    for node in list(soup.find_all(string=True)):
        if isinstance(node, Comment) or node.parent is None or node.parent.name in ("script", "style"):
            continue
        value = str(node)
        renamed = _rename_identifiers(value)
        if renamed != value:
            node.replace_with(NavigableString(renamed))
    for tag in soup.find_all(True):
        for attr in TRANSLATED_ATTRIBUTES:
            value = tag.get(attr)
            if isinstance(value, str):
                tag[attr] = _rename_identifiers(value)
        if tag.name == "meta" and tag.get("name") == "description":
            value = tag.get("content")
            if isinstance(value, str):
                tag["content"] = _rename_identifiers(value)

    _namespace_svg_ids(soup)

    # A genuine English PDF/EPUB edition exists (see scripts/build_pdf_en.py /
    # scripts/build_epub_en.py) — point book download links at those EN
    # artifacts rather than the RU ones passed through untouched above.
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"]
        if href.startswith("/book/pdf/"):
            anchor["href"] = "/book/pdf/python-from-scratch-en.pdf"
        elif href.startswith("/book/epub/"):
            anchor["href"] = "/book/epub/python-from-scratch-en.epub"

    rendered = str(soup)
    # Canonicalize insignificant layout whitespace right where the parser
    # produced it (see docstring) — before any later regex-based stage,
    # which is deterministic string manipulation and cannot reintroduce
    # environment-sensitive whitespace, gets a chance to depend on it.
    rendered = normalize_generated_html_whitespace(rendered)
    # JS/JSON string literals embedded in <script> blocks (practice config
    # chapterTitle/lessonTitle, manual-completion status text, JSON-LD SEO
    # payloads) are opaque to the prose translator above; translate them here.
    rendered = _translate_script_literals(rendered, tm)
    # Their navigational URLs are still identity-based, not prose.
    for ru_path, en_path in sorted(route_map.items(), key=lambda item: -len(item[0])):
        rendered = rendered.replace(f'"{ru_path}"', f'"{en_path}"')
        rendered = rendered.replace(f"'{ru_path}'", f"'{en_path}'")
    # Notebook and grader artifacts are locale-specific delivery resources;
    # they retain the same logical lesson/grader identity.
    rendered = rendered.replace('"/notebooks/', '"/en/notebooks/')
    if not rendered.startswith("<!DOCTYPE"):
        rendered = "<!DOCTYPE html>\n" + rendered
    return rendered


_MARKDOWN_PROTECTED = re.compile(r"(`+[^`]*`+|https?://[^\s)>]+)")


def _translate_markdown(markdown: str, tm: TranslationMemory) -> str:
    output: list[str] = []
    fenced = False
    for line in markdown.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            output.append(line)
            continue
        if fenced or not CYRILLIC.search(line):
            output.append(line)
            continue
        pieces = _MARKDOWN_PROTECTED.split(line)
        for index in range(0, len(pieces), 2):
            value = pieces[index]
            if CYRILLIC.search(value):
                stripped = value.strip()
                if stripped:
                    pieces[index] = _preserve_outer_space(value, tm.translate(stripped))
        output.append("".join(pieces))
    return "".join(output)


def _translate_notebooks(tm: TranslationMemory) -> None:
    practice = _read_json(PRACTICE_MANIFEST)
    for practice_id, entry in sorted(practice.items()):
        source_path = ROOT / "notebooks" / entry["notebook"]
        target_path = EN_ROOT / "notebooks" / entry["notebook"]
        notebook = _read_json(source_path)
        for cell in notebook.get("cells", []):
            if cell.get("cell_type") == "markdown":
                text = "".join(cell.get("source", []))
                translated = _translate_markdown(text, tm)
                translated = re.sub(
                    r"(?:\.\./)+site/chapters/glava-(\d{2})/",
                    r"/en/chapters/chapter-\1/", translated,
                )
                translated = re.sub(r"(?:\.\./)+site/practice/", "/en/practice/", translated)
                cell["source"] = translated.splitlines(keepends=True)
            elif cell.get("cell_type") == "code":
                lines = cell.get("source", [])
                translated_lines = []
                for line in lines:
                    match = re.match(r"^(\s*#\s*)(.*)$", line)
                    if match and CYRILLIC.search(match.group(2)) and not re.search(r"noqa|type:\s*ignore|pragma|doctest", line):
                        ending = "\n" if line.endswith("\n") else ""
                        translated_lines.append(match.group(1) + tm.translate(match.group(2).rstrip("\n")) + ending)
                    else:
                        translated_lines.append(line)
                cell["source"] = translated_lines
            # English identifier names in instructions and code alike, so a
            # variable the text asks for is the variable the grader checks.
            if cell.get("cell_type") in ("markdown", "code"):
                cell["source"] = [
                    _rename_identifiers(line) for line in cell.get("source", [])
                ]
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(json.dumps(notebook, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _route_source(pair: PagePair) -> dict:
    source = {"locale": "ru", "path": pair.source_path}
    if pair.dependencies:
        source["dependencies"] = list(pair.dependencies)
    source["sha256"] = source_hash(source)
    return source


def _write_routes(pairs: list[PagePair]) -> None:
    # Preserve variants owned by the other locale builders (routes.json is
    # shared RU/PL/EN infrastructure; each builder owns only its variant).
    existing = _read_json(ROUTES_PATH).get("pages", {}) if ROUTES_PATH.is_file() else {}
    pages = {}
    tm_rel = TM_PATH.relative_to(ROOT).as_posix()
    for pair in pairs:
        source = _route_source(pair)
        localized_source = {
            "front-matter-author": "manifest/i18n/content/en/front-matter-author.json",
            "front-matter-license": "manifest/i18n/content/en/front-matter-license.json",
        }.get(pair.page_id, tm_rel)
        page = {
            "source": source,
            "variants": {
                "ru": {"path": pair.ru_url, "status": "approved"},
                "en": {
                    "path": pair.en_url,
                    "status": "translated",
                    "source_sha256": source["sha256"],
                    "source_path": localized_source,
                    "evidence_path": None,
                },
            },
        }
        for locale, variant in existing.get(pair.page_id, {}).get("variants", {}).items():
            if locale not in ("ru", "en"):
                page["variants"][locale] = variant
        if pair.practice_id:
            page["practice_id"] = pair.practice_id
        if pair.project_id:
            page["project_id"] = pair.project_id
        pages[pair.page_id] = page
    ROUTES_PATH.write_text(json.dumps({"schema_version": 1, "pages": pages}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _reset_en_root(*, collect: bool) -> None:
    """Clear site/en/ ahead of a full rebuild.

    NEVER destructive in --collect mode. --collect is a diagnostic pass
    (discover which source strings still need a PL translation, without
    requiring the full corpus to already be translated) — it must not risk
    deleting the currently-published EN site. A normal (non-collect) build
    still fails closed on the first missing translation via
    TranslationMemory.translate()'s KeyError, but by then this function has
    already run; --collect exists precisely so that check can be done
    first, on the CURRENT site/en/, without that risk.
    """
    if collect:
        return
    if EN_ROOT.exists():
        shutil.rmtree(EN_ROOT)


def build(*, collect: bool) -> None:
    pairs = page_pairs()
    route_map = {pair.ru_url: pair.en_url for pair in pairs}
    # Legacy RU course-home URLs in committed RU pages map to the course home.
    route_map['/index.html'] = '/en/python-from-scratch/index.html'
    route_map['/'] = '/en/python-from-scratch/index.html'
    route_map['/ru/'] = '/en/'  # logo -> school index in displayed language
    _reset_en_root(collect=collect)
    tm = TranslationMemory(collect=collect)
    for index, pair in enumerate(pairs, 1):
        translated = _translate_html_document(
            pair.ru_file.read_text(encoding="utf-8"), tm, pair.ru_url, route_map,
        )
        pair.en_file.parent.mkdir(parents=True, exist_ok=True)
        pair.en_file.write_text(translated, encoding="utf-8")
        if index % 100 == 0:
            print(f"Processed {index}/{len(pairs)} pages")
    _translate_notebooks(tm)
    if collect:
        tm.save_pending()
        print(f"Collected {len(tm.missing)} missing source strings in {TM_PATH.relative_to(ROOT)}")
        return
    _write_routes(pairs)
    import build_school_home
    build_school_home.build(("en",))
    print(f"Built {len(pairs)} English pages and 493 localized notebooks")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    build(collect=args.collect)


if __name__ == "__main__":
    main()
