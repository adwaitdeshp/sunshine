"""Offline Parashari rule engine.

Reads the exact engine JSON (compute_kundli output) and never re-derives or
guesses a placement. Every factor carries a `basis` string naming the
placements it was read from, so the UI can show why a statement was made.
"""
from __future__ import annotations

from ..engine.constants import RASHI_LORDS, RASHIS
from ..i18n import T, join_and, ordinal, term
from .tables import (DEBILITATION, DUSTHANAS, EXALTATION, HOUSE_TOPICS, KARAKAS, KENDRAS,
                     LAGNA_TRAITS, MOOLATRIKONA, MOON_TRAITS, NAKSHATRA_TRAITS, NATURAL_BENEFICS,
                     NATURAL_RELATIONS, OWN_SIGNS, SPECIAL_ASPECTS, TRIKONAS, UPACHAYAS)

RULES_VERSION = "0.1.0"
SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
POSITIVE, NEUTRAL, CHALLENGING = "positive", "neutral", "challenging"


def _short(sign_idx0: int) -> str:
    """Sign name for text, in the active language ("Taurus" / "वृषभ")."""
    return term(RASHIS[sign_idx0].split("(")[-1].rstrip(")"))


def _ord(n: int) -> str:
    return ordinal(n)


def _hs(houses) -> str:
    """House list for text: "H2, H7"."""
    return ", ".join(f"H{h}" for h in houses)


class Chart:
    """Thin read-only view over the engine JSON."""

    def __init__(self, k: dict):
        self.k = k
        self.lagna = k["lagna"]["sign_index"] - 1
        self.g = {p["graha"]: p for p in k["grahas"]}
        self.sign = {n: p["sign_index"] - 1 for n, p in self.g.items()}
        self.house = {n: p["house"] for n, p in self.g.items()}
        self.d9_sign = {n: p["navamsa"]["sign_index"] - 1 for n, p in self.g.items()}
        self.d9_lagna = k["charts"]["D9"]["lagna_sign_index"] - 1
        self.moon_sign = self.sign["Moon"]

    def lord_of(self, house: int) -> str:
        return RASHI_LORDS[(self.lagna + house - 1) % 12]

    def sign_of_house(self, house: int) -> int:
        return (self.lagna + house - 1) % 12

    def houses_owned(self, graha: str) -> list[int]:
        return [h for h in range(1, 13) if self.lord_of(h) == graha]

    def occupants(self, house: int) -> list[str]:
        return [n for n, h in self.house.items() if h == house]

    def house_from_moon(self, graha: str) -> int:
        return (self.sign[graha] - self.moon_sign) % 12 + 1

    def place(self, graha: str) -> str:
        p = self.g[graha]
        extra = []
        if p["retrograde"] and graha not in ("Rahu", "Ketu"):
            extra.append(term("retrograde"))
        if p.get("combustion") and p["combustion"]["is_combust"]:
            extra.append(term("combust"))
        d = dignity(graha, self.sign[graha])
        if d not in ("neutral sign",):
            extra.insert(0, term(d))
        tail = f" ({', '.join(extra)})" if extra else ""
        return T("{graha} in H{house} {sign} {deg}", graha=term(graha), house=self.house[graha],
                 sign=_short(self.sign[graha]), deg=p["degree_dms"]) + tail

    def aspects_on(self, house: int) -> list[str]:
        out = []
        for n, h in self.house.items():
            dist = (house - h) % 12 + 1
            if dist == 7 or dist in SPECIAL_ASPECTS.get(n, ()):
                out.append(n)
        return out


def dignity(graha: str, sign0: int) -> str:
    if EXALTATION.get(graha) == sign0:
        return "exalted"
    if DEBILITATION.get(graha) == sign0:
        return "debilitated"
    if MOOLATRIKONA.get(graha) == sign0:
        return "moolatrikona"
    if sign0 in OWN_SIGNS.get(graha, []):
        return "own sign"
    if graha in NATURAL_RELATIONS:
        lord = RASHI_LORDS[sign0]
        friends, _neutral, enemies = NATURAL_RELATIONS[graha]
        if lord in friends:
            return "friend's sign"
        if lord in enemies:
            return "enemy's sign"
    return "neutral sign"


DIGNITY_SCORE = {"exalted": 3, "moolatrikona": 2.5, "own sign": 2, "friend's sign": 1,
                 "neutral sign": 0, "enemy's sign": -1, "debilitated": -3}


def strength(c: Chart, graha: str) -> dict:
    """Heuristic, transparent strength score (not Shadbala)."""
    d = dignity(graha, c.sign[graha])
    score = DIGNITY_SCORE[d]
    notes = [d]
    h = c.house[graha]
    if h in KENDRAS or h in TRIKONAS:
        score += 1
        notes.append("kendra/trikona placement")
    if h in DUSTHANAS:
        score -= 1
        notes.append("dusthana placement")
    comb = c.g[graha].get("combustion")
    if comb and comb["is_combust"]:
        score -= 1.5
        notes.append("combust")
    if c.g[graha]["retrograde"] and graha not in ("Rahu", "Ketu", "Sun", "Moon"):
        score += 0.5  # chesta bala: retrograde grahas are considered strong
        notes.append("retrograde (cheshta strength)")
    d9 = dignity(graha, c.d9_sign[graha])
    if d9 in ("exalted", "own sign", "moolatrikona"):
        score += 1
        notes.append(f"{d9} in D9")
    elif d9 == "debilitated":
        score -= 1
        notes.append("debilitated in D9")
    if c.sign[graha] == c.d9_sign[graha]:
        score += 0.5
        notes.append("vargottama")
    label = "strong" if score >= 2.5 else "good" if score >= 1 else "weak" if score <= -1.5 else "moderate"
    return {"graha": graha, "dignity": d, "d9_dignity": d9, "score": round(score, 1),
            "label": label, "notes": notes, "house": h, "houses_owned": c.houses_owned(graha)}


def _tone(score: float) -> str:
    return POSITIVE if score >= 1 else CHALLENGING if score <= -1 else NEUTRAL


def _f(text: str, tone: str, basis: str) -> dict:
    return {"text": text, "tone": tone, "basis": basis}


# --------------------------------------------------------------------------- yogas

def _pairs_txt(pairs) -> str:
    return "; ".join(T("{a} + {b} by {rel}", a=term(a), b=term(b), rel=term(r)) for a, b, r in pairs)


def find_yogas(c: Chart) -> list[dict]:
    """Yoga names stay canonical English (other modules match on them); the
    `text` and `basis` are in the active language. interpret() localises names."""
    y = []
    # Gajakesari: Jupiter in a kendra from the Moon
    hm = c.house_from_moon("Jupiter")
    if hm in KENDRAS:
        y.append({"name": "Gajakesari Yoga", "tone": POSITIVE,
                  "text": T("Jupiter in a kendra from the Moon: respect, sound judgement and protection."),
                  "basis": T("Jupiter is {n} from the Moon", n=_ord(hm))})
    # Budhaditya
    if c.sign["Sun"] == c.sign["Mercury"]:
        comb = c.g["Mercury"]["combustion"]["is_combust"]
        y.append({"name": "Budhaditya Yoga", "tone": NEUTRAL if comb else POSITIVE,
                  "text": T("Sun and Mercury together: intelligence and communication skill (Mercury is combust, so the result is muted).")
                  if comb else T("Sun and Mercury together: intelligence and communication skill."),
                  "basis": T("Sun and Mercury in {sign}", sign=_short(c.sign["Sun"]))})
    # Pancha Mahapurusha
    mp = {"Mars": "Ruchaka", "Mercury": "Bhadra", "Jupiter": "Hamsa", "Venus": "Malavya", "Saturn": "Shasha"}
    for g, name in mp.items():
        d = dignity(g, c.sign[g])
        if c.house[g] in KENDRAS and d in ("exalted", "own sign", "moolatrikona"):
            y.append({"name": f"{name} Yoga (Pancha Mahapurusha)", "tone": POSITIVE,
                      "text": T("{g} {d} in a kendra amplifies {karaka}.", g=term(g), d=term(d), karaka=T(KARAKAS[g])),
                      "basis": c.place(g)})
    # Chandra-Mangala
    if c.sign["Moon"] == c.sign["Mars"]:
        y.append({"name": "Chandra-Mangala Yoga", "tone": POSITIVE,
                  "text": T("Moon with Mars: drive to earn and enterprising instincts."),
                  "basis": T("Moon and Mars in {sign}", sign=_short(c.sign["Moon"]))})
    # Raja yoga: kendra lord with trikona lord (conjunction, exchange or mutual aspect)
    kendra_lords = {c.lord_of(h) for h in (1, 4, 7, 10)}
    trikona_lords = {c.lord_of(h) for h in (1, 5, 9)}
    for g in SEVEN:
        owned = set(c.houses_owned(g))
        if owned & {4, 7, 10} and owned & {5, 9}:
            y.append({"name": "Yogakaraka", "tone": POSITIVE,
                      "text": T("{g} rules both a kendra and a trikona for this Lagna and is the chart's yogakaraka.", g=term(g)),
                      "basis": T("{g} rules {houses}", g=term(g), houses=_hs(sorted(owned)))})
    rj = _linked_pairs(c, kendra_lords, trikona_lords)
    if rj:
        y.append({"name": "Raja Yoga", "tone": POSITIVE,
                  "text": T("Kendra and trikona lords are linked ({pairs}): support for status and authority.",
                            pairs=_pairs_txt(rj)),
                  "basis": "; ".join(sorted({c.place(g) for a, b, _ in rj for g in (a, b)}))})
    # Dhana yoga: lords of 2/11 with lords of 5/9
    dh = _linked_pairs(c, {c.lord_of(2), c.lord_of(11)}, {c.lord_of(5), c.lord_of(9)})
    if dh:
        y.append({"name": "Dhana Yoga", "tone": POSITIVE,
                  "text": T("Wealth lords (2nd/11th) are linked with fortune lords (5th/9th) ({pairs}): capacity to accumulate.",
                            pairs=_pairs_txt(dh)),
                  "basis": "; ".join(sorted({c.place(g) for a, b, _ in dh for g in (a, b)}))})
    # Viparita Raja yoga
    for h, name in ((6, "Harsha"), (8, "Sarala"), (12, "Vimala")):
        lord = c.lord_of(h)
        if c.house[lord] in DUSTHANAS:
            y.append({"name": f"{name} Yoga (Viparita Raja)", "tone": POSITIVE,
                      "text": T("Lord of the {n} in a dusthana: success that comes out of adversity.", n=_ord(h)),
                      "basis": c.place(lord)})
    # Parivartana (sign exchange)
    for i, a in enumerate(SEVEN):
        for b in SEVEN[i + 1:]:
            if c.sign[a] in OWN_SIGNS[b] and c.sign[b] in OWN_SIGNS[a]:
                y.append({"name": "Parivartana Yoga", "tone": NEUTRAL,
                          "text": T("{a} and {b} exchange signs, binding the houses they rule (H{ha} and H{hb}).",
                                    a=term(a), b=term(b), ha=c.house[a], hb=c.house[b]),
                          "basis": f"{c.place(a)}; {c.place(b)}"})
    # Neecha Bhanga
    for g in SEVEN:
        if dignity(g, c.sign[g]) == "debilitated":
            disp = RASHI_LORDS[c.sign[g]]
            ex_lord = RASHI_LORDS[EXALTATION[g]]
            cancel = [x for x in {disp, ex_lord}
                      if c.house[x] in KENDRAS or c.house_from_moon(x) in KENDRAS]
            if cancel:
                y.append({"name": "Neecha Bhanga Raja Yoga", "tone": POSITIVE,
                          "text": T("{g}'s debilitation is cancelled by {by} in a kendra: early struggle that turns into strength.",
                                    g=term(g), by=join_and(term(x) for x in sorted(cancel))),
                          "basis": c.place(g)})
    # Kemadruma
    others = [g for g in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")]
    adj = [g for g in others if c.house_from_moon(g) in (1, 2, 12)]
    if not adj:
        cancelled = [g for g in others if c.house[g] in KENDRAS or c.house_from_moon(g) in KENDRAS]
        y.append({"name": "Kemadruma Yoga", "tone": NEUTRAL if cancelled else CHALLENGING,
                  "text": T("No planet beside the Moon: periods of emotional isolation; cancelled by {by} in a kendra.",
                            by=join_and(term(x) for x in cancelled))
                  if cancelled else T("No planet beside the Moon: periods of emotional isolation."),
                  "basis": T("no graha (excluding Sun and nodes) in 2nd, 12th or with the Moon")})
    return y


def _linked_pairs(c: Chart, group_a: set, group_b: set) -> list[tuple[str, str, str]]:
    out, seen = [], set()
    for a in sorted(group_a):
        for b in sorted(group_b):
            key = frozenset((a, b))
            if a == b or key in seen:
                continue
            rel = _relation(c, a, b)
            if rel:
                seen.add(key)
                out.append((a, b, rel))
    return out


def _relation(c: Chart, a: str, b: str) -> str | None:
    if c.sign[a] == c.sign[b]:
        return "conjunction"
    if c.sign[a] in OWN_SIGNS.get(b, []) and c.sign[b] in OWN_SIGNS.get(a, []):
        return "sign exchange"
    if (c.sign[a] - c.sign[b]) % 12 == 6:
        return "mutual aspect"
    return None


def manglik(c: Chart) -> dict:
    hl, hm = c.house["Mars"], c.house_from_moon("Mars")
    dosha_h = {1, 2, 4, 7, 8, 12}
    from_lagna, from_moon = hl in dosha_h, hm in dosha_h
    d = dignity("Mars", c.sign["Mars"])
    mitigated = d in ("own sign", "exalted", "moolatrikona")
    return {"from_lagna": from_lagna, "from_moon": from_moon, "mitigated_by_dignity": mitigated,
            "basis": T("Mars is {l} from Lagna and {m} from the Moon", l=_ord(hl), m=_ord(hm))}


# --------------------------------------------------------------------------- sections

def _occupants(c: Chart, h: int) -> list[dict]:
    out = []
    for g in c.occupants(h):
        st = strength(c, g)
        benefic = g in NATURAL_BENEFICS
        score = st["score"] + (0.5 if benefic else -0.5 if h not in UPACHAYAS else 0.5)
        out.append(_f(T("{g} occupies the {n}, adding {karaka} to {topic} ({label}).", g=term(g), n=_ord(h),
                        karaka=T(KARAKAS[g]), topic=T(HOUSE_TOPICS[h].split(',')[0]), label=term(st["label"])),
                      _tone(score), c.place(g)))
    return out


def personality(c: Chart) -> dict:
    lagna_lord = c.lord_of(1)
    nak = c.k["panchang"]["nakshatra"]
    deity, nature, kw = NAKSHATRA_TRAITS[nak["index"] - 1]
    ll = strength(c, lagna_lord)
    factors = [
        _f(T(LAGNA_TRAITS[c.lagna]), NEUTRAL, T("Lagna {sign} {deg}", sign=_short(c.lagna), deg=c.k["lagna"]["degree_dms"])),
        _f(T("Lagna lord {lord} sits in the {n} house: life energy flows towards {topic}. It is {label}.",
             lord=term(lagna_lord), n=_ord(c.house[lagna_lord]), topic=T(HOUSE_TOPICS[c.house[lagna_lord]]),
             label=term(ll["label"])),
           _tone(ll["score"]), c.place(lagna_lord)),
        _f(T(MOON_TRAITS[c.moon_sign]), NEUTRAL, c.place("Moon")),
        _f(T("Janma nakshatra {nak} pada {pada} (deity {deity}, {nature} nature): {kw}.", nak=term(nak["name"]),
             pada=nak["pada"], deity=term(deity), nature=term(nature), kw=T(kw)),
           NEUTRAL, T("Moon in {nak} pada {pada}, ruled by {lord}", nak=term(nak["name"]), pada=nak["pada"],
                      lord=term(nak["lord"]))),
    ]
    factors += _occupants(c, 1)
    asp = [g for g in c.aspects_on(1) if c.house[g] != 1]
    if asp:
        ben = [g for g in asp if g in NATURAL_BENEFICS]
        factors.append(_f(T("Lagna is aspected by {by}.", by=join_and(term(g) for g in asp)),
                          POSITIVE if ben and len(ben) >= len(asp) / 2 else NEUTRAL,
                          T("graha drishti on H1")))
    summary = T("{lagna} Lagna with {moon} Moon in {nak}. Lagna lord {lord} is {label} in the {n}.",
                lagna=_short(c.lagna), moon=_short(c.moon_sign), nak=term(nak["name"]), lord=term(lagna_lord),
                label=term(ll["label"]), n=_ord(c.house[lagna_lord]))
    return {"id": "personality", "title": T("Personality & core nature"), "summary": summary, "factors": factors}


def _dasha_lord_reading(c: Chart, level: str, lord: str) -> dict:
    st = strength(c, lord)
    owned = c.houses_owned(lord)
    if lord in ("Rahu", "Ketu"):
        disp = RASHI_LORDS[c.sign[lord]]
        owned_txt = T("acts for its dispositor {disp} (rules {houses})", disp=term(disp),
                      houses=_hs(c.houses_owned(disp)))
    else:
        owned_txt = T("rules {houses}", houses=_hs(owned))
    good = [h for h in owned if h in KENDRAS | TRIKONAS | {11}]
    bad = [h for h in owned if h in DUSTHANAS]
    score = st["score"] + 0.5 * len(good) - 0.5 * len(bad)
    topics = "; ".join(T(HOUSE_TOPICS[h]) for h in owned) or T(KARAKAS[lord])
    text = T("{level} of {lord}: {lord} {owned} and sits in the {n}. Expect themes of {topics}, played out "
             "through {topic}. {lord} is {label} here.", level=term(level), lord=term(lord), owned=owned_txt,
             n=_ord(c.house[lord]), topics=topics, topic=T(HOUSE_TOPICS[c.house[lord]]), label=term(st["label"]))
    return _f(text, _tone(score), c.place(lord))


def current_phase(c: Chart) -> dict:
    cur = c.k["dasha"]["current"]
    factors = []
    for level, key in (("Mahadasha", "mahadasha"), ("Antardasha", "antardasha")):
        if key in cur:
            factors.append(_dasha_lord_reading(c, level, cur[key]["lord"]))
    if "mahadasha" in cur and "antardasha" in cur:
        md, ad = cur["mahadasha"]["lord"], cur["antardasha"]["lord"]
        if md != ad:
            rel = (c.house[ad] - c.house[md]) % 12 + 1
            tone = CHALLENGING if rel in (6, 8, 12) else POSITIVE if rel in (1, 4, 5, 7, 9, 10, 11) else NEUTRAL
            msg = ("{ad} is {n} from {md}: friction between the two period lords." if tone == CHALLENGING
                   else "{ad} is {n} from {md}: the two period lords cooperate." if tone == POSITIVE
                   else "{ad} is {n} from {md}: a mixed link between the period lords.")
            factors.append(_f(T(msg, ad=term(ad), md=term(md), n=_ord(rel)), tone, f"{c.place(md)}; {c.place(ad)}"))
    tr = {t["graha"]: t for t in c.k["transits"]["positions"]}
    ss = c.k["transits"]["sade_sati"]
    sh = tr["Saturn"]["house_from_moon"]
    sbasis = T("transit Saturn {n} from natal Moon", n=_ord(sh))
    if ss["active"]:
        factors.append(_f(T("Sade Sati is running ({phase}): a slow, testing period that rewards patience, structure "
                            "and humility.", phase=term(ss["phase"])), CHALLENGING, sbasis))
    elif sh in (4, 8):
        factors.append(_f(T("Saturn transits the {n} from the Moon (Kantaka Shani): pressure on home and peace of mind.", n=_ord(sh))
                          if sh == 4 else
                          T("Saturn transits the {n} from the Moon (Ashtama Shani): pressure on health and stability.", n=_ord(sh)),
                          CHALLENGING, sbasis))
    elif sh in (3, 6, 11):
        factors.append(_f(T("Saturn transits the {n} from the Moon, a favourable upachaya: steady effort pays off.",
                            n=_ord(sh)), POSITIVE, sbasis))
    else:
        factors.append(_f(T("Saturn transits the {n} from the Moon ({topic}).", n=_ord(sh), topic=T(HOUSE_TOPICS[sh])),
                          NEUTRAL, sbasis))
    jh = tr["Jupiter"]["house_from_moon"]
    jt = POSITIVE if jh in (2, 5, 7, 9, 11) else CHALLENGING if jh in (6, 8, 12) else NEUTRAL
    jmsg = ("Jupiter transits the {n} from the Moon, touching {topic}: a supportive transit." if jt == POSITIVE else
            "Jupiter transits the {n} from the Moon, touching {topic}: Jupiter's support is reduced here."
            if jt == CHALLENGING else "Jupiter transits the {n} from the Moon, touching {topic}.")
    factors.append(_f(T(jmsg, n=_ord(jh), topic=T(HOUSE_TOPICS[jh])), jt,
                      T("transit Jupiter {n} from natal Moon", n=_ord(jh))))
    rh, kh = tr["Rahu"]["house_from_moon"], tr["Ketu"]["house_from_moon"]
    rt = POSITIVE if rh in (3, 6, 11) else CHALLENGING if rh in (1, 8, 12) else NEUTRAL
    factors.append(_f(T("Rahu/Ketu transit the {r}/{k} axis from the Moon: ambition around {rt}, letting go around {kt}.",
                        r=_ord(rh), k=_ord(kh), rt=T(HOUSE_TOPICS[rh].split(',')[0]),
                        kt=T(HOUSE_TOPICS[kh].split(',')[0])), rt,
                      T("transit Rahu {r}, Ketu {k} from natal Moon", r=_ord(rh), k=_ord(kh))))
    md = cur.get("mahadasha", {}).get("lord", "?")
    ad = cur.get("antardasha", {}).get("lord", "?")
    summary = T("Running {md} Mahadasha / {ad} Antardasha, with Saturn {s} and Jupiter {j} from the Moon.",
                md=term(md), ad=term(ad), s=_ord(sh), j=_ord(jh))
    return {"id": "current_phase", "title": T("Current phase & timing"), "summary": summary, "factors": factors}


def interpret(k: dict) -> dict:
    c = Chart(k)
    yogas = find_yogas(c)
    mg = manglik(c)
    from .areas import natal_area
    sections = [personality(c), current_phase(c)] + [
        natal_area(c, a, strength, yogas, _ord, _short)
        for a in ("career", "finance", "relationships", "health")
    ]
    return {
        "engine": "parashari-rules",
        "version": RULES_VERSION,
        "strengths": [strength(c, g) for g in SEVEN + ["Rahu", "Ketu"]],
        "yogas": [{**y, "key": y["name"], "name": term(y["name"])} for y in yogas],
        "manglik": mg,
        "sections": sections,
        "disclaimer": T("Rule-based Parashari reading generated from the calculated chart. "
                        "It is indicative, not deterministic, and does not replace a full consultation. "
                        "Sunshine Kundli, created by Adwait Deshpande."),
    }
