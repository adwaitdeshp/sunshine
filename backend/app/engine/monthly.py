"""Month-by-month sidereal transit snapshots (Gochar) for monthly predictions.

For each calendar month (in the birth place's timezone) the engine samples
every graha except the Moon at the 1st, 15th and last day at 12:00 local time, and detects
sign changes (ingresses) inside the month by bisection to the minute.
Houses are counted from the natal Moon sign and natal Lagna.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import swisseph as swe

from . import ephemeris as eph
from .constants import GRAHAS, RASHIS
from .geo import jd_to_local
from .zodiac import sign_index


def _jd(dt_utc: datetime) -> float:
    return swe.julday(dt_utc.year, dt_utc.month, dt_utc.day,
                      dt_utc.hour + dt_utc.minute / 60 + dt_utc.second / 3600)


def _local_noon_jd(y: int, m: int, d: int, tz: ZoneInfo) -> float:
    return _jd(datetime(y, m, d, 12, tzinfo=tz).astimezone(timezone.utc))


def _sign_at(jd: float, g: str, node: str) -> int:
    return sign_index(eph.body(jd, g, node=node).longitude)


def _ingress(g: str, jd0: float, jd1: float, node: str) -> float:
    s0 = _sign_at(jd0, g, node)
    for _ in range(30):  # bisection to < 1 minute over a month
        mid = (jd0 + jd1) / 2
        if _sign_at(mid, g, node) == s0:
            jd0 = mid
        else:
            jd1 = mid
        if jd1 - jd0 < 1 / 1440:
            break
    return jd1


def _speed(jd: float, g: str, node: str) -> float:
    return eph.body(jd, g, node=node).speed


def _station(g: str, jd0: float, jd1: float, node: str) -> float:
    """JD where the longitudinal speed changes sign between jd0 and jd1."""
    s0 = _speed(jd0, g, node) < 0
    while jd1 - jd0 > 1 / 24:
        mid = (jd0 + jd1) / 2
        if (_speed(mid, g, node) < 0) == s0:
            jd0 = mid
        else:
            jd1 = mid
    return jd1


def monthly_transits(natal_moon_lon: float, natal_lagna_lon: float, tz_name: str,
                     start: datetime, months: int = 12, node: str = "true") -> list[dict]:
    """`start` is any aware datetime; months start from its local calendar month."""
    eph.configure()
    tz = ZoneInfo(tz_name)
    local = start.astimezone(tz)
    y, m = local.year, local.month
    moon_sign, lagna_sign = sign_index(natal_moon_lon), sign_index(natal_lagna_lon)
    out = []
    for _ in range(months):
        ny, nm = (y + (m == 12), m % 12 + 1)
        last_day = (datetime(ny, nm, 1) - timedelta(days=1)).day
        samples = {"start": _local_noon_jd(y, m, 1, tz), "mid": _local_noon_jd(y, m, 15, tz),
                   "end": _local_noon_jd(y, m, last_day, tz)}
        grahas = []
        for g in (x for x in GRAHAS if x != "Moon"):  # the Moon changes sign every ~2.5 days
            pos = {k: eph.body(jd, g, node=node) for k, jd in samples.items()}
            signs = {k: sign_index(p.longitude) for k, p in pos.items()}
            ingresses = []
            # Check each half separately so a fast graha can show two sign changes.
            for j0, j1 in ((samples["start"], samples["mid"]), (samples["mid"], samples["end"])):
                if _sign_at(j0, g, node) != _sign_at(j1, g, node):
                    t = _ingress(g, j0, j1, node)
                    s_new = _sign_at(t + 1 / 1440, g, node)
                    ingresses.append({"at": jd_to_local(t, tz_name).isoformat(), "sign": RASHIS[s_new],
                                      "house_from_moon": (s_new - moon_sign) % 12 + 1})
            stations = []
            if g not in ("Rahu", "Ketu"):
                for j0, j1 in ((samples["start"], samples["mid"]), (samples["mid"], samples["end"])):
                    if (_speed(j0, g, node) < 0) != (_speed(j1, g, node) < 0):
                        t = _station(g, j0, j1, node)
                        stations.append({"at": jd_to_local(t, tz_name).isoformat(),
                                         "turns": "retrograde" if _speed(t + 0.1, g, node) < 0 else "direct"})
            mid = pos["mid"]
            grahas.append({
                "graha": g,
                "sign_mid": RASHIS[signs["mid"]],
                "sign_index_mid": signs["mid"] + 1,
                "degree_mid": round(mid.longitude % 30, 4),
                "stations": stations,
                "house_from_moon": {k: (s - moon_sign) % 12 + 1 for k, s in signs.items()},
                "house_from_lagna_mid": (signs["mid"] - lagna_sign) % 12 + 1,
                "retrograde_mid": mid.speed < 0,
                "ingresses": ingresses,
            })
        out.append({"month": f"{y:04d}-{m:02d}", "grahas": grahas})
        y, m = ny, nm
    return out
