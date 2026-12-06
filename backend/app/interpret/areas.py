"""Life-area knowledge base and natal (promise) readings.

Each area is read from its own bhavas, their lords, its karakas, Ashtakavarga
support, the Navamsa and relevant yogas, with area-specific wording, so no
sentence is shared between areas. Classical basis: BPHS (bhava and karaka
rules, Ashtakavarga), Phaladeepika (bhava results), common Parashari practice
(lord placed 6/8/12 from its own house weakens that house).
"""
from __future__ import annotations

from ..engine.constants import RASHI_LORDS
from ..i18n import T, join_and, term
from .tables import DUSTHANAS, KENDRAS, NATURAL_BENEFICS, TRIKONAS

AREAS = {
    "career": {
        "title": "Career",
        "primary": 10,
        "support": [11, 6, 2],
        "karakas": {"Sun": "authority and recognition", "Saturn": "service, endurance and long-term standing",
                    "Mercury": "skills, trade and communication"},
        "houses": {10: "profession and public standing", 11: "promotions, income from work and recognition",
                   6: "service, competition and daily workload", 2: "earnings and professional reputation",
                   3: "initiative and self-made ventures", 7: "business partnerships and clients",
                   1: "personal drive", 5: "management and advisory roles", 9: "mentors and fortune at work",
                   4: "workplace stability", 8: "sudden changes at work", 12: "foreign postings and behind-the-scenes roles"},
    },
    "finance": {
        "title": "Finance",
        "primary": 2,
        "support": [11, 5, 9],
        "karakas": {"Jupiter": "wealth and prosperity", "Venus": "comforts and luxuries", "Mercury": "trade and liquidity"},
        "houses": {2: "savings, family wealth and liquid assets", 11: "income and gains",
                   5: "investments and speculation", 9: "fortune and windfalls", 12: "expenses and losses",
                   8: "inheritance, insurance and sudden money", 4: "property and vehicles",
                   10: "earnings from status", 1: "self-earned wealth", 6: "loans and debts",
                   7: "shared resources and partners' money", 3: "money from own effort"},
    },
    "relationships": {
        "title": "Relationships",
        "primary": 7,
        "support": [5, 2, 11],
        "karakas": {"Venus": "love, attraction and the spouse", "Jupiter": "blessings in marriage and the husband (for women)",
                    "Moon": "emotional bonding"},
        "houses": {7: "marriage, spouse and partnerships", 5: "romance and children", 2: "family harmony",
                   11: "friendships and social circle", 8: "in-laws and marital longevity",
                   12: "intimacy and private life", 1: "how you show up in relationships", 4: "domestic happiness",
                   9: "the spouse's family and dharma", 3: "siblings and neighbours", 6: "disputes and separation",
                   10: "public life as a couple"},
    },
    "health": {
        "title": "Health",
        "primary": 1,
        "support": [6, 8, 12],
        "karakas": {"Sun": "vitality and immunity", "Moon": "mind, fluids and sleep", "Mars": "energy, blood and injuries"},
        "houses": {1: "vitality and overall constitution", 6: "illness, recovery and immunity",
                   8: "chronic conditions, accidents and surgery", 12: "sleep, hospital expenses and recuperation",
                   4: "peace of mind and the chest", 2: "diet and the face", 3: "stamina and the shoulders",
                   5: "digestion", 7: "lower abdomen", 9: "hips and general luck in health",
                   10: "knees and work stress", 11: "recovery and ankles"},
    },
}

# Natal occupant of the area's primary house: area-specific readings.
OCCUPANT = {
    "career": {
        "Sun": "Sun in the 10th gives a natural pull towards authority, government or leadership roles",
        "Moon": "Moon in the 10th brings a public-facing career and changes of role; work with people suits you",
        "Mars": "Mars in the 10th (dig-bala) gives drive, technical or command roles and a competitive edge",
        "Mercury": "Mercury in the 10th favours trade, writing, analysis, consulting and communication work",
        "Jupiter": "Jupiter in the 10th gives respected, advisory or teaching roles and ethical standing",
        "Venus": "Venus in the 10th favours creative, hospitality, finance or aesthetic professions",
        "Saturn": "Saturn in the 10th builds a career slowly through discipline; rise comes after steady effort",
        "Rahu": "Rahu in the 10th gives strong ambition, unconventional or foreign-linked work and sudden rises",
        "Ketu": "Ketu in the 10th gives specialised, research or spiritual work and periods of detachment from status",
    },
    "finance": {
        "Sun": "Sun in the 2nd links wealth to government, father or authority; guard against ego in money talks",
        "Moon": "Moon in the 2nd gives fluctuating but replenishing finances and income from public dealings",
        "Mars": "Mars in the 2nd gives earning through land, engineering or energy, with impulsive spending",
        "Mercury": "Mercury in the 2nd gives money through trade, speech, accounts and intellect",
        "Jupiter": "Jupiter in the 2nd is a classic wealth indicator: savings grow and family support is good",
        "Venus": "Venus in the 2nd brings comforts, jewellery, family wealth and earnings through art or luxury",
        "Saturn": "Saturn in the 2nd makes wealth slow and hard-earned, but disciplined savings accumulate late",
        "Rahu": "Rahu in the 2nd gives irregular, sometimes foreign or unconventional income; avoid risky schemes",
        "Ketu": "Ketu in the 2nd gives detachment from money and sudden losses; keep strict accounts",
    },
    "relationships": {
        "Sun": "Sun in the 7th brings a dignified but strong-willed partner; ego clashes need managing",
        "Moon": "Moon in the 7th gives an emotionally caring partner and a strong need for companionship",
        "Mars": "Mars in the 7th gives a passionate, assertive partner and arguments; Kuja dosha needs matching",
        "Mercury": "Mercury in the 7th gives a youthful, communicative partner and friendship-based bonds",
        "Jupiter": "Jupiter in the 7th blesses marriage with a wise, principled partner",
        "Venus": "Venus in the 7th gives an attractive, affectionate partner and a strong love life",
        "Saturn": "Saturn in the 7th delays or matures marriage; a steady, older or serious partner",
        "Rahu": "Rahu in the 7th brings an unconventional or cross-cultural partner and periods of confusion",
        "Ketu": "Ketu in the 7th brings detachment or spiritual bonds; expectations in marriage need care",
    },
    "health": {
        "Sun": "Sun in the Lagna gives strong vitality but heat-related issues and blood pressure need watching",
        "Moon": "Moon in the Lagna makes health sensitive to the mind; rest and routine matter",
        "Mars": "Mars in the Lagna gives energy and courage, with cuts, fevers and inflammation to watch",
        "Mercury": "Mercury in the Lagna keeps you youthful; nerves and skin are the sensitive points",
        "Jupiter": "Jupiter in the Lagna protects health and gives good recovery; watch weight and liver",
        "Venus": "Venus in the Lagna gives a pleasant constitution; watch sugar and indulgence",
        "Saturn": "Saturn in the Lagna gives endurance but slow recovery; bones, joints and chronic fatigue to watch",
        "Rahu": "Rahu in the Lagna gives restless energy and hard-to-diagnose issues; avoid toxins",
        "Ketu": "Ketu in the Lagna gives sudden, short-lived ailments and a sensitive nervous system",
    },
}

# Gochar phrasing: what a graha's transit does to a house meaning.
TRANSIT_GOOD = {
    "Jupiter": "brings growth, guidance and protection to", "Saturn": "rewards patient, disciplined effort in",
    "Rahu": "opens unconventional openings in", "Ketu": "helps cut away what no longer serves in",
    "Mars": "gives drive and decisive action in", "Sun": "brings visibility and support from authority in",
    "Venus": "brings ease and harmony to", "Mercury": "favours negotiation, paperwork and learning in",
}
TRANSIT_BAD = {
    "Jupiter": "over-extends or delays expected help in", "Saturn": "brings delays, heavier duties and pressure on",
    "Rahu": "creates confusion, temptation or anxiety around", "Ketu": "brings detachment or sudden breaks in",
    "Mars": "stirs friction, haste and accident-proneness in", "Sun": "brings ego clashes and official hurdles in",
    "Venus": "tempts indulgence and overspending in", "Mercury": "causes miscommunication and errors in",
}

TRANSIT_GOOD_ING = {
    "Jupiter": "bringing growth, guidance and protection to", "Saturn": "rewarding patient, disciplined effort in",
    "Rahu": "opening unconventional openings in", "Ketu": "helping you cut away what no longer serves in",
    "Mars": "giving drive and decisive action in", "Sun": "bringing visibility and support from authority in",
    "Venus": "bringing ease and harmony to", "Mercury": "favouring negotiation, paperwork and learning in",
}
TRANSIT_BAD_ING = {
    "Jupiter": "over-extending or delaying expected help in", "Saturn": "bringing delays, heavier duties and pressure on",
    "Rahu": "creating confusion, temptation or anxiety around", "Ketu": "bringing detachment or sudden breaks in",
    "Mars": "stirring friction, haste and accident-proneness in", "Sun": "bringing ego clashes and official hurdles in",
    "Venus": "tempting indulgence and overspending in", "Mercury": "causing miscommunication and errors in",
}

# Traditional upaya per graha (simple, non-gemstone).
UPAYA = {
    "Sun": "Offer water to the rising Sun and recite Aditya Hridayam on Sundays; respect your father and seniors.",
    "Moon": "Recite Om Som Somaya Namah on Mondays, keep a regular sleep routine and serve your mother.",
    "Mars": "Recite Hanuman Chalisa on Tuesdays, drive carefully and channel anger into exercise.",
    "Mercury": "Recite Vishnu Sahasranama on Wednesdays, double-check documents and feed green fodder to cows.",
    "Jupiter": "On Thursdays recite Om Brim Brihaspataye Namah, respect teachers and donate chana dal or turmeric.",
    "Venus": "Worship Lakshmi on Fridays, keep relationships respectful and donate white sweets or rice.",
    "Saturn": "Light a sesame-oil lamp on Saturdays, recite Hanuman Chalisa or Shani Stotra, and serve elders or labourers.",
    "Rahu": "Recite Durga Saptashati or Om Raam Rahave Namah, avoid shortcuts and intoxicants, feed birds.",
    "Ketu": "Worship Ganesha, recite Om Kem Ketave Namah, and donate a blanket or feed street dogs.",
}

ASPECTS = {"Jupiter": (5, 7, 9), "Saturn": (3, 7, 10), "Mars": (4, 7, 8), "Sun": (7,), "Moon": (7,),
           "Mercury": (7,), "Venus": (7,), "Rahu": (7,), "Ketu": (7,)}


def sav_quality(n: int) -> str:
    return "strong" if n >= 30 else "above average" if n >= 28 else "average" if n >= 25 else "weak"


_D9_SHOWN = ("exalted", "own sign", "debilitated", "moolatrikona")


def natal_area(c, area: str, strength, yogas: list[dict], ordinal, short) -> dict:
    """Natal promise for one life area. `strength`, `ordinal`, `short` are
    helpers from rules.py (passed in to avoid an import cycle). All text goes
    through T()/term() so it comes out in the active language."""
    A = AREAS[area]
    ph = A["primary"]
    meaning = A["houses"]
    sav = c.k["ashtakavarga"]["sav_by_house"]
    factors, score = [], 0.0

    def add(text, tone, basis, w):
        nonlocal score
        score += w
        factors.append({"text": text, "tone": tone, "basis": basis})

    def tone_of(v):
        return "positive" if v > 0.4 else "challenging" if v < -0.4 else "neutral"

    def m(h):
        return T(meaning[h]) if h in meaning else T("its affairs")

    # 1. Primary bhava lord: placement from Lagna and from its own house
    lord = c.lord_of(ph)
    st = strength(c, lord)
    lh = c.house[lord]
    from_own = (lh - ph) % 12 + 1
    v = st["score"] / 2
    notes = []
    if lh in KENDRAS | TRIKONAS or lh == 11:
        v += 0.75
        notes.append(T("a strong placement"))
    elif lh in DUSTHANAS:
        v -= 0.75
        notes.append(T("a dusthana, which strains this area"))
    if from_own in (6, 8, 12) and lh not in DUSTHANAS:
        v -= 0.5
        notes.append(T("it is {n} from its own house, which drains it", n=ordinal(from_own)))
    dig = term(st["dignity"])
    if st["d9_dignity"] in _D9_SHOWN:
        dig = T("{d}, {d9} in Navamsa", d=dig, d9=term(st["d9_dignity"]))
    add(T("Your {n} house of {topic} is in {sign}. Its lord {lord} sits in your {ln} house ({lmean}), {note}, "
          "and is {label} ({dig}).", n=ordinal(ph), topic=m(ph), sign=short(c.sign_of_house(ph)), lord=term(lord),
          ln=ordinal(lh), lmean=m(lh), note="; ".join(notes) or T("a neutral placement"), label=term(st["label"]),
          dig=dig) + " " + _lord_reading(area, lh),
        tone_of(v), c.place(lord), v)

    # 2. Ashtakavarga of the primary house
    n = sav[ph - 1]
    v = 0.75 if n >= 30 else 0.4 if n >= 28 else -0.75 if n < 25 else 0
    tail = ("so transits through it tend to deliver for this area." if n >= 28 else
            "so results here need more effort and good dashas." if n < 25 else
            "so results depend mostly on dasha and transit timing.")
    add(T("The {h} house holds {n} Sarvashtakavarga points ({q}; 28 is the benchmark), ", h=ordinal(ph), n=n,
          q=term(sav_quality(n))) + T(tail),
        tone_of(v), T("SAV of H{h} = {n}", h=ph, n=n), v)

    # 3. Occupants of the primary house
    for g in c.occupants(ph):
        gs = strength(c, g)
        v = (0.6 if g in NATURAL_BENEFICS else -0.4) + gs["score"] / 6
        add(T(OCCUPANT[area][g]) + T(" (here {label}).", label=term(gs["label"])), tone_of(v), c.place(g), v)

    # 4. Aspects on the primary house
    asp = [g for g in c.aspects_on(ph) if c.house[g] != ph]
    if asp:
        ben = [g for g in asp if g in NATURAL_BENEFICS]
        mal = [g for g in asp if g not in NATURAL_BENEFICS]
        v = 0.4 * len(ben) - 0.3 * len(mal)
        bits = []
        if ben:
            bits.append(T("{who} protects it" if len(ben) == 1 else "{who} protect it", who=join_and(term(g) for g in ben)))
        if mal:
            bits.append(T("{who} adds pressure" if len(mal) == 1 else "{who} add pressure", who=join_and(term(g) for g in mal)))
        add(T("Aspects on the {n} house: {what}.", n=ordinal(ph), what="; ".join(bits)), tone_of(v),
            T("graha drishti: {list}", list=", ".join(T("{g} from H{h}", g=term(g), h=c.house[g]) for g in asp)), v)

    # 5. Karakas
    for k, role in A["karakas"].items():
        ks = strength(c, k)
        v = ks["score"] / 3
        add(T("{k}, significator of {role}, is {label} ({notes}).", k=term(k), role=T(role), label=term(ks["label"]),
              notes=", ".join(term(x) for x in ks["notes"][:3])),
            tone_of(v), c.place(k), v)

    # 6. Supporting houses (one line)
    sup = []
    for h in A["support"]:
        sl = c.lord_of(h)
        good = c.house[sl] in KENDRAS | TRIKONAS | {11} and strength(c, sl)["score"] > -1
        sup.append((h, sl, good))
    v = 0.25 * sum(1 if g else -1 for *_, g in sup)
    add(T("Supporting houses: {list}.", list="; ".join(
        T("{n} ({topic}) ruled by {lord} in the {ln} — well placed" if good else
          "{n} ({topic}) ruled by {lord} in the {ln} — needs support",
          n=ordinal(h), topic=m(h), lord=term(sl), ln=ordinal(c.house[sl])) for h, sl, good in sup)),
        tone_of(v), ", ".join(T("H{h} lord {lord}", h=h, lord=term(sl)) for h, sl, _ in sup), v)

    # 7. Area-specific extras
    if area == "relationships":
        d9_7 = RASHI_LORDS[(c.d9_lagna + 6) % 12]
        from .rules import dignity
        d = dignity(d9_7, c.d9_sign[d9_7])
        vd = dignity("Venus", c.d9_sign["Venus"])
        v = (0.5 if d in ("exalted", "own sign", "moolatrikona", "friend's sign") else -0.5 if d in ("debilitated", "enemy's sign") else 0) \
            + (0.4 if vd in ("exalted", "own sign", "moolatrikona") else -0.4 if vd == "debilitated" else 0)
        add(T("In the Navamsa (the marriage chart), the 7th lord {lord} is in {sign} ({d}) and Venus is in {vsign} ({vd}).",
              lord=term(d9_7), sign=short(c.d9_sign[d9_7]), d=term(d), vsign=short(c.d9_sign["Venus"]), vd=term(vd)),
            tone_of(v), T("D9 Lagna {sign}", sign=short(c.d9_lagna)), v)
        mars_h, mars_m = c.house["Mars"], c.house_from_moon("Mars")
        if mars_h in (1, 2, 4, 7, 8, 12) or mars_m in (1, 2, 4, 7, 8, 12):
            md = dignity("Mars", c.sign["Mars"])
            mitig = md in ("own sign", "exalted", "moolatrikona")
            add(T("Kuja (Mangal) dosha is present but is cancelled by Mars's own dignity.") if mitig else
                T("Kuja (Mangal) dosha is present; match it with a similar chart and avoid hasty decisions in marriage."),
                "neutral" if mitig else "challenging",
                T("Mars {l} from Lagna, {m} from Moon", l=ordinal(mars_h), m=ordinal(mars_m)), 0 if mitig else -0.5)
    if area == "health":
        mal_dus = [g for g in ("Saturn", "Mars", "Rahu", "Ketu", "Sun") if c.house[g] in (6, 8, 12)]
        if mal_dus:
            v = 0.3 if any(c.house[g] == 6 for g in mal_dus) else -0.3
            add(T("{who} in dusthana ({where}): malefics in the 6th fight disease, while in the 8th or 12th they "
                  "show weak spots that need early care.", who=join_and(term(g) for g in mal_dus),
                  where=", ".join(ordinal(c.house[g]) for g in mal_dus)),
                tone_of(v), ", ".join(c.place(g) for g in mal_dus), v)
        paksha = c.k["panchang"]["tithi"]["paksha"]
        add(T("Born in Shukla paksha with a waxing Moon, which supports resilience.") if paksha == "Shukla"
            else T("Born in Krishna paksha (waning Moon): rest and routine restore you better than willpower."),
            "positive" if paksha == "Shukla" else "neutral",
            T("Tithi {name}", name=term(c.k["panchang"]["tithi"]["name"])),
            0.3 if paksha == "Shukla" else 0)

    # 8. Relevant yogas
    keys = {"career": ("Raja", "Yogakaraka", "Mahapurusha", "Neecha", "Budhaditya"),
            "finance": ("Dhana", "Chandra-Mangala", "Gajakesari", "Parivartana"),
            "relationships": ("Malavya", "Parivartana"),
            "health": ("Viparita", "Kemadruma", "Hamsa")}[area]
    for y in yogas:
        if any(k in y["name"] for k in keys):
            v = 0.5 if y["tone"] == "positive" else -0.4 if y["tone"] == "challenging" else 0
            add(f"{term(y['name'])}: {y['text']}", y["tone"], y["basis"], v)

    rating = rate(score / 2)
    summary = _promise_summary(area, rating, lord, lh, n, ordinal)
    return {"id": area, "title": T(A["title"]), "summary": summary, "outlook": rating_outlook(rating),
            "rating": rating, "score": round(score, 2), "factors": factors}


RATINGS = ["Difficult", "Testing", "Mixed", "Good", "Excellent"]


def rate(v: float) -> str:
    return "Excellent" if v >= 1.75 else "Good" if v >= 0.6 else "Mixed" if v > -0.6 else "Testing" if v > -1.75 else "Difficult"


def rating_outlook(r: str) -> str:
    return {"Excellent": "supportive", "Good": "supportive", "Mixed": "mixed"}.get(r, "challenging")


LORD_LINE = {
    "career": "Work tends to express itself through {topic}.",
    "finance": "Money flows through {topic}.",
    "relationships": "Partnership life is coloured by {topic}.",
    "health": "Your constitution is tied to {topic}.",
}

PROMISE_LEAD = {
    "career": {"Excellent": "A strong career promise", "Good": "A sound career promise",
               "Mixed": "A career that rises with the right periods", "Testing": "Career needs persistence",
               "Difficult": "Career is the chart's growth edge"},
    "finance": {"Excellent": "Strong wealth yoga", "Good": "Steady wealth promise",
                "Mixed": "Finances rise and fall with the dashas", "Testing": "Wealth comes through discipline",
                "Difficult": "Money needs careful, conservative handling"},
    "relationships": {"Excellent": "Well-supported marriage and partnerships", "Good": "Good relationship promise",
                      "Mixed": "Relationships need conscious effort", "Testing": "Partnerships bring lessons",
                      "Difficult": "Relationships are a karmic area that needs patience"},
    "health": {"Excellent": "Robust constitution", "Good": "Good vitality", "Mixed": "Average constitution",
               "Testing": "Health needs routine and prevention", "Difficult": "Health needs regular attention"},
}


def _lord_reading(area: str, lh: int) -> str:
    from .tables import HOUSE_TOPICS
    return T(LORD_LINE[area], topic=T(HOUSE_TOPICS[lh]))


def _promise_summary(area, rating, lord, lh, sav, ordinal) -> str:
    lead = PROMISE_LEAD[area][rating]
    if AREAS[area]["primary"] == 1:
        tail = T(": the Lagna lord {lord} sits in the {ln}, with {sav} SAV points on the house.",
                 lord=term(lord), ln=ordinal(lh), sav=sav)
    else:
        tail = T(": the {n} lord {lord} sits in the {ln}, with {sav} SAV points on the house.",
                 n=ordinal(AREAS[area]["primary"]), lord=term(lord), ln=ordinal(lh), sav=sav)
    return T(lead) + tail
