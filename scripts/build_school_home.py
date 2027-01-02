#!/usr/bin/env python3
"""Build the Cartesian School homepage (school index) in RU/PL/EN.

Texts live in manifest/i18n/home/{ru,pl,en}.json — one file per language,
identical key structure; this script only renders them.

Outputs:
  site/index.html          (PL, canonical -> /pl/)
  site/ru/index.html       (RU)
  site/pl/index.html       (PL)
  site/en/index.html       (EN)
  site/pl/o-szkole/index.html, site/en/about-school/index.html,
  site/ru/o-shkole/index.html  (separate "About the school" pages)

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
ABOUT_PATHS = {"ru": "/ru/o-shkole/", "pl": "/pl/o-szkole/", "en": "/en/about-school/"}
ABOUT_FILES = {
    "ru": "ru/o-shkole/index.html",
    "pl": "pl/o-szkole/index.html",
    "en": "en/about-school/index.html",
}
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


def _langs(locale: str, paths: dict = SCHOOL_PATHS) -> str:
    parts = []
    for code in ("pl", "en", "ru"):
        if code == locale:
            parts.append(f'<span lang="{code}" aria-current="true">{LABELS[code]}</span>')
        else:
            parts.append(
                f'<a lang="{code}" hreflang="{code}" href="{paths[code]}">{LABELS[code]}</a>'
            )
    return '<nav class="school-langs" aria-label="Language">' + "".join(parts) + "</nav>"


def _header(locale: str, data: dict, *, about_page: bool = False) -> str:
    e = html.escape
    courses_href = f"{SCHOOL_PATHS[locale]}#kursy" if about_page else "#kursy"
    about_current = ' aria-current="page"' if about_page else ""
    langs = _langs(locale, ABOUT_PATHS if about_page else SCHOOL_PATHS)
    return f"""<header class="school-header">
  <a class="school-brand" href="{SCHOOL_PATHS[locale]}">
    <img src="/assets/img/logo-sphere.png" alt="Cartesian School" />
    <span><span class="school-brand-name">Cartesian <span class="school-word">School</span></span>
    <span class="school-brand-sub">{e(data['brand_subtitle'])}</span></span>
  </a>
  <nav class="school-nav">
    <a href="{courses_href}">{e(data['nav']['courses'])}</a>
    <a href="{ABOUT_PATHS[locale]}"{about_current}>{e(data['nav']['about'])}</a>
    <a href="{AUTHOR_PATHS[locale]}">{e(data['nav']['author'])}</a>
  </nav>
  {langs}
</header>"""


# Social links given by Siergej (2027-01-02), shown as icons above the
# copyright line in the footer of the school index and the About page.
SOCIAL_LINKS = (
    ("Facebook", "https://www.facebook.com/share/1Ce3Ehx8AV/",
     '<path d="M13.5 22v-8h2.7l.4-3.2h-3.1V8.7c0-.9.3-1.6 1.7-1.6h1.5V4.2c-.3 0-1.2-.1-2.3-.1-2.3 0-3.9 1.4-3.9 4v2.7H7.8V14h2.7v8z"/>'),
    ("Instagram", "https://www.instagram.com/cartesian.school/",
     '<rect x="3" y="3" width="18" height="18" rx="5" fill="none" stroke="currentColor" stroke-width="1.8"/>'
     '<circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="1.8"/>'
     '<circle cx="17.2" cy="6.8" r="1.1"/>'),
    ("GitHub", "https://github.com/Cartesian-School",
     '<path d="M12 2a10 10 0 0 0-3.2 19.5c.5.1.7-.2.7-.5v-1.7c-2.8.6-3.4-1.3-3.4-1.3-.4-1.2-1.1-1.5-1.1-1.5-.9-.6.1-.6.1-.6 1 .1 1.5 1 1.5 1 .9 1.6 2.4 1.1 3 .9.1-.7.4-1.1.6-1.4-2.2-.2-4.6-1.1-4.6-4.9 0-1.1.4-2 1-2.7-.1-.2-.4-1.2.1-2.6 0 0 .8-.3 2.7 1a9.4 9.4 0 0 1 5 0c1.9-1.3 2.7-1 2.7-1 .5 1.4.2 2.4.1 2.6.6.7 1 1.6 1 2.7 0 3.8-2.4 4.7-4.6 4.9.4.3.7.9.7 1.9V21c0 .3.2.6.7.5A10 10 0 0 0 12 2z"/>'),
    ("WhatsApp", "https://wa.me/48696200390",
     '<path d="M12 3a9 9 0 0 0-7.8 13.5L3 21l4.6-1.2A9 9 0 1 0 12 3z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/>'
     '<path d="M8.8 7.6c.2-.5.5-.5.8-.5h.6c.2 0 .4 0 .6.5l.8 1.9c.1.2 0 .5-.1.7l-.6.7c.7 1.4 1.9 2.6 3.3 3.3l.7-.6c.2-.1.5-.2.7-.1l1.9.8c.5.2.5.4.5.6v.6c0 .3 0 .6-.5.8-3.6 1.4-9.5-4.5-8.1-8.1.1-.3.2-.5.4-.6z"/>'),
    ("LinkedIn", "https://www.linkedin.com/company/cartesian-school/",
     '<path d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM3 9h4v12H3zM9 9h3.8v1.7h.1c.5-1 1.8-2 3.8-2 4 0 4.8 2.7 4.8 6.1V21h-4v-5.5c0-1.3 0-3-1.9-3s-2.1 1.4-2.1 2.9V21H9z"/>'),
    ("YouTube", "https://www.youtube.com/@CS-CartesianSchool",
     '<path d="M23 12s0-3.9-.5-5.6a2.9 2.9 0 0 0-2-2C18.6 4 12 4 12 4s-6.6 0-8.5.4a2.9 2.9 0 0 0-2 2C1 8.1 1 12 1 12s0 3.9.5 5.6a2.9 2.9 0 0 0 2 2c1.9.4 8.5.4 8.5.4s6.6 0 8.5-.4a2.9 2.9 0 0 0 2-2c.5-1.7.5-5.6.5-5.6zM9.8 15.5v-7l6 3.5z"/>'),
)


def _footer(data: dict) -> str:
    e = html.escape
    links = "".join(
        f'<a class="school-social-link" href="{url}" target="_blank" rel="noopener" '
        f'aria-label="{name}" title="{name}">'
        f'<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">{icon}</svg></a>'
        for name, url, icon in SOCIAL_LINKS
    )
    return f"""<footer class="school-footer">
  <nav class="school-social" aria-label="{e(data['footer']['social_label'])}">{links}</nav>
  <p>{e(data['footer']['copyright'])}</p>
</footer>"""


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
    def card(c: dict) -> str:
        # Siergej's artwork (2027-01-02) as a card header where it fits the
        # topic; cards without an image keep their stroke icon.
        image = (
            f'<img class="school-card-img" src="/assets/img/courses/{e(c["image"])}" '
            f'alt="{e(c["image_alt"])}" loading="lazy" />'
            if c.get("image") else ""
        )
        return (
            f'<article class="school-card{" has-img" if image else ""}" style="--accent:{e(c["accent"])}">'
            + image
            + f'<div class="school-card-top"><div class="school-icon">{_icon(c["icon"])}</div>'
            f'<span class="school-soon">{e(data["soon"])}</span></div>'
            f"<h3>{e(c['title'])}</h3><p>{e(c['description'])}</p>"
            f'<span class="soon-link">{e(data["soon"])} →</span></article>'
        )

    cards = "".join(card(c) for c in data["courses"])
    points = "".join(f"<span>{e(p)}</span>" for p in hero["points"])
    meta = "".join(f"<span>{e(m)}</span>" for m in featured["meta"])
    return f"""<!DOCTYPE html>
<html lang="{locale}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{e(data['meta']['title'])}</title>
<meta name="description" content="{e(data['meta']['description'])}" />
<link rel="icon" href="/assets/img/logo-sphere.png" />
<link rel="stylesheet" href="/assets/css/school-home.css" />
</head>
<body>
{_header(locale, data)}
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
</main>
{_footer(data)}
<script src="/assets/js/puszek-chat.js" defer></script>
</body>
</html>
"""


def render_about(locale: str, data: dict) -> str:
    e = html.escape
    about = data["about"]
    footer = data["footer"]
    words = about["title"].rsplit(" ", 1)
    title = (
        e(words[0]) + f' <span class="school-word">{e(words[1])}</span>'
        if len(words) > 1 else e(about["title"])
    )
    # Gallery of the school directions using Siergej's artwork (2027-01-02),
    # captioned with the matching course titles.
    gallery = "".join(
        f'<figure class="about-gallery-item">'
        f'<img src="/assets/img/courses/{e(c["image"])}" alt="{e(c["image_alt"])}" loading="lazy" />'
        f"<figcaption>{e(c['title'])}</figcaption></figure>"
        for c in data["courses"] if c.get("image")
    )
    return f"""<!DOCTYPE html>
<html lang="{locale}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{e(about['meta_title'])}</title>
<meta name="description" content="{e(about['meta_description'])}" />
<link rel="icon" href="/assets/img/logo-sphere.png" />
<link rel="stylesheet" href="/assets/css/school-home.css" />
</head>
<body>
{_header(locale, data, about_page=True)}
<main class="school-main">
  <section class="about-hero">
    <div>
      <span class="school-badge">✦ Cartesian School</span>
      <h1>{title}</h1>
      <p class="about-lead">{e(about['text'])}</p>
      <a class="school-cta" href="{SCHOOL_PATHS[locale]}#kursy">{e(data['hero']['cta'])} →</a>
    </div>
    <img class="about-logo" src="/assets/img/logo-sphere.png" alt="Cartesian School" />
  </section>
  <section class="about-gallery">
    <h2>{e(about['gallery_title'])}</h2>
    <div class="about-gallery-grid">{gallery}</div>
  </section>
  <section class="about-contact-card">
    <h2>{e(footer['contact_title'])}</h2>
    <p class="about-company">{e(footer['company'])}</p>
    <p>{e(footer['address'])}<br />
    {e(footer['nip'])} · {e(footer['regon'])}</p>
    <div class="about-contact-actions">
      <a class="school-cta" href="mailto:{e(footer['email'])}">{e(footer['email'])}</a>
      <a class="about-phone" href="tel:+48696200390">{e(footer['phone'])}</a>
    </div>
  </section>
</main>
{_footer(data)}
<script src="/assets/js/puszek-chat.js" defer></script>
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
        about_target = SITE / ABOUT_FILES[locale]
        about_target.parent.mkdir(parents=True, exist_ok=True)
        about_target.write_text(render_about(locale, data), encoding="utf-8")
        written.append(about_target)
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
