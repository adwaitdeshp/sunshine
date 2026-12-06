"""Month-by-month predictions, read the way a Parashari astrologer times events.

For every month and life area:
1. Dasha-bhukti: is the Mahadasha / Antardasha / Pratyantardasha lord tied to
   the area (rules, occupies or aspects its houses, or is its karaka)? Its
   natal strength and placement decide whether the period helps or strains.
2. Gochar of the slow grahas (Jupiter, Saturn, Rahu, Ketu) on the area's
   houses counted from Lagna, by occupation or aspect, graded by:
   - favourable house from the natal Moon, with Vedha (obstruction) applied,
   - the graha's own Bhinnashtakavarga bindus in the transit sign,
   - the Sarvashtakavarga points of that sign.
3. Jupiter-Saturn double transit on the area's main house (event trigger).
4. Slow grahas passing over the natal lord of the area's main house.
5. Fast grahas (Sun, Mars, Venus, Mercury) entering or occupying the main
   house, with dates, for timing within the month.
6. The natal promise of the area (see areas.py) shades every month: transits
   cannot give what the birth chart does not promise.
The month's overall rating is built from the same area scores, so the two
always agree. Everything is read from engine output; nothing is guessed.
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from ..engine.constants import RASHI_LORDS
from ..i18n import T, get_lang, join_and, month_name, month_short, term
from .areas import AREAS, ASPECTS, TRANSIT_BAD, TRANSIT_BAD_ING, TRANSIT_GOOD, TRANSIT_GOOD_ING, UPAYA, natal_area, rate, rating_outlook
from .rules import Chart, _ord, _short, find_yogas, strength
from .tables import DEBILITATION, DUSTHANAS, EXALTATION, KENDRAS, OWN_SIGNS, TRIKONAS

GOOD_FROM_MOON = {
    "Sun": {3, 6, 10, 11}, "Moon": {1, 3, 6, 7, 10, 11}, "Mars": {3, 6, 11},
    "Mercury": {2, 4, 6, 8, 10, 11}, "Jupiter": {2, 5, 7, 9, 11},
    "Venus": {1, 2, 3, 4, 5, 8, 9, 11, 12}, "Saturn": {3, 6, 11}, "Rahu": {3, 6, 11}, "Ketu": {3, 6, 11},
}
# Vedha: favourable house -> obstructing house (from the Moon). Phaladeepika ch. 26.
VEDHA = {
    "Sun": {3: 9, 6: 12, 10: 4, 11: 5},
    "Moon": {1: 5, 3: 9, 6: 12, 7: 2, 10: 4, 11: 8},
    "Mars": {3: 12, 6: 9, 11: 5},
    "Mercury": {2: 5, 4: 3, 6: 9, 8: 1, 10: 8, 11: 12},
    "Jupiter": {2: 12, 5: 4, 7: 3, 9: 10, 11: 8},
    "Venus": {1: 8, 2: 7, 3: 1, 4: 10, 5: 9, 8: 5, 9: 11, 11: 3, 12: 6},
    "Saturn": {3: 12, 6: 9, 11: 5}, "Rahu": {3: 12, 6: 9, 11: 5}, "Ketu": {3: 12, 6: 9, 11: 5},
}
NO_VEDHA_PAIRS = {frozenset(("Sun", "Saturn")), frozenset(("Moon", "Mercury"))}
SLOW = ("Jupiter", "Saturn", "Rahu", "Ketu")
FAST = ("Sun", "Mars", "Venus", "Mercury")
SLOW_WEIGHT = {"Jupiter": 1.2, "Saturn": 1.2, "Rahu": 0.8, "Ketu": 0.6}
LEVEL_WEIGHT = {"Mahadasha": 0.8, "Antardasha": 1.2, "Pratyantardasha": 0.5}
NATAL_ASPECTS = {"Mars": (4, 8), "Jupiter": (5, 9), "Saturn": (3, 10)}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]

DASHA_VERDICT = {
    "career": ("work moves forward: responsibilities, visibility and recognition grow",
               "work is active but strained: expect pressure, changes or extra effort for results"),
    "finance": ("income and savings are in focus and supported",
                "money matters are active but need caution: expenses or delays are likely"),
    "relationships": ("relationship and partnership matters come forward with support",
                      "relationship issues surface: patience and clear communication are needed"),
    "health": ("vitality is supported; a good time to build healthy routines",
               "health needs attention: rest, routine and preventive check-ups matter"),
}
MONTH_LEAD = {
    "career": {"Excellent": "A standout month for work", "Good": "Steady progress at work",
               "Mixed": "Work moves in fits and starts", "Testing": "Work demands patience",
               "Difficult": "A pressured month at work"},
    "finance": {"Excellent": "Strong month for money", "Good": "Finances are supported",
                "Mixed": "Money is mixed: earn steadily, spend carefully", "Testing": "Tight month for money",
                "Difficult": "Guard your finances closely"},
    "relationships": {"Excellent": "Warm, supportive month for relationships", "Good": "Relationships are harmonious",
                      "Mixed": "Relationships need balance", "Testing": "Relationships need patience",
                      "Difficult": "Sensitive month for relationships"},
    "health": {"Excellent": "Vitality is high", "Good": "Health is supported", "Mixed": "Average energy; keep routines",
               "Testing": "Health needs care", "Difficult": "Prioritise rest and check-ups"},
}
MONTH_ADVICE = {
    "Excellent": "Act on important plans; the timing is with you.",
    "Good": "A good month to move plans forward steadily.",
    "Mixed": "Prioritise and pace yourself; results come where effort is focused.",
    "Testing": "Consolidate rather than expand; avoid major new commitments if they can wait.",
    "Difficult": "Keep a low profile, avoid big risks and lean on routine and remedies.",
}

TRANSIT_OVER = {"Jupiter": "blessing and expanding", "Saturn": "testing and restructuring",
                "Rahu": "unsettling but energising"}


def _eng(sign: str) -> str:
    """Sign name for text in the active language."""
    return term(sign.split("(")[-1].rstrip(")"))


def _dt(iso: str) -> datetime:
    return datetime.fromisoformat(iso)


def _clip(v, lo, hi):
    return max(lo, min(hi, v))


def _fmt_day(iso: str) -> str:
    d = _dt(iso)
    return f"{d.day} {month_short(d.month)}"


def _periods(dasha: dict, m_start: datetime, m_end: datetime) -> dict:
    mid = m_start + (m_end - m_start) / 2
    md_mid = ad_mid = pd_mid = None
    pds = []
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
                    if _dt(pd["start"]) <= mid < _dt(pd["end"]):
                        pd_mid = pd["lord"]
    return {"mahadasha": md_mid, "antardasha": ad_mid, "pratyantardasha": pd_mid, "pratyantardashas": pds}


class Month:
    """Transit view of one month against the natal chart."""

    def __init__(self, c: Chart, snap: dict):
        self.c = c
        self.g = {x["graha"]: x for x in snap["grahas"]}
        av = c.k["ashtakavarga"]
        self.bav, self.sav = av["bav"], av["sav"]

    def h_lagna(self, p): return self.g[p]["house_from_lagna_mid"]
    def h_moon(self, p): return self.g[p]["house_from_moon"]["mid"]
    def sign0(self, p): return self.g[p]["sign_index_mid"] - 1

    def vedha_by(self, p: str) -> str | None:
        vh = VEDHA[p].get(self.h_moon(p))
        if vh is None:
            return None
        for q in self.g:
            if q != p and frozenset((p, q)) not in NO_VEDHA_PAIRS and self.h_moon(q) == vh:
                return q
        return None

    def quality(self, p: str) -> tuple[float, str]:
        """Graded transit strength in -1.5..1.5, with the reasons."""
        h = self.h_moon(p)
        good = h in GOOD_FROM_MOON[p]
        ved = self.vedha_by(p) if good else None
        s = self.sign0(p)
        sav = self.sav[s]
        if ved:
            notes = [T("{n} from Moon (favourable, obstructed by {by} through Vedha)", n=_ord(h), by=term(ved))]
        else:
            notes = [T("{n} from Moon (favourable)" if good else "{n} from Moon (unfavourable)", n=_ord(h))]
        moon_term = (0.1 if ved else 0.6) if good else -0.4
        if p in self.bav:
            b = self.bav[p][s]
            bav_term = (b - 4) * 0.25
            notes.append(T("{b}/8 own bindus", b=b))
        else:
            bav_term = _clip((sav - 28) / 8, -0.5, 0.5)
        sav_term = _clip((sav - 28) / 10, -0.5, 0.5)
        notes.append(T("{sav} SAV in {sign}", sav=sav, sign=_eng(self.g[p]["sign_mid"])))
        dig = 0.0
        if EXALTATION.get(p) == s:
            dig = 0.35; notes.append(term("exalted"))
        elif s in OWN_SIGNS.get(p, ()):
            dig = 0.25; notes.append(term("own sign"))
        elif DEBILITATION.get(p) == s:
            dig = -0.35; notes.append(term("debilitated"))
        return _clip(moon_term + bav_term + sav_term + dig, -1.5, 1.5), "; ".join(notes)

    def influence(self, p: str, house: int) -> str | None:
        h = self.h_lagna(p)
        if h == house:
            return "transits"
        if p in ("Jupiter", "Saturn") and (house - h) % 12 + 1 in ASPECTS[p]:
            return "aspects"
        return None

    def lagna_house_of_ingress(self, ing: dict) -> int:
        return (ing["house_from_moon"] - 1 + self.c.moon_sign - self.c.lagna) % 12 + 1


VIPARITA_MARK = "\u2063"  # invisible marker so the caller can recognise the Viparita case in any language


def _functional(c: Chart, lord: str) -> tuple[float, str]:
    """Functional nature of a dasha lord for this Lagna (Laghu Parashari)."""
    if lord in ("Rahu", "Ketu"):
        return 0.0, ""
    owned = set(c.houses_owned(lord))
    lh = c.house[lord]
    if owned & {4, 7, 10} and owned & {5, 9}:
        return 0.6, T("yogakaraka for this Lagna")
    if 1 in owned:
        return 0.3, T("Lagna lord")
    if owned & {5, 9}:
        return 0.4, T("trikona lord, a functional benefic")
    if owned & DUSTHANAS and lh in DUSTHANAS:
        return 0.5, VIPARITA_MARK + T("Viparita: lord of the {n} placed in the {ln}, gains come out of adversity",
                                      n=_ord(min(owned & DUSTHANAS)), ln=_ord(lh))
    if owned <= {3, 6, 8, 11, 12}:
        return -0.3, T("functional malefic for this Lagna")
    return 0.0, ""


def _links(c: Chart, area: str, lord: str) -> list[str]:
    """How a dasha lord is tied to an area, in words."""
    A = AREAS[area]
    houses = [A["primary"], *A["support"]]
    out = []
    owned = [h for h in c.houses_owned(lord) if h in houses]
    if owned:
        out.append(T("rules your {list}", list=join_and(T("{n} ({topic})", n=_ord(h), topic=T(A["houses"][h])) for h in owned)))
    if c.house[lord] in houses:
        out.append(T("sits in your {n}", n=_ord(c.house[lord])))
    if lord in A["karakas"]:
        out.append(T("signifies {role}", role=T(A["karakas"][lord])))
    if lord not in ("Rahu", "Ketu") and c.house[lord] != A["primary"]:
        dist = (A["primary"] - c.house[lord]) % 12 + 1
        if dist == 7 or dist in NATAL_ASPECTS.get(lord, ()):
            out.append(T("aspects your {n}", n=_ord(A["primary"])))
    if lord in ("Rahu", "Ketu") and not out:
        disp = RASHI_LORDS[c.sign[lord]]
        dh = [h for h in c.houses_owned(disp) if h in houses]
        if dh:
            out.append(T("acts for its dispositor {disp}, lord of your {list}", disp=term(disp), list=join_and(_ord(h) for h in dh)))
    return out


def _area_month(c: Chart, M: Month, area: str, per: dict, natal_score: float) -> dict:
    A = AREAS[area]
    ph = A["primary"]
    houses = [ph, *A["support"]]
    factors, contrib = [], {}

    def add(text, val, basis, short, planet=None):
        factors.append({"text": text, "tone": "positive" if val > 0.25 else "challenging" if val < -0.25 else "neutral",
                        "basis": basis, "short": short, "value": round(val, 2)})
        if planet:
            contrib[planet] = contrib.get(planet, 0) + val

    # 1. Dasha-bhukti relevance (levels run by the same lord are read together)
    any_link = False
    groups: dict[str, list[str]] = {}
    for level in ("Mahadasha", "Antardasha", "Pratyantardasha"):
        lord = per[level.lower()]
        if lord:
            groups.setdefault(lord, []).append(level)
    for lord, levels in groups.items():
        links = _links(c, area, lord)
        if not links:
            continue
        any_link = True
        st = strength(c, lord)
        lh = c.house[lord]
        func, func_note = _functional(c, lord)
        viparita = func_note.startswith(VIPARITA_MARK)
        func_note = func_note.lstrip(VIPARITA_MARK)
        place = 0.5 if lh in KENDRAS | TRIKONAS | {11} else 0 if viparita else -0.5 if lh in DUSTHANAS else 0
        if (lh - ph) % 12 + 1 in (6, 8, 12) and not viparita:
            place -= 0.3
        # A lord that rules or occupies the area's main house speaks for it fully; karaka/aspect links less so.
        direct = ph in c.houses_owned(lord) or lh == ph
        rel = 1.0 if direct else 0.6
        val = sum(LEVEL_WEIGHT[l] for l in levels) * rel * _clip(st["score"] / 4 + place + func, -1.2, 1.2)
        verdict = DASHA_VERDICT[area][0 if val >= 0 else 1]
        names = join_and(term(x) for x in levels)
        fn = f"; {func_note}" if func_note else ""
        add(T("{levels} lord {lord} {links}, and is {label} in the birth chart (in your {n}{fn}). So {verdict}.",
              levels=names, lord=term(lord), links=", ".join(links), label=term(st["label"]), n=_ord(lh), fn=fn,
              verdict=T(verdict)),
            val, c.place(lord), T("the {lord} {levels}", lord=term(lord), levels=names if get_lang() != "en" else names.lower()), lord)
    if not any_link:
        add(T("None of the running period lords ({md}/{ad}/{pd}) is tied to your {n} house, so {area} moves mainly "
              "with transits this month.", md=term(per["mahadasha"] or "?"), ad=term(per["antardasha"] or "?"),
              pd=term(per["pratyantardasha"] or "?"), n=_ord(ph), area=T(A["title"]).lower()),
            0, T("dasha lords vs. area houses"), T("no direct dasha link"))

    # 2. Slow-graha gochar on the area's houses (from Lagna), graded
    for p in SLOW:
        hit = next(((h, M.influence(p, h)) for h in houses if M.influence(p, h)), None)
        if not hit:
            continue
        h, kind = hit
        q, why = M.quality(p)
        val = q * SLOW_WEIGHT[p] * (1 if h == ph else 0.55) * (1 if kind == "transits" else 0.7)
        mean = T(A["houses"][h])
        retro = (T(" Being retrograde, it brings back unfinished matters and moves slowly.")
                 if M.g[p]["retrograde_mid"] and p in ("Jupiter", "Saturn") else "")
        verb_ing = TRANSIT_GOOD_ING[p] if q >= 0 else TRANSIT_BAD_ING[p]
        msg = ("{p} transits your {n} house from {sign}, {verb} {topic}." if kind == "transits" else
               "{p} aspects your {n} house from {sign}, {verb} {topic}.")
        add(T(msg, p=term(p), n=_ord(h), sign=_eng(M.g[p]["sign_mid"]), verb=T(verb_ing), topic=mean) + retro,
            val, f"{term(p)}: {why}",
            T("{p} in your {n}" if kind == "transits" else "{p}'s aspect on your {n}", p=term(p), n=_ord(h)), p)

    # 3. Double transit on the main house
    ji, si = M.influence("Jupiter", ph), M.influence("Saturn", ph)
    if ji and si:
        val = 0.8 if any_link else 0.4
        add(T("Double transit: Jupiter and Saturn both influence your {n} house. Classically this is when matters of "
              "{topic} materialise, and the running dasha supports it." if any_link else
              "Double transit: Jupiter and Saturn both influence your {n} house. Classically this is when matters of "
              "{topic} materialise, though without dasha support the effect is milder.",
              n=_ord(ph), topic=T(A["houses"][ph])),
            val, T("Jupiter {ji}, Saturn {si} H{h}", ji=term(ji), si=term(si), h=ph),
            T("the Jupiter-Saturn double transit on your {n}", n=_ord(ph)))

    # 4. Slow grahas over the natal main-house lord
    lord = c.lord_of(ph)
    for p in ("Jupiter", "Saturn", "Rahu"):
        if M.sign0(p) == c.sign[lord]:
            q, why = M.quality(p)
            val = (0.6 if p == "Jupiter" else -0.5 if p == "Saturn" else -0.4) + q * 0.3
            what = TRANSIT_OVER[p]
            add(T("Transit {p} passes over your natal {n} lord {lord}, {what} matters of {topic}.",
                  p=term(p), n=_ord(ph), lord=term(lord), what=T(what), topic=T(A["houses"][ph])),
                val, T("transit {p} in {sign}, natal {lord}'s sign; {why}", p=term(p), sign=_eng(M.g[p]["sign_mid"]),
                       lord=term(lord), why=why),
                T("{p} over your {n} lord", p=term(p), n=_ord(ph)), p)

    # 5. Fast grahas in or entering the main house (timing within the month)
    for p in FAST:
        dated = [_fmt_day(i["at"]) for i in M.g[p]["ingresses"] if M.lagna_house_of_ingress(i) == ph]
        if M.h_lagna(p) == ph or dated:
            q, why = M.quality(p)
            verb = TRANSIT_GOOD[p] if q >= 0 else TRANSIT_BAD[p]
            when = T(" from {date}", date=dated[0]) if dated else T(" this month")
            add(T("{p} is in your {n} house{when}: it {verb} {topic}.", p=term(p), n=_ord(ph), when=when,
                  verb=T(verb), topic=T(A["houses"][ph])),
                q * 0.35, f"{term(p)}: {why}", T("{p} in your {n}{when}", p=term(p), n=_ord(ph), when=when), p)

    # 6. Health: Saturn from the Moon
    if area == "health":
        sh = M.h_moon("Saturn")
        if sh in (12, 1, 2):
            phase = {12: "rising", 1: "peak", 2: "setting"}[sh]
            add(T("Sade Sati ({phase} phase): Saturn around the natal Moon drains energy and sleep; keep a disciplined routine.",
                  phase=term(phase)),
                -0.6 if sh == 1 else -0.4, T("transit Saturn {n} from Moon", n=_ord(sh)), term("Sade Sati"), "Saturn")
        elif sh == 8:
            add(T("Ashtama Shani (Saturn 8th from the Moon), the most health-sensitive Saturn transit: avoid overexertion "
                  "and get check-ups."), -0.7, T("transit Saturn {n} from Moon", n=_ord(8)), term("Ashtama Shani"), "Saturn")
        elif sh == 4:
            add(T("Kantaka Shani (Saturn 4th from the Moon): stress on peace of mind and the chest; rest matters."),
                -0.4, T("transit Saturn {n} from Moon", n=_ord(4)), term("Kantaka Shani"), "Saturn")

    promise = _clip(natal_score / 4, -0.6, 0.6)
    total = sum(f["value"] for f in factors) + promise
    rating = rate(total / 1.2)
    ranked = sorted((f for f in factors if f["value"]), key=lambda f: -abs(f["value"]))
    pos = [f["short"] for f in ranked if f["value"] > 0.15][:2]
    neg = [f["short"] for f in ranked if f["value"] < -0.15][:2]
    reason = ""
    if pos:
        reason += T(" Helped by {list}.", list=join_and(pos))
    if neg:
        reason += T(" Held back by {list}.", list=join_and(neg))
    reason += (T(" The birth chart strongly supports this area.") if promise >= 0.4 else
               T(" The birth chart makes this area work harder for results.") if promise <= -0.4 else "")
    for f in factors:
        f.pop("short")
    return {"title": T(A["title"]), "rating": rating, "outlook": rating_outlook(rating), "score": round(total, 2),
            "summary": T(MONTH_LEAD[area][rating]) + T(".") + reason, "factors": factors, "_contrib": contrib}


def monthly_predictions(k: dict, months: list[dict]) -> dict:
    c = Chart(k)
    tz = ZoneInfo(k["birth"]["place"]["timezone"])
    yogas = find_yogas(c)
    natal = {a: natal_area(c, a, strength, yogas, _ord, _short)["score"] for a in AREAS}
    out = []
    for snap in months:
        y, m = map(int, snap["month"].split("-"))
        ny, nm = (y + (m == 12), m % 12 + 1)
        m_start, m_end = datetime(y, m, 1, tzinfo=tz), datetime(ny, nm, 1, tzinfo=tz)
        per = _periods(k["dasha"], m_start, m_end)
        M = Month(c, snap)
        areas = {a: _area_month(c, M, a, per, natal[a]) for a in AREAS}

        contrib: dict[str, float] = {}
        for a in areas.values():
            for p, v in a.pop("_contrib").items():
                contrib[p] = contrib.get(p, 0) + v
        mean = sum(a["score"] for a in areas.values()) / len(areas)
        rating = rate(mean / 1.2)
        best = max(areas.values(), key=lambda a: a["score"])
        worst = min(areas.values(), key=lambda a: a["score"])

        dates = []
        for p, t in M.g.items():
            for i in t["ingresses"]:
                dates.append({"at": i["at"], "text": T("{p} enters {sign}: your {l} house from Lagna, {m} from the Moon",
                                                       p=term(p), sign=_eng(i["sign"]), l=_ord(M.lagna_house_of_ingress(i)),
                                                       m=_ord(i["house_from_moon"]))})
            for s_ in t.get("stations", []):
                dates.append({"at": s_["at"], "text": T("{p} turns retrograde in {sign}" if s_["turns"] == "retrograde"
                                                        else "{p} turns direct in {sign}", p=term(p), sign=_eng(t["sign_mid"]))})
        for pd in per["pratyantardashas"]:
            if m_start <= _dt(pd["start"]) < m_end:
                dates.append({"at": pd["start"], "text": T("{lord} pratyantardasha begins ({md}/{ad}/{lord})",
                                                           lord=term(pd["lord"]), md=term(pd["md"]), ad=term(pd["ad"]))})
        dates.sort(key=lambda d: d["at"])

        remedies = []
        harm = min(contrib.items(), key=lambda kv: kv[1]) if contrib else (None, 0)
        if harm[0] and harm[1] < -0.3:
            remedies.append({"graha": harm[0], "text": T(UPAYA[harm[0]]),
                             "why": T("{g} is the main source of pressure this month", g=term(harm[0]))})
        ad = per["antardasha"]
        if ad and strength(c, ad)["score"] <= -1 and ad != harm[0]:
            remedies.append({"graha": ad, "text": T(UPAYA[ad]),
                             "why": T("strengthens the running bhukti lord {g}, which is weak in the birth chart", g=term(ad))})

        period = "–".join(term(x) for x in filter(None, [per["mahadasha"], per["antardasha"], per["pratyantardasha"]]))
        summary = T("{month} runs under the {period} periods. Strongest area: {best} ({brating}); needs most care: "
                    "{worst} ({wrating}). ", month=month_name(m), period=period, best=best["title"].lower(),
                    brating=term(best["rating"]).lower(), worst=worst["title"].lower(),
                    wrating=term(worst["rating"]).lower()) + T(MONTH_ADVICE[rating])
        out.append({
            "month": snap["month"], "label": f"{month_name(m)} {y}", "rating": rating,
            "tone": {"Excellent": "favourable", "Good": "favourable", "Mixed": "mixed"}.get(rating, "demanding"),
            "score": round(mean, 2), "summary": summary, "dasha": per,
            "areas": areas, "key_dates": dates, "remedies": remedies,
        })
    return {
        "method": T("Each area combines: the dasha-bhukti lords' links to its houses and karakas; Jupiter, Saturn, Rahu and "
                   "Ketu transiting or aspecting those houses from Lagna, graded by favourable houses from the Moon with "
                   "Vedha, the graha's own Ashtakavarga bindus and the sign's Sarvashtakavarga; Jupiter-Saturn double "
                   "transit; transits over the area's lord; fast grahas for timing; and the birth chart's promise. "
                   "The month's rating is the average of the four areas."),
        "months": out,
    }
