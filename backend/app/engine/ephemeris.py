"""Swiss Ephemeris wrapper, configured strictly for sidereal (Nirayana) Lahiri.

Every longitude produced by this module is sidereal. Nothing here is
approximated: all positions come from swe.calc_ut / swe.houses_ex.
"""
from __future__ import annotations

import os
import threading
from dataclasses import dataclass
from pathlib import Path

import swisseph as swe

EPHE_PATH = os.environ.get("SUNSHINE_EPHE_PATH", str(Path(__file__).resolve().parents[2] / "ephe"))

# Swiss Ephemeris keeps its settings (ephemeris path, sidereal mode) in
# thread-local storage, so a worker thread that was never configured silently
# falls back to the default ayanamsa (Fagan/Bradley). Configure per thread.
_tls = threading.local()


def configure() -> None:
    """Idempotent per-thread Swiss Ephemeris setup (sidereal Lahiri)."""
    if getattr(_tls, "configured", False):
        return
    swe.set_ephe_path(EPHE_PATH)
    swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
    _tls.configured = True


def calc_flags() -> int:
    return swe.FLG_SWIEPH | swe.FLG_SPEED | swe.FLG_SIDEREAL


PLANET_IDS = {
    "Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY,
    "Jupiter": swe.JUPITER, "Venus": swe.VENUS, "Saturn": swe.SATURN,
}


@dataclass(frozen=True)
class BodyPosition:
    longitude: float   # sidereal, 0..360
    latitude: float
    speed: float       # deg/day in longitude (negative = retrograde)


def julday_utc(year: int, month: int, day: int, hour_decimal: float) -> float:
    return swe.julday(year, month, day, hour_decimal, swe.GREG_CAL)


def body(jd_ut: float, name: str, node: str = "true") -> BodyPosition:
    """Sidereal position of a graha. Ketu is derived as Rahu + 180°."""
    configure()
    if name in ("Rahu", "Ketu"):
        pid = swe.TRUE_NODE if node == "true" else swe.MEAN_NODE
        xx, _ = swe.calc_ut(jd_ut, pid, calc_flags())
        lon = xx[0] % 360.0
        if name == "Ketu":
            return BodyPosition((lon + 180.0) % 360.0, -xx[1], xx[3])
        return BodyPosition(lon, xx[1], xx[3])
    xx, _ = swe.calc_ut(jd_ut, PLANET_IDS[name], calc_flags())
    return BodyPosition(xx[0] % 360.0, xx[1], xx[3])


def ascendant(jd_ut: float, lat: float, lon: float) -> float:
    """Sidereal Lagna longitude. House system 'W' (whole sign); the
    ascendant point itself is independent of the house system."""
    configure()
    _cusps, ascmc = swe.houses_ex(jd_ut, lat, lon, b"W", swe.FLG_SIDEREAL)
    return ascmc[0] % 360.0


def ayanamsa(jd_ut: float) -> float:
    configure()
    return swe.get_ayanamsa_ut(jd_ut)


# Sunrise conventions -------------------------------------------------------
# "drik"  : upper limb on the horizon, with atmospheric refraction
#           (Swiss Ephemeris default; what most modern panchangs publish).
# "hindu" : centre of disc, no refraction (SE_BIT_HINDU_RISING),
#           traditional Surya Siddhanta-style convention.
SUNRISE_MODES = {
    "drik": swe.CALC_RISE,
    "hindu": swe.CALC_RISE | swe.BIT_HINDU_RISING,
}


def next_sunrise(jd_ut: float, lat: float, lon: float, alt: float = 0.0, mode: str = "drik") -> float:
    """First sunrise strictly after jd_ut."""
    configure()
    res, tret = swe.rise_trans(jd_ut, swe.SUN, SUNRISE_MODES[mode], (lon, lat, alt),
                               1013.25, 15.0, swe.FLG_SWIEPH)
    if res != 0:
        raise ValueError("Sun does not rise at this location/date (polar day/night).")
    return tret[0]


def next_sunset(jd_ut: float, lat: float, lon: float, alt: float = 0.0, mode: str = "drik") -> float:
    configure()
    rsmi = swe.CALC_SET | (swe.BIT_HINDU_RISING if mode == "hindu" else 0)
    res, tret = swe.rise_trans(jd_ut, swe.SUN, rsmi, (lon, lat, alt), 1013.25, 15.0, swe.FLG_SWIEPH)
    if res != 0:
        raise ValueError("Sun does not set at this location/date (polar day/night).")
    return tret[0]
