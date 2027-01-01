#!/usr/bin/env python3
"""Build the Cartesian School homepage (school index) in RU/PL/EN.

Texts live in manifest/i18n/home/{ru,pl,en}.json — one file per language,
identical key structure; this script only renders them.

Outputs:
  site/index.html          (PL, canonical -> /pl/)
  site/ru/index.html       (RU)
  site/pl/index.html       (PL)
  site/en/index.html       (EN)

The Python course homepages live on their own subpages
(/ru/python-s-nulya/, /pl/python-od-zera/, /en/python-from-scratch/);
lesson URLs are unchanged. The school index files themselves live at
/index.html, /pl/index.html, /en/index.html, /ru/index.html and are
served at /, /pl/, /en/, /ru/ (no redirects shadowing them).
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
HOME_JSON = ROOT / "manifest" / "i18n" / "home"

SCHOOL_PATHS = {"ru": "/ru/", "pl": "/pl/", "en": "/en/"}
SCHOOL_FILES = {"ru": "ru/index.html", "pl": "pl/index.html", "en": "en/index.html"}
COURSE_PATHS = {
    "ru": "/ru/python-s-nulya/index.html",
    "pl": "/pl/python-od-zera/index.html",
    "en": "/en/python-from-scratch/index.html",
}
AUTHOR_PATHS = {
    "ru": "/front-matter/ob-avtore.html",
    "pl": "/pl/front-matter/o-autorze.html",
    "en": "/en/front-matter/about-author.html",
}
LABELS = {"ru": "RU", "pl": "PL", "en": "EN"}

# Simple stroke icons (24x24), drawn inline so cards need no image assets.
ICONS = {
    "gamepad": '<rect x="2" y="7" width="20" height="11" rx="5"/><path d="M7 11v4M5 13h4"/><circle cx="16" cy="11.5" r="0.6" fill="currentColor"/><circle cx="18.5" cy="14" r="0.6" fill="currentColor"/>',
    "robot": '<rect x="5" y="8" width="14" height="10" rx="2"/><path d="M12 8V4M8 4h8"/><circle cx="9.5" cy="13" r="0.8" fill="currentColor"/><circle cx="14.5" cy="13" r="0.8" fill="currentColor"/><path d="M9 21h6"/>',
    "drone": '<circle cx="5" cy="5" r="2.5"/><circle cx="19" cy="5" r="2.5"/><circle cx="5" cy="19" r="2.5"/><circle cx="19" cy="19" r="2.5"/><rect x="9" y="9" width="6" height="6" rx="1.5"/><path d="M7 7l2 2M17 7l-2 2M7 17l2-2M17 17l-2-2"/>',
    "terminal": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9l3 3-3 3M12.5 15H17"/>',
    "shield": '<path d="M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
    "neural": '<circle cx="6" cy="6" r="2"/><circle cx="6" cy="18" r="2"/><circle cx="18" cy="12" r="2"/><path d="M8 7l8 4M8 17l8-4"/>',
    "letter-c": '<path d="M17 7.5A6.5 6.5 0 1 0 17 16.5"/>',
    "cpu": '<rect x="7" y="7" width="10" height="10" rx="1.5"/><rect x="10.5" y="10.5" width="3" height="3"/><path d="M9 7V4M15 7V4M9 20v-3M15 20v-3M7 9H4M7 15H4M20 9h-3M20 15h-3"/>',
    "chip": '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 6V3M15 6V3M9 21v-3M15 21v-3M6 9H3M6 15H3M21 9h-3M21 15h-3"/><circle cx="12" cy="12" r="1.6"/>',
}


def _icon(name: str) -> str:
    body = ICONS[name]
    return (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>'
    )


def _langs(locale: str) -> str:
    parts = []
    for code in ("pl", "en", "ru"):
        if code == locale:
            parts.append(f'<span lang="{code}" aria-current="true">{LABELS[code]}</span>')
        else:
            parts.append(
                f'<a lang="{code}" hreflang="{code}" href="{SCHOOL_PATHS[code]}">{LABELS[code]}</a>'
            )
    return '<nav class="school-langs" aria-label="Language">' + "".join(parts) + "</nav>"


def render(locale: str, data: dict) -> str:
    e = html.escape
    hero = data["hero"]
    featured = data["featured"]
    # Split featured title so the tail ("od zera" / "from Scratch" / "с нуля")
    # can be yellow like the mockup: first word stays white.
    words = featured["title"].split(" ", 1)
    featured_title = e(words[0]) + (f' <span class="accent">{e(words[1])}</span>' if len(words) > 1 else "")
    stats = "".join(
        '<div class="school-stat">'
        + (f"<b>{e(s['value'])}</b>" if s["value"] else f'<b class="free">{e(s["label"])}</b>')
        + (f"<span>{e(s['label'])}</span>" if s["value"] else "")
        + "</div>"
        for s in data["stats"]
    )
    cards = "".join(
        f'<article class="school-card" style="--accent:{e(c["accent"])}">'
        f'<div class="school-card-top"><div class="school-icon">{_icon(c["icon"])}</div>'
        f'<span class="school-soon">{e(data["soon"])}</span></div>'
        f"<h3>{e(c['title'])}</h3><p>{e(c['description'])}</p>"
        f'<span class="soon-link">{e(data["soon"])} →</span></article>'
        for c in data["courses"]
    )
    points = "".join(f"<span>{e(p)}</span>" for p in hero["points"])
    meta = "".join(f"<span>{e(m)}</span>" for m in featured["meta"])
    return f"""<!DOCTYPE html>
<html lang="{locale}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{e(data['meta']['title'])}</title>
<meta name="description" content="{e(data['meta']['description'])}" />
<link rel="icon" href="/assets/img/logo-sphere.jpg" />
<link rel="stylesheet" href="/assets/css/school-home.css" />
</head>
<body>
<header class="school-header">
  <a class="school-brand" href="{SCHOOL_PATHS[locale]}">
    <img src="/assets/img/logo-sphere.jpg" alt="Cartesian School" />
    <span><span class="school-brand-name">Cartesian <span class="school-word">School</span></span>
    <span class="school-brand-sub">{e(data['brand_subtitle'])}</span></span>
  </a>
  <nav class="school-nav">
    <a href="#kursy">{e(data['nav']['courses'])}</a>
    <a href="#o-szkole">{e(data['nav']['about'])}</a>
    <a href="{AUTHOR_PATHS[locale]}">{e(data['nav']['author'])}</a>
  </nav>
  {_langs(locale)}
</header>
<main class="school-main">
  <section class="school-hero">
    <div>
      <span class="school-badge">✦ {e(hero['badge'])}</span>
      <h1>{e(hero['title_top'])}<span class="school-word">{e(hero['title_bottom'])}</span></h1>
      <p class="school-hero-sub">{e(hero['subtitle'])}</p>
      <a class="school-cta" href="#kursy">{e(hero['cta'])} →</a>
      <div class="school-points">{points}</div>
    </div>
    <img class="school-hero-img" src="/assets/img/school-hero.jpg" alt="" />
  </section>
  <section class="school-stats">{stats}</section>
  <section id="kursy">
    <div class="school-courses-head">
      <h2>{e(data['courses_section']['title'])}</h2>
      <p>{e(data['courses_section']['intro'])}</p>
    </div>
    <a class="school-featured" href="{COURSE_PATHS[locale]}">
      <img class="py" src="/assets/img/brand/python-logo-mark.svg" alt="Python" />
      <div>
        <span class="school-pill">{e(data['available'])}</span>
        <h3>{featured_title}</h3>
        <p>{e(featured['description'])}</p>
        <div class="school-meta">{meta}</div>
        <span class="school-start">{e(data['start_course'])} →</span>
      </div>
      <img class="hero-side" src="/assets/img/school-hero.jpg" alt="" />
    </a>
    <div class="school-grid">{cards}</div>
  </section>
  <section class="school-section" id="o-szkole">
    <h2>{e(data['about']['title'])}</h2>
    <p>{e(data['about']['text'])}</p>
    <div class="school-contact">
      <h3>{e(data['footer']['contact_title'])}</h3>
      <p>{e(data['footer']['company'])}<br />
      {e(data['footer']['address'])}<br />
      {e(data['footer']['nip'])} · {e(data['footer']['regon'])}<br />
      <a href="mailto:{e(data['footer']['email'])}">{e(data['footer']['email'])}</a><br />
      <a href="tel:+48696200390">{e(data['footer']['phone'])}</a></p>
    </div>
  </section>
  <section class="school-section" id="autor">
    <h2>{e(data['author']['title'])}</h2>
    <p>{e(data['author']['text'])}</p>
    <p><a href="{AUTHOR_PATHS[locale]}">{e(data['author']['link_label'])} →</a></p>
  </section>
</main>
<footer class="school-footer">
  <p>{e(data['footer']['copyright'])}</p>
</footer>
</body>
</html>
"""


def build(locales: tuple[str, ...] = ("ru", "pl", "en")) -> list[Path]:
    written = []
    for locale in locales:
        data = json.loads((HOME_JSON / f"{locale}.json").read_text(encoding="utf-8"))
        page = render(locale, data)
        target = SITE / SCHOOL_FILES[locale]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page, encoding="utf-8")
        written.append(target)
        if locale == "pl":
            root = SITE / "index.html"
            root.write_text(page, encoding="utf-8")
            written.append(root)
    return written


def main() -> None:
    locales = tuple(sys.argv[1:]) or ("ru", "pl", "en")
    for path in build(locales):
        print(f"school home: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
