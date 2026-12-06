"""Vimshottari Dasha: Mahadasha -> Antardasha -> Pratyantardasha.

Balance at birth is taken from the Moon's exact sidereal longitude within its
nakshatra. Durations use 365.25-day years; all arithmetic is done in Julian
days so there is no calendar rounding until display.
"""
from __future__ import annotations

from .constants import DASHA_SEQUENCE, DASHA_TOTAL_YEARS, DASHA_YEARS, DAYS_PER_YEAR, NAKSHATRA_SPAN
from .geo import jd_to_local


def _rotate(start_lord: str) -> list[str]:
    i = DASHA_SEQUENCE.index(start_lord)
    return DASHA_SEQUENCE[i:] + DASHA_SEQUENCE[:i]


def _subperiods(parent_start: float, parent_days: float, parent_lord: str) -> list[tuple[str, float, float]]:
    out, t = [], parent_start
    for lord in _rotate(parent_lord):
        d = parent_days * DASHA_YEARS[lord] / DASHA_TOTAL_YEARS
        out.append((lord, t, t + d))
        t += d
    return out


def vimshottari(moon_lon: float, jd_birth: float, tz: str, jd_now: float,
                cycles_years: float = 120.0) -> dict:
    moon_lon %= 360.0
    nak_idx = int(moon_lon // NAKSHATRA_SPAN)
    elapsed_frac = (moon_lon - nak_idx * NAKSHATRA_SPAN) / NAKSHATRA_SPAN
    first_lord = DASHA_SEQUENCE[nak_idx % 9]
    first_days = DASHA_YEARS[first_lord] * DAYS_PER_YEAR
    # The first Mahadasha notionally began before birth.
    t = jd_birth - elapsed_frac * first_days
    end_limit = jd_birth + cycles_years * DAYS_PER_YEAR

    def fmt(jd): return jd_to_local(jd, tz).isoformat()

    mahadashas, current = [], {}
    order = _rotate(first_lord)
    k = 0
    while t < end_limit:
        md_lord = order[k % 9]
        md_days = DASHA_YEARS[md_lord] * DAYS_PER_YEAR
        md = {"lord": md_lord, "start": fmt(t), "end": fmt(t + md_days),
              "years": DASHA_YEARS[md_lord], "antardashas": []}
        md_active = t <= jd_now < t + md_days
        if md_active:
            current["mahadasha"] = {k_: md[k_] for k_ in ("lord", "start", "end")}
        for ad_lord, a0, a1 in _subperiods(t, md_days, md_lord):
            ad = {"lord": ad_lord, "start": fmt(a0), "end": fmt(a1), "pratyantardashas": []}
            if a0 <= jd_now < a1:
                current["antardasha"] = {"lord": ad_lord, "start": ad["start"], "end": ad["end"]}
            for pd_lord, p0, p1 in _subperiods(a0, a1 - a0, ad_lord):
                pd = {"lord": pd_lord, "start": fmt(p0), "end": fmt(p1)}
                if p0 <= jd_now < p1:
                    pd["active"] = True
                    current["pratyantardasha"] = dict(pd)
                ad["pratyantardashas"].append(pd)
            ad["active"] = a0 <= jd_now < a1
            md["antardashas"].append(ad)
        md["active"] = md_active
        mahadashas.append(md)
        t += md_days
        k += 1

    balance_years = (1 - elapsed_frac) * DASHA_YEARS[first_lord]
    y = int(balance_years)
    rem_m = (balance_years - y) * 12
    m = int(rem_m)
    d = (rem_m - m) * DAYS_PER_YEAR / 12
    return {
        "system": "Vimshottari",
        "year_length_days": DAYS_PER_YEAR,
        "moon_nakshatra_lord": first_lord,
        "balance_at_birth": {"lord": first_lord, "years": round(balance_years, 6),
                             "ymd": f"{y}y {m}m {d:.1f}d"},
        "current": current,
        "mahadashas": mahadashas,
    }
