import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("SUNSHINE_NOMINATIM", "0")

from app.api.main import app, parse_time  # noqa: E402
from app.interpret.rules import Chart, dignity  # noqa: E402

DELHI = {"name": "New Delhi", "latitude": 28.62137, "longitude": 77.2148}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def india(client):
    r = client.post("/api/kundli", json={"date": "15/08/1947", "time": "00:00:00", "place": DELHI})
    assert r.status_code == 200
    return r.json()


def test_time_formats():
    assert parse_time("00:00:00") == (0, 0, 0)
    assert parse_time("12:00:00 AM") == (0, 0, 0)
    assert parse_time("12:30 pm") == (12, 30, 0)
    assert parse_time("7:05:09 PM") == (19, 5, 9)
    with pytest.raises(ValueError):
        parse_time("13:00 PM")


def test_bad_date_rejected(client):
    r = client.post("/api/kundli", json={"date": "31/02/2000", "time": "10:00", "place": DELHI})
    assert r.status_code == 422


def test_places_autocomplete(client):
    res = client.get("/api/places", params={"q": "new del"}).json()["results"]
    assert res[0]["name"] == "New Delhi" and res[0]["timezone"] == "Asia/Kolkata"
    res = client.get("/api/places", params={"q": "london, canada"}).json()["results"]
    assert res and all(r["country_code"] == "CA" for r in res)


def test_api_matches_verified_engine(india):
    k = india["kundli"]
    assert k["lagna"]["degree_dms"] == "7°44'34\""
    assert k["panchang"]["vara"]["vara"].startswith("Guruvara")
    assert k["panchang"]["nakshatra"]["name"] == "Pushya"


def test_interpretation_reads_engine_json(india):
    k, i = india["kundli"], india["interpretation"]
    ids = [s["id"] for s in i["sections"]]
    assert ids == ["personality", "current_phase", "career", "finance", "relationships", "health"]
    names = {y["name"] for y in i["yogas"]}
    # Taurus lagna: Saturn rules 9 and 10; five grahas in Cancer with Sun, Mercury
    assert "Yogakaraka" in names and "Budhaditya Yoga" in names
    c = Chart(k)
    assert c.lord_of(1) == "Venus" and c.houses_owned("Saturn") == [9, 10]
    md = k["dasha"]["current"]["mahadasha"]["lord"]
    assert md in i["sections"][1]["summary"]


def test_dignity_table():
    assert dignity("Sun", 0) == "exalted"
    assert dignity("Saturn", 0) == "debilitated"
    assert dignity("Jupiter", 8) == "moolatrikona"
    assert dignity("Moon", 3) == "own sign"


def test_narrative_off_by_default(client):
    os.environ.pop("SUNSHINE_LLM_PROVIDER", None)
    r = client.post("/api/narrative", json={"date": "15/08/1947", "time": "00:00", "place": DELHI})
    assert r.status_code == 503


def test_monthly_predictions(india):
    mo = india["monthly"]["months"]
    assert len(mo) == 12
    first = mo[0]
    assert set(first["areas"]) == {"career", "finance", "relationships", "health"}
    assert first["tone"] in {"favourable", "mixed", "demanding"}
    assert first["dasha"]["mahadasha"] == india["kundli"]["dasha"]["current"]["mahadasha"]["lord"]
    # months are consecutive
    ys = [tuple(map(int, m["month"].split("-"))) for m in mo]
    assert all((b[0] * 12 + b[1]) - (a[0] * 12 + a[1]) == 1 for a, b in zip(ys, ys[1:]))


def test_place_labels_include_state():
    from app.api.places import search_places
    labels = [r["label"] for r in search_places("aurangabad", 5)]
    assert any("Maharashtra" in l for l in labels) and any("Bihar" in l for l in labels)


def test_ashtakavarga_totals(india):
    av = india["kundli"]["ashtakavarga"]
    assert av["sav_total"] == 337 and sum(av["sav"]) == 337
    assert av["bav_totals"] == {"Sun": 48, "Moon": 49, "Mars": 39, "Mercury": 54,
                                "Jupiter": 56, "Venus": 52, "Saturn": 39}
    assert all(0 <= v <= 8 for row in av["bav"].values() for v in row)


def test_month_rating_matches_areas(india):
    from app.interpret.areas import rate
    for m in india["monthly"]["months"]:
        mean = sum(a["score"] for a in m["areas"].values()) / 4
        assert m["rating"] == rate(mean / 1.2)
        # no sentence is shared between two areas
        texts = [f["text"] for a in m["areas"].values() for f in a["factors"]]
        assert len(texts) == len(set(texts))


def test_vedha_blocks_favourable_transit():
    from app.interpret.monthly import Month
    from app.interpret.rules import Chart

    class FakeChart:
        k = {"ashtakavarga": {"bav": {p: [4] * 12 for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")},
                              "sav": [28] * 12}}
    snap = {"grahas": [
        {"graha": "Jupiter", "house_from_moon": {"mid": 11}, "sign_index_mid": 11, "sign_mid": "Kumbha (Aquarius)"},
        {"graha": "Venus", "house_from_moon": {"mid": 8}, "sign_index_mid": 8, "sign_mid": "Vrishchika (Scorpio)"},
    ]}
    M = Month(FakeChart(), snap)
    assert M.vedha_by("Jupiter") == "Venus"     # Jupiter 11th is obstructed by a graha in the 8th
    q_blocked, why = M.quality("Jupiter")
    assert "Vedha" in why and q_blocked < 0.6
    assert Chart  # imported for type reference


def test_avakhada_1947_delhi(india):
    a = india["kundli"]["avakhada"]
    assert a["janma_nakshatra"] == "Pushya" and a["nakshatra_pada"] == 1
    assert a["varna"] == "Brahmin" and a["gana"] == "Deva" and a["yoni"].startswith("Mesha")
    assert a["nadi"].startswith("Madhya") and a["vashya"].startswith("Jalachara")
    assert a["tatva"].startswith("Jala") and a["paya"].startswith("Tamra")
    assert a["janma_tithi"] == "Krishna Trayodashi"


def test_creator_credit(client, india):
    assert india["kundli"]["meta"]["created_by"] == "Adwait Deshpande"
    assert "Adwait Deshpande" in india["interpretation"]["disclaimer"]
    assert client.get("/api/health").headers["X-Created-By"] == "Adwait Deshpande"
