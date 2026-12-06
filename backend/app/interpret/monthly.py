"""Month-by-month predictions from the running Vimshottari periods and Gochar.

Reads only engine output: the dasha tree in the kundli JSON and the monthly
transit snapshots from engine.monthly. Gochar results follow the classical
favourable houses counted from the natal Moon (Phaladeepika / BPHS); Vedha
(obstruction) is not applied, which the output says.
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from ..engine.constants import RASHI_LORDS
from .rules import CHALLENGING, NEUTRAL, POSITIVE, Chart, _ord, strength
from .tables import HOUSE_TOPICS, KARAKAS

GOOD_FROM_MOON = {
    "Sun": {3, 6, 10, 11}, "Mars": {3, 6, 11}, "Mercury": {2, 4, 6, 8, 10, 11},
    "Jupiter": {2, 5, 7, 9, 11}, "Venus": {1, 2, 3, 4, 5, 8, 9, 11, 12},
    "Saturn": {3, 6, 11}, "Rahu": {3, 6, 11}, "Ketu": {3, 6, 11},
}
WEIGHT = {"Jupiter": 2.0, "Saturn": 2.0, "Rahu": 1.0, "Ketu": 0.75, "Sun": 1.0, "Mars": 1.0,
          "Mercury": 0.5, "Venus": 0.75}
AREAS = {
    "career": ("Career", {10, 11, 6, 3}, {"Sun", "Saturn", "Mars", "Mercury"}),
    "finance": ("Finance", {2, 11, 5, 9}, {"Jupiter", "Venus", "Mercury"}),
    "relationships": ("Relationships", {7, 5, 1}, {"Venus", "Jupiter", "Mars"}),
    "health": ("Health", {1, 6, 8, 12}, {"Sun", "Mars", "Saturn"}),
}
# Share of houses that are favourable, so a transit's score is centred on zero:
# Saturn is favourable in only 3 of 12 houses, so its "bad" houses weigh less.
BASE_RATE = {g: len(h) / 12 for g, h in GOOD_FROM_MOON.items()}


def _transit_value(g: str, h: int) -> float:
    p = BASE_RATE[g]
    return WEIGHT[g] * ((1 - p) if h in GOOD_FROM_MOON[g] else -p)


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def _eng(sign: str) -> str:
    return sign.split("(")[-1].rstrip(")")


def _dt(iso: str) -> datetime:
    return datetime.fromisoformat(iso)


def _periods_in(dasha: dict, m_start: datetime, m_end: datetime) -> dict:
    md_mid = ad_mid = None
    pds = []
    mid = m_start + (m_end - m_start) / 2
    for md in dasha["mahadashas"]:
        if _dt(md["end"]) <= m_start or _dt(md["start"]) >= m_end:
            continue
        if _dt(md["start"]) <= mid < _dt(md["end"]):
            md_mid = md["lord"]
        for ad in md["antardashas"]:
            if _dt(ad["end"]) <= m_start or _dt(ad["start"]) >= m_end:
                continue
            if _dt(ad["start"]) <= mid < _dt(ad["end"]):
                ad_mid = ad["lord"]
            for pd in ad["pratyantardashas"]:
                if _dt(pd["end"]) > m_start and _dt(pd["start"]) < m_end:
                    pds.append({"md": md["lord"], "ad": ad["lord"], "lord": pd["lord"],
                                "start": pd["start"], "end": pd["end"]})
    return {"mahadasha": md_mid, "antardasha": ad_mid, "pratyantardashas": pds}


def _f(text, tone, basis, area=None):
    return {"text": text, "tone": tone, "basis": basis, **({"area": area} if area else {})}


def _gochar_line(g: str, h: int, retro: bool) -> tuple[str, str]:
    good = h in GOOD_FROM_MOON[g]
    topic = HOUSE_TOPICS[h]
    r = " (retrograde, so results come slowly or revisit old matters)" if retro and g not in ("Rahu", "Ketu") else ""
    if good:
        return POSITIVE, f"{g} in the {_ord(h)} from the Moon supports {topic}{r}."
    return CHALLENGING if WEIGHT[g] >= 1 else NEUTRAL, f"{g} in the {_ord(h)} from the Moon asks for care with {topic}{r}."


def monthly_predictions(k: dict, months: list[dict]) -> dict:
    c = Chart(k)
    tz = k["birth"]["place"]["timezone"]
    out = []
    for mo in months:
        y, m = map(int, mo["month"].split("-"))
        ny, nm = (y + (m == 12), m % 12 + 1)
        m_start = datetime(y, m, 1, tzinfo=ZoneInfo(tz))
        m_end = datetime(ny, nm, 1, tzinfo=ZoneInfo(tz))
        per = _periods_in(k["dasha"], m_start, m_end)
        g = {x["graha"]: x for x in mo["grahas"]}
        score = 0.0
        highlights, areas = [], {a: [] for a in AREAS}

        # Dasha layer
        for level, lord in (("Mahadasha", per["mahadasha"]), ("Antardasha", per["antardasha"])):
            if not lord:
                continue
            st = strength(c, lord)
            owned = c.houses_owned(lord)
            rules_txt = (f"rules H{', H'.join(map(str, owned))}" if owned
                         else f"acts for {RASHI_LORDS[c.sign[lord]]}")
            tone = POSITIVE if st["score"] >= 1 else CHALLENGING if st["score"] <= -1 else NEUTRAL
            score += {POSITIVE: 0.75, CHALLENGING: -0.75, NEUTRAL: 0}[tone] * (1 if level == "Antardasha" else 0.5)
            if lord in g:
                th = g[lord]["house_from_moon"]["mid"]
                good = th in GOOD_FROM_MOON[lord]
                highlights.append(_f(
                    f"{level} lord {lord} ({st['label']} natally, {rules_txt}) is "
                    f"transiting the {_ord(th)} from the Moon: "
                    + ("its period themes get practical support this month." if good
                       else "its period themes need patience this month."),
                    POSITIVE if good and tone != CHALLENGING else CHALLENGING if not good and tone == CHALLENGING else NEUTRAL,
                    f"{c.place(lord)}; transit {lord} in {_eng(g[lord]['sign_mid'])}"))
        for pd in per["pratyantardashas"]:
            st = strength(c, pd["lord"])
            tone = POSITIVE if st["score"] >= 1 else CHALLENGING if st["score"] <= -1 else NEUTRAL
            score += {POSITIVE: 0.4, CHALLENGING: -0.4, NEUTRAL: 0}[tone]
            highlights.append(_f(
                f"Pratyantardasha {pd['md']}/{pd['ad']}/{pd['lord']} ({pd['start'][:10]} to {pd['end'][:10]}): "
                f"{KARAKAS[pd['lord']]} come to the fore; {pd['lord']} is {st['label']} in the birth chart.",
                tone, c.place(pd["lord"])))

        # Gochar layer
        contrib = []
        for name in ("Jupiter", "Saturn", "Rahu", "Ketu", "Sun", "Mars", "Mercury", "Venus"):
            t = g[name]
            h = t["house_from_moon"]["mid"]
            tone, text = _gochar_line(name, h, t["retrograde_mid"])
            value = _transit_value(name, h)
            score += value
            contrib.append((value, name, h))
            basis = f"transit {name} in {_eng(t['sign_mid'])}, {_ord(h)} from Moon, {_ord(t['house_from_lagna_mid'])} from Lagna"
            for a, (_title, houses, karakas) in AREAS.items():
                if h in houses or (name in karakas and WEIGHT[name] >= 1):
                    areas[a].append(_f(text, tone, basis) | {"value": round(value, 2)})
            if WEIGHT[name] >= 2:
                highlights.append(_f(text, tone, basis))
            for ing in t["ingresses"]:
                ih = ing["house_from_moon"]
                itone = POSITIVE if ih in GOOD_FROM_MOON[name] else CHALLENGING if WEIGHT[name] >= 1 else NEUTRAL
                highlights.append(_f(
                    f"{name} enters {_eng(ing['sign'])} on {ing['at'][:10]}, "
                    f"the {_ord(ih)} from the Moon ({HOUSE_TOPICS[ih]}).", itone,
                    f"{name} ingress {ing['at'][:16].replace('T', ' ')}"))

        sat_h = g["Saturn"]["house_from_moon"]["mid"]
        if sat_h in (12, 1, 2):
            phase = {12: "rising", 1: "peak", 2: "setting"}[sat_h]
            highlights.append(_f(f"Sade Sati ({phase} phase) continues: keep commitments steady and avoid big gambles.",
                                 CHALLENGING, f"transit Saturn {_ord(sat_h)} from Moon"))

        best = max(contrib)
        worst = min(contrib)
        pd_now = "/".join(filter(None, [per["mahadasha"], per["antardasha"]]))
        summary = (f"{pd_now} period. Best support from {best[1]} ({_ord(best[2])} from Moon: "
                   f"{HOUSE_TOPICS[best[2]].split(',')[0]}); "
                   f"most care needed with {HOUSE_TOPICS[worst[2]].split(',')[0]} ({worst[1]} {_ord(worst[2])} from Moon).")
        tone = "favourable" if score >= 1 else "demanding" if score <= -1 else "mixed"
        area_out = {}
        for a, (title, _h, _k) in AREAS.items():
            fs = areas[a]
            net = sum(f["value"] for f in fs)
            area_out[a] = {"title": title,
                           "outlook": "supportive" if net >= 0.5 else "challenging" if net <= -0.5 else "mixed",
                           "factors": fs}
        out.append({
            "month": mo["month"],
            "label": f"{MONTHS[m - 1]} {y}",
            "tone": tone,
            "score": round(score, 2),
            "summary": summary,
            "dasha": per,
            "highlights": highlights,
            "areas": area_out,
        })
    return {
        "method": ("Running Vimshottari periods plus Gochar from the natal Moon using the classical "
                   "favourable houses; sampled on the 15th at local noon, with sign changes timed to the minute. "
                   "Vedha (obstruction) is not applied."),
        "months": out,
    }
