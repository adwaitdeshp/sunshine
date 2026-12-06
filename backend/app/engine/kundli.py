"""Top-level entry point: birth details in, one structured JSON dict out."""
from __future__ import annotations

from datetime import datetime, timezone

import swisseph as swe

from . import ephemeris as eph
from .constants import RASHIS, RASHI_LORDS
from .ashtakavarga import ashtakavarga
from .avakhada import avakhada
from .dasha import vimshottari
from .geo import Place, jd_to_local, to_utc
from .grahas import compute_grahas
from .panchang import compute_panchang
from .transits import compute_transits, sade_sati
from .zodiac import dms, nakshatra_info, navamsa_sign, sign_block, sign_index

ENGINE_VERSION = "0.1.0"
from ..brand import COPYRIGHT, CREATOR, LICENSE_NAME, SOURCE_URL  # noqa: E402


def _chart(lagna_sign: int, placements: dict[str, int]) -> dict:
    """House-wise chart: house 1..12 -> sign + occupants (whole sign)."""
    houses = []
    for h in range(12):
        s = (lagna_sign + h) % 12
        houses.append({"house": h + 1, "sign_index": s + 1, "sign": RASHIS[s],
                       "lord": RASHI_LORDS[s],
                       "grahas": [g for g, gs in placements.items() if gs == s]})
    return {"lagna_sign_index": lagna_sign + 1, "lagna_sign": RASHIS[lagna_sign], "houses": houses}


def compute_kundli(local_birth: datetime, place: Place, node: str = "true",
                   sunrise_mode: str = "drik", now_utc: datetime | None = None,
                   fold: int = 0) -> dict:
    """local_birth: naive local civil time at the birth place."""
    eph.configure()
    bm = to_utc(local_birth, place.timezone, fold=fold)
    jd = bm.jd_ut

    now_utc = now_utc or datetime.now(timezone.utc)
    jd_now = swe.julday(now_utc.year, now_utc.month, now_utc.day,
                        now_utc.hour + now_utc.minute / 60 + now_utc.second / 3600)

    lagna_lon = eph.ascendant(jd, place.latitude, place.longitude)
    lagna_sign = sign_index(lagna_lon)
    grahas = compute_grahas(jd, lagna_lon, node=node)
    moon_lon = next(g["longitude"] for g in grahas if g["graha"] == "Moon")

    d1 = _chart(lagna_sign, {g["graha"]: g["sign_index"] - 1 for g in grahas})
    d9_lagna = navamsa_sign(lagna_lon)
    d9 = _chart(d9_lagna, {g["graha"]: g["navamsa"]["sign_index"] - 1 for g in grahas})

    transits = compute_transits(jd_now, moon_lon, lagna_lon, node=node)
    panchang = compute_panchang(jd, place.latitude, place.longitude, place.timezone, sunrise_mode)
    moon = next(g for g in grahas if g["graha"] == "Moon")

    return {
        "meta": {
            "created_by": CREATOR,
            "copyright": COPYRIGHT,
            "license": LICENSE_NAME,
            "source_code": SOURCE_URL,
            "engine_version": ENGINE_VERSION,
            "swisseph_version": swe.version,
            "ephemeris_path": eph.EPHE_PATH,
            "zodiac": "sidereal",
            "ayanamsa": "Lahiri (Chitrapaksha)",
            "ayanamsa_value": round(eph.ayanamsa(jd), 6),
            "ayanamsa_dms": dms(eph.ayanamsa(jd)),
            "house_system": "Whole Sign",
            "node_type": "True Node" if node == "true" else "Mean Node",
            "sunrise_mode": sunrise_mode,
            "computed_at_utc": now_utc.replace(microsecond=0).isoformat(),
        },
        "birth": {
            "local_time": bm.local.isoformat(),
            "utc_time": bm.utc.isoformat(),
            "utc_offset_hours": bm.utc_offset_hours,
            "julian_day_ut": round(jd, 8),
            "place": place.to_dict(),
        },
        "lagna": {**sign_block(lagna_lon), "nakshatra": nakshatra_info(lagna_lon),
                  "navamsa_sign": RASHIS[d9_lagna]},
        "panchang": panchang,
        "avakhada": avakhada(sign_index(moon_lon), moon_lon % 30, moon["nakshatra"]["index"] - 1, lagna_sign,
                             panchang["tithi"], moon["nakshatra"], moon["sign"], moon["sign_lord"]),
        "grahas": grahas,
        "charts": {"D1": d1, "D9": d9},
        "ashtakavarga": ashtakavarga({g["graha"]: g["sign_index"] - 1 for g in grahas}, lagna_sign),
        "dasha": vimshottari(moon_lon, jd, place.timezone, jd_now),
        "transits": {
            "as_of_local": jd_to_local(jd_now, place.timezone).isoformat(),
            "chandra_lagna": RASHIS[sign_index(moon_lon)],
            "positions": transits,
            "sade_sati": sade_sati(transits),
        },
    }
