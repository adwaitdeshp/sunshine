"""Languages and PDF export. Created by Adwait Deshpande."""
import os
import re

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("SUNSHINE_NOMINATIM", "0")

from app.api.main import app  # noqa: E402
from app.i18n import LANGUAGES, T, ordinal, term, use_lang  # noqa: E402
from app.i18n.extract import missing  # noqa: E402

DELHI = {"name": "New Delhi", "latitude": 28.62137, "longitude": 77.2148}
BIRTH = {"date": "15/08/1947", "time": "00:00:00", "place": DELHI}
DEVANAGARI = re.compile(r"[ऀ-ॿ]")


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.mark.parametrize("lang", [code for code in LANGUAGES if code != "en"])
def test_catalog_complete(lang):
    """Every English sentence and term used in predictions and the PDF has a translation."""
    gaps = missing(lang)
    assert gaps == {"messages": [], "terms": []}, gaps


@pytest.mark.parametrize("lang", [code for code in LANGUAGES if code != "en"])
def test_placeholders_match(lang):
    from app.i18n import catalog
    for en, tr in catalog(lang)["messages"].items():
        assert sorted(re.findall(r"\{(\w+)\}", en)) == sorted(re.findall(r"\{(\w+)\}", tr)), en


def test_helpers():
    assert ordinal(10) == "10th"
    with use_lang("hi"):
        assert ordinal(10) == "दशम" and term("Jupiter") == "गुरु" and T("Career") == "करियर"
    with use_lang("mr"):
        assert term("Saturn") == "शनी" and term("Mesha (Aries)") == "मेष"
    assert term("Jupiter") == "Jupiter"


def test_english_unchanged(client):
    r = client.post("/api/kundli", json=BIRTH).json()
    text = " ".join(s["summary"] for s in r["interpretation"]["sections"])
    assert "Lagna" in text and not DEVANAGARI.search(text)
    assert r["i18n"]["lang"] == "en"


@pytest.mark.parametrize("lang", ["hi", "mr"])
def test_predictions_translated(client, lang):
    r = client.post("/api/kundli", json={**BIRTH, "lang": lang}).json()
    sections = r["interpretation"]["sections"]
    assert all(DEVANAGARI.search(s["summary"]) for s in sections)
    assert all(DEVANAGARI.search(f["text"]) for s in sections for f in s["factors"])
    assert all(DEVANAGARI.search(m["summary"]) for m in r["monthly"]["months"])
    assert r["i18n"]["terms"]["Moon"] == "चंद्र"
    # canonical engine data stays English
    assert r["kundli"]["lagna"]["sign"] == "Vrishabha (Taurus)"


def test_unknown_language_rejected(client):
    assert client.post("/api/kundli", json={**BIRTH, "lang": "xx"}).status_code == 422
    assert client.get("/api/i18n", params={"lang": "xx"}).status_code == 404


def test_pdf(client):
    pytest.importorskip("weasyprint")
    r = client.post("/api/pdf", json={**BIRTH, "lang": "mr", "chart_style": "south"})
    if r.status_code == 503:
        pytest.skip("Pango not installed here")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF")
    from app.pdf import report_html
    from app.api.main import _compute, _monthly, BirthIn
    from app.interpret import interpret
    k = _compute(BirthIn(**BIRTH))
    with use_lang("hi"):
        html = report_html(k, interpret(k), _monthly(k, "true"))
    assert 'class="watermark">Created by Adwait Deshpande' in html  # repeated on every page
    assert "Created by Adwait Deshpande" in html.split("@bottom-left")[1][:200]  # footer credit
    assert "वैदिक जन्म कुंडली" in html
