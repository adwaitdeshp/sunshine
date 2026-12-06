"""Panchang at the birth moment: Vara (sunrise-to-sunrise), Tithi, Nakshatra
with Pada, Yoga, Karana, plus the end time of each running limb."""
from __future__ import annotations

from typing import Callable

from . import ephemeris as eph
from .constants import MOVABLE_KARANAS, NAKSHATRA_SPAN, TITHIS, VARAS, YOGAS
from .geo import jd_to_local
from .zodiac import nakshatra_info


def _sun(jd): return eph.body(jd, "Sun").longitude
def _moon(jd): return eph.body(jd, "Moon").longitude
def _elong(jd): return (_moon(jd) - _sun(jd)) % 360.0
def _yoga_sum(jd): return (_moon(jd) + _sun(jd)) % 360.0


def _next_boundary(fn: Callable[[float], float], jd: float, span: float) -> float:
    """JD when fn (a forward-moving angle) next crosses a multiple of span."""
    target = (int(fn(jd) // span) + 1) * span
    t = jd
    for _ in range(50):
        diff = (target - fn(t) + 180.0) % 360.0 - 180.0
        if abs(diff) < 1e-7:
            break
        h = 1e-3
        rate = (((fn(t + h) - fn(t)) + 180.0) % 360.0 - 180.0) / h
        t += diff / rate
    return t


def karana_name(k: int) -> str:
    """k = 0..59 half-tithi index from new moon."""
    if k == 0:
        return "Kimstughna"
    if k == 57:
        return "Shakuni"
    if k == 58:
        return "Chatushpada"
    if k == 59:
        return "Naga"
    return MOVABLE_KARANAS[(k - 1) % 7]


def vedic_day(jd_ut: float, lat: float, lon: float, tz: str, mode: str = "drik") -> dict:
    """The Vedic day containing jd_ut runs from the sunrise at or before it to
    the next sunrise. Its Vara is the weekday of that opening sunrise."""
    # Search from ~1.2 days earlier for successive sunrises until we bracket jd_ut.
    sr = eph.next_sunrise(jd_ut - 1.2, lat, lon, mode=mode)
    while True:
        nxt = eph.next_sunrise(sr + 0.01, lat, lon, mode=mode)
        if nxt > jd_ut:
            break
        sr = nxt
    if sr > jd_ut:  # should not happen, guard anyway
        raise RuntimeError("sunrise bracketing failed")
    sunset = eph.next_sunset(sr, lat, lon, mode=mode)
    sr_local = jd_to_local(sr, tz)
    return {
        "vara": VARAS[sr_local.weekday()],
        "sunrise": sr_local.isoformat(),
        "sunset": jd_to_local(sunset, tz).isoformat(),
        "next_sunrise": jd_to_local(nxt, tz).isoformat(),
        "sunrise_mode": mode,
        "birth_before_civil_midnight_rollover": None,  # filled by caller
        "_jd_sunrise": sr,
    }


def compute_panchang(jd_ut: float, lat: float, lon: float, tz: str, mode: str = "drik") -> dict:
    sun, moon = _sun(jd_ut), _moon(jd_ut)
    elong = (moon - sun) % 360.0

    t_idx = int(elong // 12.0)              # 0..29
    paksha = "Shukla" if t_idx < 15 else "Krishna"
    n_in_paksha = t_idx % 15
    if n_in_paksha == 14:
        t_name = "Purnima" if paksha == "Shukla" else "Amavasya"
    else:
        t_name = TITHIS[n_in_paksha]

    y_idx = int(((sun + moon) % 360.0) // NAKSHATRA_SPAN)
    k_idx = int(elong // 6.0)
    nak = nakshatra_info(moon)

    day = vedic_day(jd_ut, lat, lon, tz, mode)
    day.pop("_jd_sunrise")
    birth_local = jd_to_local(jd_ut, tz)
    day["civil_weekday"] = VARAS[birth_local.weekday()]
    day["birth_before_civil_midnight_rollover"] = day["civil_weekday"] != day["vara"]

    def end(fn, span):
        return jd_to_local(_next_boundary(fn, jd_ut, span), tz).isoformat()

    return {
        "vara": day,
        "tithi": {"index": t_idx + 1, "paksha": paksha, "name": t_name,
                  "fraction_elapsed": round((elong % 12.0) / 12.0, 6),
                  "ends_at": end(_elong, 12.0)},
        "nakshatra": {**nak, "fraction_elapsed": round(nak["fraction_elapsed"], 6),
                      "ends_at": end(_moon, NAKSHATRA_SPAN),
                      "pada_ends_at": end(_moon, NAKSHATRA_SPAN / 4)},
        "yoga": {"index": y_idx + 1, "name": YOGAS[y_idx], "ends_at": end(_yoga_sum, NAKSHATRA_SPAN)},
        "karana": {"index": k_idx + 1, "name": karana_name(k_idx), "ends_at": end(_elong, 6.0)},
    }
