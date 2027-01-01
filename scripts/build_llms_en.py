#!/usr/bin/env python3
"""Generate English crawler summaries from every published EN route."""

from __future__ import annotations

import html
import sys
from pathlib import Path

from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent))

from localization import ROOT, Routes
from site_structure import SITE_ORIGIN

SITE = ROOT / "site"


def _metadata(path: Path) -> tuple[str, str]:
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else path.stem
    meta = soup.select_one('meta[name="description"]')
    description = html.unescape(meta.get("content", "")) if meta else ""
    return title, description


def main() -> None:
    routes = Routes()
    records = []
    for page_id in sorted(routes.pages):
        path = routes.available(page_id).get("en")
        if not path:
            continue
        title, description = _metadata(SITE / path.lstrip("/"))
        records.append((page_id, title, description, SITE_ORIGIN + path))

    overview = """# Cartesian School — Python from Scratch

> A free, complete Python 3.14 course in English: 24 chapters, 493 interactive exercises, 13 projects, and a full Reference.

## Site

- Home: https://www.cartesianschool.org/en/python-from-scratch/index.html
- Chapters: https://www.cartesianschool.org/en/python-from-scratch/index.html#glavy
- Practice: https://www.cartesianschool.org/en/python-from-scratch/index.html#praktika
- Projects: https://www.cartesianschool.org/en/python-from-scratch/index.html#proekty
- Subject index: https://www.cartesianschool.org/en/subject-index.html
- Full course map: https://www.cartesianschool.org/en/llms-full.txt
- Sitemap: https://www.cartesianschool.org/sitemap.xml

## Identity and licenses

The course author is Siergej Sobolewski, founder of Cartesian School. The content is available under CC BY-NC-SA 4.0, and the code under MIT.
"""
    out_dir = SITE / "en"
    (out_dir / "llms.txt").write_text(overview, encoding="utf-8")
    lines = [overview.rstrip(), "", "---", "", "## Full map of the published course", ""]
    for page_id, title, description, url in records:
        lines.append(f"- {title} — {url}")
        if description:
            lines.append(f"  {description}")
    lines.append("")
    (out_dir / "llms-full.txt").write_text("\n".join(lines), encoding="utf-8")
    print(f"English llms outputs generated for {len(records)} routes")


if __name__ == "__main__":
    main()
