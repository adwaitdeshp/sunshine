"""Gochar: today's sidereal positions counted from natal Chandra Lagna."""
from __future__ import annotations

from . import ephemeris as eph
from .constants import GRAHAS
from .zodiac import nakshatra_info, sign_block, sign_index


def compute_transits(jd_now: float, natal_moon_lon: float, natal_lagna_lon: float, node: str = "true") -> list[dict]:
    moon_sign = sign_index(natal_moon_lon)
    lagna_sign = sign_index(natal_lagna_lon)
    out = []
    for g in GRAHAS:
        p = eph.body(jd_now, g, node=node)
        s = sign_index(p.longitude)
        out.append({
            "graha": g, **sign_block(p.longitude),
            "nakshatra": nakshatra_info(p.longitude),
            "retrograde": p.speed < 0,
            "house_from_moon": (s - moon_sign) % 12 + 1,
            "house_from_lagna": (s - lagna_sign) % 12 + 1,
        })
    return out


def sade_sati(transits: list[dict]) -> dict:
    sat = next(t for t in transits if t["graha"] == "Saturn")
    h = sat["house_from_moon"]
    phase = {12: "Rising (1st phase)", 1: "Peak (2nd phase)", 2: "Setting (3rd phase)"}.get(h)
    return {"active": phase is not None, "phase": phase,
            "kantaka_or_ashtama": h in (4, 8), "saturn_house_from_moon": h}
