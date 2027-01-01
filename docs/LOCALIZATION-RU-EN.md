# Localization: RU → EN (English edition)

## Update 2027-01-01: school homepage

The school index now lives at `/` (RU, canonical `/ru/index.html`), `/ru/`,
`/pl/` and `/en/`, rendered by `scripts/build_school_home.py` from
`manifest/i18n/home/{ru,pl,en}.json` (one JSON file per language, identical
keys). The Python course homepages moved to `/ru/python-s-nulya/`,
`/pl/python-od-zera/` and `/en/python-from-scratch/` (the `home` route
variants); lesson URLs are unchanged. Legacy course-home file URLs
(`/index.html`, `/pl/index.html`, `/en/index.html`) 301-redirect to the
course subpages via `vercel.json`. `build_school_home.py` also runs at the
end of `build_site_index.py` (RU), `build_polish_course.py` (PL) and
`build_english_course.py` (EN), and explicitly in `build_vercel.sh`.

The English edition is the third locale of the course, alongside the Russian
original (default, no prefix) and the Polish edition (`/pl/`). English lives
exclusively under `/en/` (`locale en`, `html_lang en`, `og_locale en_US`);
there is no browser-language redirect. The home canonical is
`/en/index.html`, with `/en/` served by the static index convention.

## Sources (never edit generated output)

- `manifest/i18n/content/en/course_translation_memory.json` — translation
  memory keyed by SHA-256 of the canonical RU source string (same keys as the
  PL memory), translated from the Russian original.
- `manifest/i18n/content/en/front-matter-author.json` and
  `front-matter-license.json` — canonical EN prose for the dedicated
  author/license pages.
- `manifest/i18n/ui_strings.json` (`en` section), `manifest/i18n/en_terminology.json`
  (binding glossary: chapter, practice, exercise, notebook, string, loop,
  slice, scope, reference, …), `manifest/i18n/en_identifiers.json`
  (Russian-transliterated example identifiers renamed to English in the EN
  edition only; RU/PL names are unchanged).
- `manifest/i18n/routes.json` — shared RU/PL/EN route manifest (1160 pages).
  Each locale builder owns only its own variant and preserves the others.
- `manifest/i18n/locales.json` — locale registry (`ru`, `pl`, `en`).

Generated outputs: `site/en/**/*.html`, `site/en/notebooks/`,
`site/en/llms.txt`, `site/en/llms-full.txt`, the EN book
(`book/pdf/python-from-scratch-en.pdf`, `book/epub/python-from-scratch-en.epub`,
`data/book-pagination-en.json`).

## Build pipeline (must match CI and `scripts/build_vercel.sh`)

```
build_polish_course.py → build_front_matter_pl.py → build_license_page_pl.py
→ build_english_course.py → build_front_matter_en.py → build_license_page_en.py
→ (web build) → inject_language_switchers.py
→ build_seo_meta.py → build_sitemap.py → build_llms_full.py
→ build_llms_pl.py → build_llms_en.py
```

Book: `python scripts/build_book.py --language en --format all`
(locale config: `scripts/book_pipeline/locale_en.py`, cover:
`design/exports/cover_concept_v1_en.{png,pdf}`).

## Validation

- `scripts/validate_localization.py` — locale contracts, frozen RU baseline.
- `scripts/validate_en_leakage.py` — zero Cyrillic in visible EN content,
  accessibility attributes, script literals, notebook prose/code comments.
- `scripts/validate_en_terminology.py` — binding glossary in navigation.
- `scripts/validate_en_complete.py` — all 1160 EN routes publishable,
  24 chapters, 493 practice lessons, 13 projects, exact RU switcher,
  no RU fallback links, localized notebooks present.
- `scripts/validate_book.py` — RU/PL/EN PDF+EPUB artifacts and language checks.

## Status semantics

EN variants are `translated`: publishable, but not `approved`. As with PL,
`approved` requires human review with evidence; machine/assistant translation
and correction do not constitute that certification.
