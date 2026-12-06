"""List every string that needs a translation.

Run `python -m app.i18n.extract hi` (from backend/) to print what the Hindi
catalog is missing. tests/test_i18n.py uses the same lists so a new English
sentence without a translation fails the tests instead of silently showing
English inside a Hindi report.
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
SOURCES = ["interpret/rules.py", "interpret/areas.py", "interpret/monthly.py", "pdf/report.py"]


def _literal_strings(node) -> list[str]:
    """String constants that a T() first argument can evaluate to."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, ast.IfExp):
        return _literal_strings(node.body) + _literal_strings(node.orelse)
    if isinstance(node, ast.BoolOp):
        return [s for v in node.values for s in _literal_strings(v)]
    return []


def code_messages() -> set[str]:
    out: set[str] = set()
    for rel in SOURCES:
        p = APP / rel
        if not p.exists():
            continue
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "T" and n.args:
                out.update(_literal_strings(n.args[0]))
            # msg = "a" if x else "b"  ->  T(msg, ...) : collect assignments to names used as templates
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and getattr(n.targets[0], "id", "") in {"msg", "jmsg", "tail"}:
                out.update(_literal_strings(n.value))
    return out


def table_messages() -> set[str]:
    from ..interpret import areas, monthly, tables
    out: set[str] = set()
    out.update(tables.HOUSE_TOPICS.values())
    out.update(v.split(",")[0] for v in tables.HOUSE_TOPICS.values())
    out.update(tables.KARAKAS.values())
    out.update(tables.LAGNA_TRAITS)
    out.update(tables.MOON_TRAITS)
    out.update(kw for _, _, kw in tables.NAKSHATRA_TRAITS)
    for a in areas.AREAS.values():
        out.add(a["title"])
        out.update(a["houses"].values())
        out.update(a["karakas"].values())
    for d in areas.OCCUPANT.values():
        out.update(d.values())
    for d in (areas.TRANSIT_GOOD, areas.TRANSIT_BAD, areas.TRANSIT_GOOD_ING, areas.TRANSIT_BAD_ING, areas.UPAYA,
              areas.LORD_LINE, monthly.MONTH_ADVICE, monthly.TRANSIT_OVER):
        out.update(d.values())
    for d in (*areas.PROMISE_LEAD.values(), *monthly.MONTH_LEAD.values()):
        out.update(d.values())
    for pair in monthly.DASHA_VERDICT.values():
        out.update(pair)
    return out


def all_messages() -> set[str]:
    return {m for m in code_messages() | table_messages() if m.strip()}


def all_terms() -> set[str]:
    from ..engine import avakhada as av
    from ..engine import constants as C
    from ..engine.panchang import karana_name
    from ..interpret import tables
    out: set[str] = set(C.GRAHAS) | set(C.RASHIS) | set(C.NAKSHATRAS) | set(C.TITHIS) | set(C.YOGAS) | set(C.VARAS)
    out |= {r.split("(")[-1].rstrip(")") for r in C.RASHIS}
    out |= {v.split(" (")[0] for v in C.VARAS} | {v.split("(")[-1].rstrip(")") for v in C.VARAS}
    out |= {"Purnima", "Amavasya", "Shukla", "Krishna", "Lagna", "Ascendant"}
    out |= {karana_name(i) for i in range(60)}
    out |= set(av.VARNA) | set(av.TATVA) | set(av.YONI) | set(av.GANA) | set(av.NADI_CYCLE) | set(av.PAYA.values())
    out |= {x for v in av.VASHYA for x in (v if isinstance(v, tuple) else (v,))}
    out |= {d for d, _, _ in []}
    out |= {deity for deity, _, _ in tables.NAKSHATRA_TRAITS} | {nat for _, nat, _ in tables.NAKSHATRA_TRAITS}
    dign = ["exalted", "debilitated", "moolatrikona", "own sign", "friend's sign", "enemy's sign", "neutral sign"]
    out |= set(dign) | {f"{d} in D9" for d in ("exalted", "own sign", "moolatrikona")} | {"debilitated in D9"}
    out |= {"strong", "good", "moderate", "weak", "above average", "average",
            "kendra/trikona placement", "dusthana placement", "combust", "retrograde",
            "retrograde (cheshta strength)", "vargottama", "conjunction", "sign exchange", "mutual aspect",
            "Mahadasha", "Antardasha", "Pratyantardasha",
            "Excellent", "Good", "Mixed", "Testing", "Difficult",
            "supportive", "mixed", "challenging", "positive", "neutral", "favourable", "demanding",
            "rising", "peak", "setting", "Sade Sati", "Kantaka Shani", "Ashtama Shani",
            "Rising (1st phase)", "Peak (2nd phase)", "Setting (3rd phase)",
            "transits", "aspects", "direct",
            "January", "February", "March", "April", "May", "June", "July", "August",
            "September", "October", "November", "December",
            "Gajakesari Yoga", "Budhaditya Yoga", "Chandra-Mangala Yoga", "Yogakaraka", "Raja Yoga", "Dhana Yoga",
            "Parivartana Yoga", "Neecha Bhanga Raja Yoga", "Kemadruma Yoga"}
    out |= {f"{n} Yoga (Pancha Mahapurusha)" for n in ("Ruchaka", "Bhadra", "Hamsa", "Malavya", "Shasha")}
    out |= {f"{n} Yoga (Viparita Raja)" for n in ("Harsha", "Sarala", "Vimala")}
    out |= {"True Node", "Mean Node", "Lahiri", "Lahiri (Chitrapaksha)"}
    out |= {"Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "Ra", "Ke", "Asc", "R", "c"}  # chart labels
    return out


def missing(lang: str) -> dict[str, list[str]]:
    from . import LOCALES
    p = LOCALES / f"{lang}.json"
    cat = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"terms": {}, "messages": {}}
    return {"messages": sorted(m for m in all_messages() if not cat["messages"].get(m)),
            "terms": sorted(t for t in all_terms() if not cat["terms"].get(t))}


if __name__ == "__main__":
    lang = sys.argv[1] if len(sys.argv) > 1 else "hi"
    print(json.dumps(missing(lang), ensure_ascii=False, indent=1))
