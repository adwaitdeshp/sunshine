"""Translations for everything Sunshine shows in words.

The engine JSON stays in canonical English (it is data). Anything rendered as
text (prediction sentences, Jyotish terms, report labels) goes through:

    T("English template with {placeholders}", **params)   # a sentence
    term("Jupiter")                                        # a name or term
    ordinal(10)                                            # "10th" / "दशम"

The English template itself is the lookup key (gettext style), so the code
stays readable and a missing translation falls back to English instead of
breaking. Catalogs live in locales/<lang>.json:

    {"terms": {"Jupiter": "गुरु", ...}, "messages": {"English template": "अनुवाद", ...}}

The active language is a context variable set per request with use_lang().
Created by Adwait Deshpande.
"""
from __future__ import annotations

import json
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path

LOCALES = Path(__file__).parent / "locales"

# code -> (native name, English name, translation status)
# status "reviewed" = written with Jyotish terminology and checked;
# "machine" = machine-quality, needs a native speaker's review.
LANGUAGES: dict[str, tuple[str, str, str]] = {
    "en": ("English", "English", "reviewed"),
    "hi": ("हिन्दी", "Hindi", "reviewed"),
    "mr": ("मराठी", "Marathi", "reviewed"),
    "gu": ("ગુજરાતી", "Gujarati", "machine"),
    "bn": ("বাংলা", "Bengali", "machine"),
    "ta": ("தமிழ்", "Tamil", "machine"),
    "te": ("తెలుగు", "Telugu", "machine"),
    "kn": ("ಕನ್ನಡ", "Kannada", "machine"),
}

_lang: ContextVar[str] = ContextVar("sunshine_lang", default="en")
_recorder: ContextVar[dict | None] = ContextVar("sunshine_i18n_recorder", default=None)


def get_lang() -> str:
    return _lang.get()


@contextmanager
def use_lang(lang: str):
    token = _lang.set(lang if lang in LANGUAGES else "en")
    try:
        yield
    finally:
        _lang.reset(token)


@contextmanager
def record_missing():
    """Collects every message/term used while active (for tests and tools)."""
    rec = {"messages": set(), "terms": set()}
    token = _recorder.set(rec)
    try:
        yield rec
    finally:
        _recorder.reset(token)


@lru_cache(maxsize=None)
def catalog(lang: str) -> dict:
    p = LOCALES / f"{lang}.json"
    if lang == "en" or not p.exists():
        return {"terms": {}, "messages": {}}
    return json.loads(p.read_text(encoding="utf-8"))


def T(msg: str, /, **kw) -> str:
    """Translate a sentence template, then fill in its {placeholders}."""
    rec = _recorder.get()
    if rec is not None:
        rec["messages"].add(msg)
    lang = _lang.get()
    if lang != "en":
        msg = catalog(lang)["messages"].get(msg) or msg
    return msg.format(**kw) if kw else msg


def term(x: str) -> str:
    """Translate a single Jyotish term or name (planet, sign, nakshatra...)."""
    if not x:
        return x
    rec = _recorder.get()
    if rec is not None:
        rec["terms"].add(x)
    lang = _lang.get()
    if lang == "en":
        return x
    return catalog(lang)["terms"].get(x) or x


def terms(xs) -> list[str]:
    return [term(x) for x in xs]


# Sanskrit ordinals are the standard way to name bhavas in Hindi and Marathi
# Jyotish texts (दशम भाव / दशम स्थान) and do not change with grammatical case.
_SANSKRIT_ORD = ["", "प्रथम", "द्वितीय", "तृतीय", "चतुर्थ", "पंचम", "षष्ठ", "सप्तम",
                 "अष्टम", "नवम", "दशम", "एकादश", "द्वादश"]
# Gujarati, Bengali, Telugu and Kannada Jyotish texts use the same Sanskrit
# ordinals in their own script. Tamil writes "10ஆம்" (10th) instead.
_ORDINALS = {
    "hi": _SANSKRIT_ORD,
    "mr": _SANSKRIT_ORD,
    "gu": ["", "પ્રથમ", "દ્વિતીય", "તૃતીય", "ચતુર્થ", "પંચમ", "ષષ્ઠ", "સપ્તમ", "અષ્ટમ", "નવમ", "દશમ", "એકાદશ", "દ્વાદશ"],
    "bn": ["", "প্রথম", "দ্বিতীয়", "তৃতীয়", "চতুর্থ", "পঞ্চম", "ষষ্ঠ", "সপ্তম", "অষ্টম", "নবম", "দশম", "একাদশ", "দ্বাদশ"],
    "te": ["", "ప్రథమ", "ద్వితీయ", "తృతీయ", "చతుర్థ", "పంచమ", "షష్ఠ", "సప్తమ", "అష్టమ", "నవమ", "దశమ", "ఏకాదశ", "ద్వాదశ"],
    "kn": ["", "ಪ್ರಥಮ", "ದ್ವಿತೀಯ", "ತೃತೀಯ", "ಚತುರ್ಥ", "ಪಂಚಮ", "ಷಷ್ಠ", "ಸಪ್ತಮ", "ಅಷ್ಟಮ", "ನವಮ", "ದಶಮ", "ಏಕಾದಶ", "ದ್ವಾದಶ"],
    "ta": [""] + [f"{n}ஆம்" for n in range(1, 13)],
}


def ordinal(n: int) -> str:
    lang = _lang.get()
    table = _ORDINALS.get(lang)
    if table and 0 < n < len(table):
        return table[n]
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


_AND = {"en": " and ", "hi": " और ", "mr": " आणि ", "gu": " અને ", "bn": " ও ",
        "ta": " மற்றும் ", "te": " మరియు ", "kn": " ಮತ್ತು "}


def join_and(items: list[str]) -> str:
    """'a, b and c' in the active language."""
    items = list(items)
    conj = _AND.get(_lang.get(), " and ")
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + conj + items[-1]


def join_list(items) -> str:
    return ", ".join(items)


_MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August",
              "September", "October", "November", "December"]


def month_name(m: int) -> str:
    return term(_MONTHS_EN[m - 1])


def month_short(m: int) -> str:
    name = month_name(m)
    return name[:3] if _lang.get() == "en" else name


def language_list() -> list[dict]:
    return [{"code": c, "name": n, "english": e, "status": s} for c, (n, e, s) in LANGUAGES.items()]
