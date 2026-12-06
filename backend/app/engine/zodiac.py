"""Pure longitude arithmetic: sign, nakshatra, pada, D9, DMS formatting."""
from __future__ import annotations

from .constants import NAKSHATRAS, NAKSHATRA_SPAN, PADA_SPAN, RASHIS, RASHI_LORDS, DASHA_SEQUENCE


def sign_index(lon: float) -> int:
    return int((lon % 360.0) // 30.0)


def degree_in_sign(lon: float) -> float:
    return (lon % 360.0) % 30.0


def nakshatra_info(lon: float) -> dict:
    lon %= 360.0
    idx = int(lon // NAKSHATRA_SPAN)
    within = lon - idx * NAKSHATRA_SPAN
    pada = int(within // PADA_SPAN) + 1
    return {
        "index": idx + 1,
        "name": NAKSHATRAS[idx],
        "pada": pada,
        "lord": DASHA_SEQUENCE[idx % 9],
        "fraction_elapsed": within / NAKSHATRA_SPAN,
    }


def navamsa_sign(lon: float) -> int:
    """D9 sign index. Each sign holds 9 navamsas of 3°20'; counting them
    continuously from 0° Aries reproduces the classical rule (movable signs
    start from themselves, fixed from the 9th, dual from the 5th)."""
    return int((lon % 360.0) // (30.0 / 9.0)) % 12


def dms(deg: float) -> str:
    total = round(abs(deg) * 3600)
    d, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{'-' if deg < 0 else ''}{d}°{m:02d}'{s:02d}\""


def sign_block(lon: float) -> dict:
    s = sign_index(lon)
    d = degree_in_sign(lon)
    return {"sign_index": s + 1, "sign": RASHIS[s], "sign_lord": RASHI_LORDS[s],
            "degree": round(d, 6), "degree_dms": dms(d), "longitude": round(lon % 360.0, 6)}
