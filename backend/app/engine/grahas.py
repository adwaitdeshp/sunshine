"""Graha positions with whole-sign houses, retrogression and combustion."""
from __future__ import annotations

from . import ephemeris as eph
from .constants import COMBUSTION_ORBS, GRAHAS, RASHIS
from .zodiac import navamsa_sign, nakshatra_info, sign_block, sign_index


def angular_distance(a: float, b: float) -> float:
    d = abs((a - b) % 360.0)
    return min(d, 360.0 - d)


def compute_grahas(jd_ut: float, lagna_lon: float, node: str = "true") -> list[dict]:
    lagna_sign = sign_index(lagna_lon)
    positions = {g: eph.body(jd_ut, g, node=node) for g in GRAHAS}
    sun_lon = positions["Sun"].longitude
    out = []
    for g in GRAHAS:
        p = positions[g]
        sb = sign_block(p.longitude)
        retro = p.speed < 0
        combust = None
        if g in COMBUSTION_ORBS:
            orb = COMBUSTION_ORBS[g][1 if retro else 0]
            dist = angular_distance(p.longitude, sun_lon)
            combust = {"is_combust": dist <= orb, "distance_from_sun": round(dist, 4), "orb": orb}
        d9 = navamsa_sign(p.longitude)
        out.append({
            "graha": g,
            **sb,
            "house": (sign_index(p.longitude) - lagna_sign) % 12 + 1,
            "nakshatra": nakshatra_info(p.longitude),
            "speed": round(p.speed, 6),
            "retrograde": retro,
            "combustion": combust,
            "navamsa": {"sign_index": d9 + 1, "sign": RASHIS[d9]},
        })
    return out
