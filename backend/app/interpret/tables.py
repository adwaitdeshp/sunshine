"""Classical Parashari reference tables used by the rule engine.

Sign indices are 0-based (0 = Aries). Sources: Brihat Parashara Hora Shastra
(dignities, natural friendship, aspects, yoga definitions) as commonly applied.
"""

EXALTATION = {"Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3,
              "Venus": 11, "Saturn": 6, "Rahu": 1, "Ketu": 7}
DEBILITATION = {g: (s + 6) % 12 for g, s in EXALTATION.items()}
MOOLATRIKONA = {"Sun": 4, "Moon": 1, "Mars": 0, "Mercury": 5, "Jupiter": 8,
                "Venus": 6, "Saturn": 10}
OWN_SIGNS = {"Sun": [4], "Moon": [3], "Mars": [0, 7], "Mercury": [2, 5],
             "Jupiter": [8, 11], "Venus": [1, 6], "Saturn": [9, 10]}

# Naisargika (natural) relationships: (friends, neutrals, enemies)
NATURAL_RELATIONS = {
    "Sun": ({"Moon", "Mars", "Jupiter"}, {"Mercury"}, {"Venus", "Saturn"}),
    "Moon": ({"Sun", "Mercury"}, {"Mars", "Jupiter", "Venus", "Saturn"}, set()),
    "Mars": ({"Sun", "Moon", "Jupiter"}, {"Venus", "Saturn"}, {"Mercury"}),
    "Mercury": ({"Sun", "Venus"}, {"Mars", "Jupiter", "Saturn"}, {"Moon"}),
    "Jupiter": ({"Sun", "Moon", "Mars"}, {"Saturn"}, {"Mercury", "Venus"}),
    "Venus": ({"Mercury", "Saturn"}, {"Mars", "Jupiter"}, {"Sun", "Moon"}),
    "Saturn": ({"Mercury", "Venus"}, {"Jupiter"}, {"Sun", "Moon", "Mars"}),
}

# Special (graha drishti) aspects in addition to the 7th, counted inclusively.
SPECIAL_ASPECTS = {"Mars": (4, 8), "Jupiter": (5, 9), "Saturn": (3, 10)}

NATURAL_BENEFICS = {"Jupiter", "Venus", "Mercury", "Moon"}
NATURAL_MALEFICS = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}

KENDRAS = {1, 4, 7, 10}
TRIKONAS = {1, 5, 9}
DUSTHANAS = {6, 8, 12}
UPACHAYAS = {3, 6, 10, 11}

HOUSE_TOPICS = {
    1: "self, body and vitality", 2: "wealth, family and speech",
    3: "courage, effort and siblings", 4: "home, mother and inner peace",
    5: "intellect, children and creativity", 6: "work routines, debts, rivals and illness",
    7: "partnership and marriage", 8: "longevity, upheaval and hidden matters",
    9: "fortune, dharma and teachers", 10: "career, status and action",
    11: "gains, income and networks", 12: "expenses, loss, foreign lands and release",
}

KARAKAS = {
    "Sun": "authority, father, vitality", "Moon": "mind, mother, emotions",
    "Mars": "energy, courage, property", "Mercury": "intellect, speech, commerce",
    "Jupiter": "wisdom, wealth, children, guidance", "Venus": "love, comfort, art, spouse",
    "Saturn": "discipline, longevity, labour, delay", "Rahu": "ambition, the unconventional, foreign",
    "Ketu": "detachment, spirituality, past skills",
}

LAGNA_TRAITS = [
    "Aries rising: direct, energetic and pioneering; quick to start, needs to learn patience.",
    "Taurus rising: steady, sensual and practical; values security and builds slowly but surely.",
    "Gemini rising: curious, communicative and adaptable; a quick, restless intellect.",
    "Cancer rising: caring, intuitive and protective; strongly tied to home and feeling.",
    "Leo rising: dignified, generous and self-assured; natural leadership and a wish to be seen.",
    "Virgo rising: analytical, precise and service-minded; attentive to detail and health.",
    "Libra rising: diplomatic, aesthetic and fair-minded; seeks balance through relationships.",
    "Scorpio rising: intense, private and resilient; probes beneath the surface.",
    "Sagittarius rising: optimistic, principled and freedom-loving; drawn to learning and travel.",
    "Capricorn rising: disciplined, ambitious and reserved; achieves through sustained effort.",
    "Aquarius rising: independent, humanitarian and unconventional; thinks in systems.",
    "Pisces rising: compassionate, imaginative and spiritual; sensitive to surroundings.",
]

MOON_TRAITS = [
    "Moon in Aries: emotionally quick and spirited; reacts fast and recovers fast.",
    "Moon in Taurus (exalted): emotionally stable, contented and loyal.",
    "Moon in Gemini: a busy, talkative mind that needs variety and conversation.",
    "Moon in Cancer (own sign): deeply nurturing, receptive and family-oriented.",
    "Moon in Leo: warm, proud and expressive; needs appreciation to feel secure.",
    "Moon in Virgo: a careful, discerning mind that worries when things are untidy.",
    "Moon in Libra: seeks harmony and companionship; dislikes conflict.",
    "Moon in Scorpio (debilitated): intense, secretive feelings; transformation through crises.",
    "Moon in Sagittarius: idealistic and cheerful; emotional need for meaning and freedom.",
    "Moon in Capricorn: emotionally reserved and dutiful; security through achievement.",
    "Moon in Aquarius: detached, principled and friendly; feelings filtered through ideas.",
    "Moon in Pisces: empathetic, dreamy and devotional; absorbs others' moods.",
]

# Nakshatra: (deity, nature, keywords)
NAKSHATRA_TRAITS = [
    ("Ashwini Kumaras", "swift", "healing, speed, initiative"),
    ("Yama", "fierce", "restraint, endurance, responsibility"),
    ("Agni", "mixed", "sharpness, purification, determination"),
    ("Brahma", "fixed", "growth, beauty, creativity"),
    ("Soma", "soft", "searching, curiosity, gentleness"),
    ("Rudra", "sharp", "intensity, insight through storms"),
    ("Aditi", "movable", "renewal, generosity, return to the good"),
    ("Brihaspati", "swift", "nourishment, devotion, care"),
    ("Nagas", "sharp", "perception, strategy, hypnotic focus"),
    ("Pitris", "fierce", "lineage, authority, tradition"),
    ("Bhaga", "fierce", "pleasure, creativity, relaxation"),
    ("Aryaman", "fixed", "patronage, loyalty, contracts"),
    ("Savitar", "swift", "skill of the hands, resourcefulness, humour"),
    ("Tvashtar", "soft", "craft, design, brilliance"),
    ("Vayu", "movable", "independence, flexibility, trade"),
    ("Indra-Agni", "mixed", "purpose, ambition, single-minded goals"),
    ("Mitra", "soft", "friendship, devotion, organisation"),
    ("Indra", "sharp", "seniority, protection, responsibility"),
    ("Nirriti", "sharp", "getting to the root, research, upheaval"),
    ("Apas", "fierce", "invincibility, persuasion, purification"),
    ("Vishvedevas", "fixed", "lasting victory, ethics, leadership"),
    ("Vishnu", "movable", "listening, learning, connection"),
    ("Vasus", "movable", "wealth, rhythm, music"),
    ("Varuna", "movable", "healing, secrecy, independence"),
    ("Aja Ekapada", "fierce", "idealism, fervour, transformation"),
    ("Ahir Budhnya", "fixed", "depth, wisdom, restraint"),
    ("Pushan", "soft", "nurturing, safe journeys, completion"),
]
