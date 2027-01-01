"""Full English-course publication contracts (EN counterpart of test_pl_shell)."""

import sys
from pathlib import Path

from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from localization import ROOT, Routes, read_json
import validate_en_complete
import validate_en_leakage
import validate_en_terminology

SITE = ROOT / "site"


def test_complete_corpus_contract():
    assert validate_en_complete.validate() == {
        "routes": 1160, "chapters": 24, "lessons": 624, "practice": 493, "projects": 13,
    }


def test_en_homepage_catalogs_are_fully_enabled():
    soup = BeautifulSoup((SITE / "en/python-from-scratch/index.html").read_text(encoding="utf-8"), "html.parser")
    assert soup.html["lang"] == "en"
    assert len(soup.select("a.jn-card")) == 24
    assert len(soup.select(".practice-chapter-group")) == 24
    assert len(soup.select(".practice-lesson-row[href]")) == 493
    assert len(soup.select("a.project-card")) == 13
    assert not soup.select(
        ".jn-card[aria-disabled], .practice-chapter-group[aria-disabled], "
        ".project-card[aria-disabled], #spravochnik .reference-card[aria-disabled]"
    )


def test_all_english_pages_have_no_accidental_cyrillic():
    routes = Routes()
    for page_id in routes.pages:
        path = SITE / routes.available(page_id)["en"].lstrip("/")
        assert validate_en_leakage.find_leaks(path.read_text(encoding="utf-8"), set()) == []


def test_binding_terminology_across_complete_corpus():
    assert validate_en_terminology.validate() == 1160


def test_translation_memory_contract():
    memory = read_json(ROOT / "manifest/i18n/content/en/course_translation_memory.json")
    assert memory["source_locale"] == "ru" and memory["target_locale"] == "en"
    assert len(memory["entries"]) == len(memory["sources"]) >= 26000
    assert all(memory["entries"].values())
