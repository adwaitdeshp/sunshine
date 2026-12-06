"""Offline Parashari rule engine.

Reads the exact engine JSON (compute_kundli output) and never re-derives or
guesses a placement. Every factor carries a `basis` string naming the
placements it was read from, so the UI can show why a statement was made.
"""
from __future__ import annotations

from ..engine.constants import NAKSHATRAS, RASHI_LORDS, RASHIS
from .tables import (DEBILITATION, DUSTHANAS, EXALTATION, HOUSE_TOPICS, KARAKAS, KENDRAS,
                     LAGNA_TRAITS, MOOLATRIKONA, MOON_TRAITS, NAKSHATRA_TRAITS, NATURAL_BENEFICS,
                     NATURAL_RELATIONS, OWN_SIGNS, SPECIAL_ASPECTS, TRIKONAS, UPACHAYAS)

RULES_VERSION = "0.1.0"
SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
POSITIVE, NEUTRAL, CHALLENGING = "positive", "neutral", "challenging"


def _short(sign_idx0: int) -> str:
    return RASHIS[sign_idx0].split("(")[-1].rstrip(")")


def _ord(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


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
            extra.append("retrograde")
        if p.get("combustion") and p["combustion"]["is_combust"]:
            extra.append("combust")
        d = dignity(graha, self.sign[graha])
        if d not in ("neutral sign",):
            extra.insert(0, d)
        tail = f" ({', '.join(extra)})" if extra else ""
        return f"{graha} in H{self.house[graha]} {_short(self.sign[graha])} {p['degree_dms']}{tail}"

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

def find_yogas(c: Chart) -> list[dict]:
    y = []
    # Gajakesari: Jupiter in a kendra from the Moon
    hm = c.house_from_moon("Jupiter")
    if hm in KENDRAS:
        y.append({"name": "Gajakesari Yoga", "tone": POSITIVE,
                  "text": "Jupiter in a kendra from the Moon: respect, sound judgement and protection.",
                  "basis": f"Jupiter is {_ord(hm)} from the Moon"})
    # Budhaditya
    if c.sign["Sun"] == c.sign["Mercury"]:
        comb = c.g["Mercury"]["combustion"]["is_combust"]
        y.append({"name": "Budhaditya Yoga", "tone": NEUTRAL if comb else POSITIVE,
                  "text": "Sun and Mercury together: intelligence and communication skill"
                          + (" (Mercury is combust, so the result is muted)." if comb else "."),
                  "basis": f"Sun and Mercury in {_short(c.sign['Sun'])}"})
    # Pancha Mahapurusha
    mp = {"Mars": "Ruchaka", "Mercury": "Bhadra", "Jupiter": "Hamsa", "Venus": "Malavya", "Saturn": "Shasha"}
    for g, name in mp.items():
        d = dignity(g, c.sign[g])
        if c.house[g] in KENDRAS and d in ("exalted", "own sign", "moolatrikona"):
            y.append({"name": f"{name} Yoga (Pancha Mahapurusha)", "tone": POSITIVE,
                      "text": f"{g} {d} in a kendra amplifies {KARAKAS[g]}.",
                      "basis": c.place(g)})
    # Chandra-Mangala
    if c.sign["Moon"] == c.sign["Mars"]:
        y.append({"name": "Chandra-Mangala Yoga", "tone": POSITIVE,
                  "text": "Moon with Mars: drive to earn and enterprising instincts.",
                  "basis": f"Moon and Mars in {_short(c.sign['Moon'])}"})
    # Raja yoga: kendra lord with trikona lord (conjunction, exchange or mutual aspect)
    kendra_lords = {c.lord_of(h) for h in (1, 4, 7, 10)}
    trikona_lords = {c.lord_of(h) for h in (1, 5, 9)}
    for g in SEVEN:
        owned = set(c.houses_owned(g))
        if owned & {4, 7, 10} and owned & {5, 9}:
            y.append({"name": "Yogakaraka", "tone": POSITIVE,
                      "text": f"{g} rules both a kendra and a trikona for this Lagna and is the chart's yogakaraka.",
                      "basis": f"{g} rules H{', H'.join(map(str, sorted(owned)))}"})
    rj = _linked_pairs(c, kendra_lords, trikona_lords)
    if rj:
        y.append({"name": "Raja Yoga", "tone": POSITIVE,
                  "text": "Kendra and trikona lords are linked ("
                          + "; ".join(f"{a} + {b} by {r}" for a, b, r in rj) + "): support for status and authority.",
                  "basis": "; ".join(sorted({c.place(g) for a, b, _ in rj for g in (a, b)}))})
    # Dhana yoga: lords of 2/11 with lords of 5/9
    dh = _linked_pairs(c, {c.lord_of(2), c.lord_of(11)}, {c.lord_of(5), c.lord_of(9)})
    if dh:
        y.append({"name": "Dhana Yoga", "tone": POSITIVE,
                  "text": "Wealth lords (2nd/11th) are linked with fortune lords (5th/9th) ("
                          + "; ".join(f"{a} + {b} by {r}" for a, b, r in dh) + "): capacity to accumulate.",
                  "basis": "; ".join(sorted({c.place(g) for a, b, _ in dh for g in (a, b)}))})
    # Viparita Raja yoga
    for h, name in ((6, "Harsha"), (8, "Sarala"), (12, "Vimala")):
        lord = c.lord_of(h)
        if c.house[lord] in DUSTHANAS:
            y.append({"name": f"{name} Yoga (Viparita Raja)", "tone": POSITIVE,
                      "text": f"Lord of the {_ord(h)} in a dusthana: success that comes out of adversity.",
                      "basis": c.place(lord)})
    # Parivartana (sign exchange)
    for i, a in enumerate(SEVEN):
        for b in SEVEN[i + 1:]:
            if c.sign[a] in OWN_SIGNS[b] and c.sign[b] in OWN_SIGNS[a]:
                y.append({"name": "Parivartana Yoga", "tone": NEUTRAL,
                          "text": f"{a} and {b} exchange signs, binding the houses they rule "
                                  f"(H{c.house[a]} and H{c.house[b]}).",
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
                          "text": f"{g}'s debilitation is cancelled by {', '.join(sorted(cancel))} in a kendra: "
                                  "early struggle that turns into strength.",
                          "basis": c.place(g)})
    # Kemadruma
    others = [g for g in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")]
    adj = [g for g in others if c.house_from_moon(g) in (1, 2, 12)]
    if not adj:
        cancelled = [g for g in others if c.house[g] in KENDRAS or c.house_from_moon(g) in KENDRAS]
        y.append({"name": "Kemadruma Yoga", "tone": NEUTRAL if cancelled else CHALLENGING,
                  "text": "No planet beside the Moon: periods of emotional isolation"
                          + (f"; cancelled by {', '.join(cancelled)} in a kendra." if cancelled else "."),
                  "basis": "no graha (excluding Sun and nodes) in 2nd, 12th or with the Moon"})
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
            "basis": f"Mars is {_ord(hl)} from Lagna and {_ord(hm)} from the Moon"}


# --------------------------------------------------------------------------- sections

def _lord_in_house(c: Chart, h: int) -> dict:
    lord = c.lord_of(h)
    st = strength(c, lord)
    lh = c.house[lord]
    if lh in TRIKONAS or lh in KENDRAS:
        where = f"well placed in the {_ord(lh)} ({HOUSE_TOPICS[lh]})"
        score = st["score"] + 1
    elif lh in DUSTHANAS:
        where = f"in the {_ord(lh)} ({HOUSE_TOPICS[lh]}), a dusthana"
        score = st["score"] - 1
    else:
        where = f"in the {_ord(lh)} ({HOUSE_TOPICS[lh]})"
        score = st["score"] + (0.5 if lh in UPACHAYAS else 0)
    text = (f"The {_ord(h)} lord {lord} is {where} and is {st['label']} ({st['dignity']}), "
            f"so {HOUSE_TOPICS[h]} are expressed through {HOUSE_TOPICS[lh]}.")
    return _f(text, _tone(score), c.place(lord))


def _occupants(c: Chart, h: int) -> list[dict]:
    out = []
    for g in c.occupants(h):
        st = strength(c, g)
        benefic = g in NATURAL_BENEFICS
        score = st["score"] + (0.5 if benefic else -0.5 if h not in UPACHAYAS else 0.5)
        out.append(_f(f"{g} occupies the {_ord(h)}, adding {KARAKAS[g]} to {HOUSE_TOPICS[h].split(',')[0]} "
                      f"({st['label']}).", _tone(score), c.place(g)))
    return out


def personality(c: Chart) -> dict:
    lagna_lord = c.lord_of(1)
    nak = c.k["panchang"]["nakshatra"]
    deity, nature, kw = NAKSHATRA_TRAITS[nak["index"] - 1]
    ll = strength(c, lagna_lord)
    factors = [
        _f(LAGNA_TRAITS[c.lagna], NEUTRAL, f"Lagna {_short(c.lagna)} {c.k['lagna']['degree_dms']}"),
        _f(f"Lagna lord {lagna_lord} sits in the {_ord(c.house[lagna_lord])} house: "
           f"life energy flows towards {HOUSE_TOPICS[c.house[lagna_lord]]}. It is {ll['label']}.",
           _tone(ll["score"]), c.place(lagna_lord)),
        _f(MOON_TRAITS[c.moon_sign], NEUTRAL, c.place("Moon")),
        _f(f"Janma nakshatra {nak['name']} pada {nak['pada']} (deity {deity}, {nature} nature): {kw}.",
           NEUTRAL, f"Moon in {nak['name']} pada {nak['pada']}, ruled by {nak['lord']}"),
    ]
    factors += _occupants(c, 1)
    asp = [g for g in c.aspects_on(1) if c.house[g] != 1]
    if asp:
        ben = [g for g in asp if g in NATURAL_BENEFICS]
        factors.append(_f(f"Lagna is aspected by {', '.join(asp)}.",
                          POSITIVE if ben and len(ben) >= len(asp) / 2 else NEUTRAL,
                          "graha drishti on H1"))
    summary = (f"{_short(c.lagna)} Lagna with {_short(c.moon_sign)} Moon in {nak['name']}. "
               f"Lagna lord {lagna_lord} is {ll['label']} in the {_ord(c.house[lagna_lord])}.")
    return {"id": "personality", "title": "Personality & core nature", "summary": summary, "factors": factors}


def _dasha_lord_reading(c: Chart, level: str, lord: str) -> dict:
    st = strength(c, lord)
    owned = c.houses_owned(lord)
    if lord in ("Rahu", "Ketu"):
        disp = RASHI_LORDS[c.sign[lord]]
        owned_txt = f"acts for its dispositor {disp} (rules H{', H'.join(map(str, c.houses_owned(disp)))})"
    else:
        owned_txt = f"rules H{', H'.join(map(str, owned))}"
    good = [h for h in owned if h in KENDRAS | TRIKONAS | {11}]
    bad = [h for h in owned if h in DUSTHANAS]
    score = st["score"] + 0.5 * len(good) - 0.5 * len(bad)
    topics = "; ".join(HOUSE_TOPICS[h] for h in owned) or KARAKAS[lord]
    text = (f"{level} of {lord}: {lord} {owned_txt} and sits in the {_ord(c.house[lord])}. "
            f"Expect themes of {topics}, played out through {HOUSE_TOPICS[c.house[lord]]}. "
            f"{lord} is {st['label']} here.")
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
            factors.append(_f(f"{ad} is {_ord(rel)} from {md}: "
                              + ("friction between the two period lords." if tone == CHALLENGING
                                 else "the two period lords cooperate." if tone == POSITIVE
                                 else "a mixed link between the period lords."),
                              tone, f"{c.place(md)}; {c.place(ad)}"))
    tr = {t["graha"]: t for t in c.k["transits"]["positions"]}
    ss = c.k["transits"]["sade_sati"]
    sh = tr["Saturn"]["house_from_moon"]
    if ss["active"]:
        factors.append(_f(f"Sade Sati is running ({ss['phase']}): a slow, testing period that rewards "
                          "patience, structure and humility.", CHALLENGING,
                          f"transit Saturn {_ord(sh)} from natal Moon"))
    elif sh in (4, 8):
        factors.append(_f(f"Saturn transits the {_ord(sh)} from the Moon "
                          f"({'Kantaka' if sh == 4 else 'Ashtama'} Shani): pressure on "
                          f"{'home and peace of mind' if sh == 4 else 'health and stability'}.",
                          CHALLENGING, f"transit Saturn {_ord(sh)} from natal Moon"))
    elif sh in (3, 6, 11):
        factors.append(_f(f"Saturn transits the {_ord(sh)} from the Moon, a favourable upachaya: "
                          "steady effort pays off.", POSITIVE, f"transit Saturn {_ord(sh)} from natal Moon"))
    else:
        factors.append(_f(f"Saturn transits the {_ord(sh)} from the Moon ({HOUSE_TOPICS[sh]}).",
                          NEUTRAL, f"transit Saturn {_ord(sh)} from natal Moon"))
    jh = tr["Jupiter"]["house_from_moon"]
    jt = POSITIVE if jh in (2, 5, 7, 9, 11) else CHALLENGING if jh in (6, 8, 12) else NEUTRAL
    factors.append(_f(f"Jupiter transits the {_ord(jh)} from the Moon, touching {HOUSE_TOPICS[jh]}"
                      + (": a supportive transit." if jt == POSITIVE else
                         ": Jupiter's support is reduced here." if jt == CHALLENGING else "."),
                      jt, f"transit Jupiter {_ord(jh)} from natal Moon"))
    rh, kh = tr["Rahu"]["house_from_moon"], tr["Ketu"]["house_from_moon"]
    rt = POSITIVE if rh in (3, 6, 11) else CHALLENGING if rh in (1, 8, 12) else NEUTRAL
    factors.append(_f(f"Rahu/Ketu transit the {_ord(rh)}/{_ord(kh)} axis from the Moon: "
                      f"ambition around {HOUSE_TOPICS[rh].split(',')[0]}, letting go around "
                      f"{HOUSE_TOPICS[kh].split(',')[0]}.", rt,
                      f"transit Rahu {_ord(rh)}, Ketu {_ord(kh)} from natal Moon"))
    md = cur.get("mahadasha", {}).get("lord", "?")
    ad = cur.get("antardasha", {}).get("lord", "?")
    summary = f"Running {md} Mahadasha / {ad} Antardasha, with Saturn {_ord(sh)} and Jupiter {_ord(jh)} from the Moon."
    return {"id": "current_phase", "title": "Current phase & timing", "summary": summary, "factors": factors}


def _area(c: Chart, ident: str, title: str, houses: list[int], karakas: list[str],
          extra: list[dict] | None = None) -> dict:
    factors = []
    for h in houses:
        factors.append(_lord_in_house(c, h))
        factors += _occupants(c, h)
    for k in karakas:
        st = strength(c, k)
        factors.append(_f(f"Karaka {k} ({KARAKAS[k]}) is {st['label']}: {', '.join(st['notes'])}.",
                          _tone(st["score"]), c.place(k)))
    factors += extra or []
    pos = sum(f["tone"] == POSITIVE for f in factors)
    neg = sum(f["tone"] == CHALLENGING for f in factors)
    outlook = "supportive" if pos - neg >= 2 else "challenging" if neg - pos >= 2 else "mixed"
    summary = f"Overall {outlook}: {pos} supportive and {neg} challenging indicators from H{', H'.join(map(str, houses))} and {', '.join(karakas)}."
    return {"id": ident, "title": title, "summary": summary, "outlook": outlook, "factors": factors}


def interpret(k: dict) -> dict:
    c = Chart(k)
    yogas = find_yogas(c)
    mg = manglik(c)
    yoga_for = lambda *names: [_f(f"{y['name']}: {y['text']}", y["tone"], y["basis"])
                               for y in yogas if any(n in y["name"] for n in names)]
    rel_extra = []
    if mg["from_lagna"] or mg["from_moon"]:
        where = " and ".join(w for w, on in (("Lagna", mg["from_lagna"]), ("Moon", mg["from_moon"])) if on)
        rel_extra.append(_f(f"Mangal (Kuja) dosha from {where}"
                            + ("; mitigated by Mars's own dignity." if mg["mitigated_by_dignity"] else "."),
                            NEUTRAL if mg["mitigated_by_dignity"] else CHALLENGING, mg["basis"]))
    d9_7 = RASHI_LORDS[(c.d9_lagna + 6) % 12]
    rel_extra.append(_f(f"In the Navamsa (D9), the 7th lord is {d9_7}, placed in "
                        f"{_short(c.d9_sign[d9_7])} ({dignity(d9_7, c.d9_sign[d9_7])}).",
                        _tone(DIGNITY_SCORE[dignity(d9_7, c.d9_sign[d9_7])]),
                        f"D9 Lagna {_short(c.d9_lagna)}"))
    health_extra = []
    paksha = k["panchang"]["tithi"]["paksha"]
    health_extra.append(_f(f"Moon born in {paksha} paksha "
                           + ("(waxing, stronger for resilience)." if paksha == "Shukla"
                              else "(waning; protect emotional and physical reserves)."),
                           POSITIVE if paksha == "Shukla" else NEUTRAL, f"Tithi {k['panchang']['tithi']['name']}"))
    sections = [
        personality(c),
        current_phase(c),
        _area(c, "career", "Career", [10], ["Sun", "Saturn"], yoga_for("Raja", "Yogakaraka", "Pancha")),
        _area(c, "finance", "Finance", [2, 11], ["Jupiter"], yoga_for("Dhana", "Chandra-Mangala")),
        _area(c, "relationships", "Relationships", [7], ["Venus"], rel_extra),
        _area(c, "health", "Health", [1, 6, 8], ["Sun", "Moon"], health_extra),
    ]
    return {
        "engine": "parashari-rules",
        "version": RULES_VERSION,
        "strengths": [strength(c, g) for g in SEVEN + ["Rahu", "Ketu"]],
        "yogas": yogas,
        "manglik": mg,
        "sections": sections,
        "disclaimer": ("Rule-based Parashari reading generated from the calculated chart. "
                       "It is indicative, not deterministic, and does not replace a full consultation."),
    }
