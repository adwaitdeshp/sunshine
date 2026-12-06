"""Avakhada Chakra: the classical birth-detail attributes derived from the
Janma Rashi (Moon sign), Janma Nakshatra and Janma Tithi. Pure table lookups
on engine output; nothing here computes positions."""
from __future__ import annotations

# Moon sign (0 = Aries) based
VARNA = ["Kshatriya", "Vaishya", "Shudra", "Brahmin"]  # fire, earth, air, water triplicities
TATVA = ["Agni (Fire)", "Prithvi (Earth)", "Vayu (Air)", "Jala (Water)"]
VASHYA = ["Chatushpada (quadruped)", "Chatushpada (quadruped)", "Manava (human)", "Jalachara (water)",
          "Vanachara (wild)", "Manava (human)", "Manava (human)", "Keeta (insect)",
          ("Manava (human)", "Chatushpada (quadruped)"), ("Chatushpada (quadruped)", "Jalachara (water)"),
          "Manava (human)", "Jalachara (water)"]

# Nakshatra (0 = Ashwini) based
YONI = ["Ashwa (horse)", "Gaja (elephant)", "Mesha (sheep)", "Sarpa (serpent)", "Sarpa (serpent)",
        "Shvana (dog)", "Marjara (cat)", "Mesha (sheep)", "Marjara (cat)", "Mushaka (rat)",
        "Mushaka (rat)", "Gau (cow)", "Mahisha (buffalo)", "Vyaghra (tiger)", "Mahisha (buffalo)",
        "Vyaghra (tiger)", "Mriga (deer)", "Mriga (deer)", "Shvana (dog)", "Vanara (monkey)",
        "Nakula (mongoose)", "Vanara (monkey)", "Simha (lion)", "Ashwa (horse)", "Simha (lion)",
        "Gau (cow)", "Gaja (elephant)"]
_DEVA = {0, 4, 6, 7, 12, 14, 16, 21, 26}          # Ashwini, Mrigashira, Punarvasu, Pushya, Hasta, Swati, Anuradha, Shravana, Revati
_MANUSHYA = {1, 3, 5, 10, 11, 19, 20, 24, 25}     # Bharani, Rohini, Ardra, P/U Phalguni, P/U Ashadha, P/U Bhadrapada
GANA = ["Deva" if i in _DEVA else "Manushya" if i in _MANUSHYA else "Rakshasa" for i in range(27)]
NADI_CYCLE = ["Adi (Vata)", "Madhya (Pitta)", "Antya (Kapha)", "Antya (Kapha)", "Madhya (Pitta)", "Adi (Vata)"]

# Paya from the Moon's house counted from the Lagna
PAYA = {1: "Swarna (gold)", 6: "Swarna (gold)", 11: "Swarna (gold)",
        2: "Rajat (silver)", 5: "Rajat (silver)", 9: "Rajat (silver)",
        3: "Tamra (copper)", 7: "Tamra (copper)", 10: "Tamra (copper)",
        4: "Loha (iron)", 8: "Loha (iron)", 12: "Loha (iron)"}


_SUFFIX = {1: "st", 2: "nd", 3: "rd"}


def avakhada(moon_sign0: int, moon_deg_in_sign: float, nak_index: int,  # nak_index 0 = Ashwini
             lagna_sign0: int,
             tithi: dict, nakshatra: dict, moon_sign_name: str, moon_sign_lord: str) -> dict:
    v = VASHYA[moon_sign0]
    if isinstance(v, tuple):
        v = v[0] if moon_deg_in_sign < 15 else v[1]
    moon_house = (moon_sign0 - lagna_sign0) % 12 + 1
    return {
        "janma_rashi": moon_sign_name,
        "rashi_lord": moon_sign_lord,
        "janma_nakshatra": nakshatra["name"],
        "nakshatra_pada": nakshatra["pada"],
        "nakshatra_lord": nakshatra["lord"],
        "janma_tithi": f"{tithi['paksha']} {tithi['name']}",
        "varna": VARNA[moon_sign0 % 4],
        "vashya": v,
        "yoni": YONI[nak_index],
        "gana": GANA[nak_index],
        "nadi": NADI_CYCLE[nak_index % 6],
        "tatva": TATVA[moon_sign0 % 4],
        "paya": PAYA[moon_house],
        "basis": "Varna, Vashya, Tatva from the Moon sign; Yoni, Gana, Nadi from the Janma Nakshatra; "
                 f"Paya from the Moon in the {moon_house}{_SUFFIX.get(moon_house, 'th')} house from Lagna.",
    }
