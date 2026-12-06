from datetime import datetime, timezone

import pytest

from app.engine import compute_kundli, place_from_coords
from app.engine.constants import DASHA_TOTAL_YEARS, DAYS_PER_YEAR
from app.engine.geo import to_utc
from app.engine.panchang import karana_name
from app.engine.zodiac import nakshatra_info, navamsa_sign

DELHI = place_from_coords(28.6214, 77.2148, "New Delhi")
NOW = datetime(2026, 12, 6, 18, 0, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def india():
    return compute_kundli(datetime(1947, 8, 15, 0, 0, 0), DELHI, now_utc=NOW)


def test_lagna_and_moon(india):
    assert india["lagna"]["sign"].startswith("Vrishabha")
    moon = next(g for g in india["grahas"] if g["graha"] == "Moon")
    assert moon["nakshatra"]["name"] == "Pushya"
    in_cancer = [g["graha"] for g in india["grahas"] if g["sign"].startswith("Karka")]
    assert set(in_cancer) == {"Sun", "Moon", "Mercury", "Venus", "Saturn"}


def test_vara_uses_sunrise(india):
    v = india["panchang"]["vara"]
    assert v["vara"].startswith("Guruvara")        # Thursday: before Friday's sunrise
    assert v["civil_weekday"].startswith("Shukravara")


def test_ketu_opposite_rahu(india):
    g = {x["graha"]: x["longitude"] for x in india["grahas"]}
    assert abs((g["Ketu"] - g["Rahu"]) % 360 - 180) < 1e-9


def test_mean_node_differs():
    k = compute_kundli(datetime(1947, 8, 15), DELHI, node="mean", now_utc=NOW)
    assert k["meta"]["node_type"] == "Mean Node"


def test_dasha_cycle_is_120_years(india):
    mds = india["dasha"]["mahadashas"][:9]
    s = datetime.fromisoformat(mds[0]["start"])
    e = datetime.fromisoformat(mds[-1]["end"])
    assert abs((e - s).total_seconds() / 86400 - DASHA_TOTAL_YEARS * DAYS_PER_YEAR) < 1
    md = mds[0]
    assert md["antardashas"][0]["lord"] == md["lord"]
    assert md["antardashas"][-1]["end"] == md["end"]
    assert set(india["dasha"]["current"]) == {"mahadasha", "antardasha", "pratyantardasha"}


@pytest.mark.parametrize("lon,expected", [
    (0.1, 0),          # Aries 1st navamsa -> Aries (movable starts from itself)
    (30.1, 9),         # Taurus 1st navamsa -> Capricorn (fixed: 9th from itself)
    (60.1, 6),         # Gemini 1st navamsa -> Libra (dual: 5th from itself)
    (359.9, 11),       # last navamsa of Pisces -> Pisces
])
def test_navamsa_rules(lon, expected):
    assert navamsa_sign(lon) == expected


def test_nakshatra_boundaries():
    assert nakshatra_info(0)["name"] == "Ashwini"
    assert nakshatra_info(13 + 1 / 3 - 1e-9)["pada"] == 4
    assert nakshatra_info(359.99)["name"] == "Revati"


def test_karana_mapping():
    assert karana_name(0) == "Kimstughna"
    assert karana_name(1) == "Bava"
    assert karana_name(7) == "Vishti"
    assert karana_name(56) == "Vishti"
    assert [karana_name(k) for k in (57, 58, 59)] == ["Shakuni", "Chatushpada", "Naga"]


def test_historical_dst_and_gap():
    # New York, 4 Jul 1990 is EDT (-4h); 10 Mar 2024 02:30 does not exist.
    assert to_utc(datetime(1990, 7, 4, 12), "America/New_York").utc_offset_hours == -4
    with pytest.raises(ValueError):
        to_utc(datetime(2024, 3, 10, 2, 30), "America/New_York")
    # India used +05:30 in 1947 but +06:30 war time in 1943 (Kolkata)
    assert to_utc(datetime(1943, 6, 1, 12), "Asia/Kolkata").utc_offset_hours == 6.5


def test_lahiri_in_worker_threads():
    """Swiss Ephemeris settings are thread-local; FastAPI runs sync handlers in a pool."""
    from concurrent.futures import ThreadPoolExecutor

    def moon_nak(_):
        k = compute_kundli(datetime(1947, 8, 15, 0, 0, 0), DELHI, now_utc=NOW)
        return k["meta"]["ayanamsa_value"], next(g for g in k["grahas"] if g["graha"] == "Moon")["nakshatra"]["name"]

    with ThreadPoolExecutor(4) as ex:
        results = set(ex.map(moon_nak, range(8)))
    assert results == {(23.125451, "Pushya")}


def test_monthly_ingress_timing():
    """Ingress times are bisected: the sign just before differs from just after."""
    from app.engine.monthly import monthly_transits
    from app.engine.ephemeris import body
    from app.engine.zodiac import sign_index
    import swisseph as swe
    snaps = monthly_transits(93.98, 37.74, "Asia/Kolkata", NOW, months=2)
    ing = [(g["graha"], i) for m in snaps for g in m["grahas"] for i in g["ingresses"]]
    assert ing, "Sun changes sign every month"
    g, i = next(x for x in ing if x[0] == "Sun")
    t = datetime.fromisoformat(i["at"]).astimezone(timezone.utc)
    jd = swe.julday(t.year, t.month, t.day, t.hour + t.minute / 60 + t.second / 3600)
    assert sign_index(body(jd - 2 / 1440, "Sun").longitude) != sign_index(body(jd + 2 / 1440, "Sun").longitude)
