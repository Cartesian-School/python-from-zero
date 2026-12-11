# M03-I02 Step 2B — Structural page-cost tuning

Relates to #124. Canonical pipeline: `scripts/build_book.py` → `book_pipeline.build_book(language, output_format)`.
BBPC-001 untouched. One shared print stylesheet (`scripts/book_shared.py::build_print_css`); no locale-specific rule.
Render engine WeasyPrint 69.0, pypdf 6.16.1 (same as Step 2A).

## Result (actual rebuilt artifacts)

| | RU | PL |
|---|---:|---:|
| Before Step 2B (after PR #126 image restoration) | 1778 | 1730 |
| **After Step 2B** | **1543** | **1504** |
| Delta | −235 (−13.2%) | −226 (−13.1%) |
| Median words/page | 127 → 146 | — → 148 |
| Near-empty pages (<25 words) | 25 → 14 | — → 13 |

Body typography (9.8pt / 1.26), page geometry (165×235mm, mirrored 20/15/18/20mm), fonts and all
educational content are unchanged.

## What changed (print CSS only)

- component vertical rhythm: `.code-block` margin 10→5pt, `.callout`/`.exercise` padding 4×10→2.5×8pt and
  margin 5→4pt, `.summary-box` 5×12→3×9pt, `.notebook-card` 6×10→3×8pt, `.cvm` margin 8→5pt;
- code blocks: label bar padding 5×9→2×7pt (8.6→7.8pt), `pre` padding 7×8.5→3.5×7pt, 8.8pt/1.32→8.4pt/1.22;
- headings: h2 margin 12/5→9/3.5pt (rule padding 4→2.5pt), h3 8.5/3.5→6/2.5pt;
- tables: margin 10→6pt; `.compare-table` cell padding 5×6→3×5pt;
- figures: raster cap 72→50mm, `data-diagram` SVG cap 180mm→120mm × 112mm wide, chapter figures
  medium 95→80mm / wide 112→95mm, inline-styled web `figure` wrappers 24px margin + 20px padding → 6pt/6pt;
- keep-with-next: `.code-label` and `.callout-title` get `break-after: avoid` (no orphaned labels).

`break-inside: avoid` on short code blocks, callouts, exercises etc. is deliberately **kept**: measured, it
is worth only ~66 pages (see below), and splitting short boxes hurts readability more than it saves.

## Measured levers (RU, full WeasyPrint re-renders, CSS appended in memory)

| Variant | Pages | Δ vs 1778 |
|---|---:|---:|
| baseline (reproduces production exactly) | 1778 | 0 |
| no `break-inside: avoid` on any component | 1712 | −66 |
| no avoid + component spacing | 1556 | −222 |
| spacing + figure/diagram sizing (avoid kept) | 1500 | −278 |
| spacing + sizing + split callouts/cards | 1492 | −286 |
| no avoid + spacing + aggressive sizing (diagrams ≤38mm) | 1456 | −322 |
| above + body 9.2pt/1.2 | 1499* | — |
| no avoid + spacing + body 8.8pt/1.18, code 7.8pt | 1440 | −338 |
| everything above combined | 1352 | −426 |

*with the milder sizing set. Production uses the "spacing + sizing (avoid kept)" family with moderate
diagram caps (120mm, not 38mm) so tall diagrams stay legible: 1543 instead of the 1500 measured with
tighter caps.

## Conclusion for the 850–1000 target

After this step the pages are visually full (median 146 words/page; code listings dominate). Even the
combination that breaks the Step 2A typography constraint and shrinks diagrams to near-illegible sizes
reaches only 1352 pages. **850–1000 pages is not reachable by structural/layout work alone**; it needs
roughly a 40% reduction of printed content. Product Owner decision (2026-12-11): keep the 850–1000
target and reach it through a separate editorial work item; #124 stays open until that lands.

## Pagination dependency chain (two passes)

```
python scripts/build_book.py --all                       # pass 1
python scripts/build_chapter_01.py .. build_chapter_24.py
# manifest/i18n/routes.json "home": source.sha256 and pl.source_sha256 updated together
python scripts/build_site_index.py
python scripts/build_polish_course.py
python scripts/inject_language_switchers.py
python scripts/build_seo_meta.py
python scripts/build_front_matter_pl.py
python scripts/build_license_page_pl.py
python scripts/build_llms_pl.py
python scripts/inject_language_switchers.py              # re-run: PL front matter rebuild strips them
python scripts/build_seo_meta.py
python scripts/build_book.py --all                       # pass 2, FINAL (page counts stable)
```

## Verification

- `validate_book.py`: RU PDF 1543 pages / 1221 bookmarks, PL PDF 1504 / 1221, both EPUBs epubcheck 0 errors.
- `validate_pagination.py`: PASS (24 chapters, 1543 physical pages, PDF/TOC/site consistent).
- pytest (book, pagination, localization suites): 177 passed. `manifest/i18n/ru_baseline.json` PDF pages/sha256
  and EPUB sha256 updated for the intentional rebuild; CSS-pinning tests updated to the new values.
- `validate_ru_content_review.py`: only the 3 pre-existing M01 records from PR #126 (unchanged by this step).
