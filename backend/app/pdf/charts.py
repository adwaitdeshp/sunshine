"""North and South Indian chart SVGs for the PDF report.

A Python port of frontend/src/components/charts (same geometry), so the PDF
matches the website. Labels go through term() so they follow the language.
Created by Adwait Deshpande.
"""
from __future__ import annotations

from html import escape

from ..brand import APP_NAME, CREATOR
from ..engine.constants import RASHIS
from ..i18n import term


ABBR = {"Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me", "Jupiter": "Ju",
        "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke"}
COLOR = {"Sun": "#c2410c", "Moon": "#475569", "Mars": "#b91c1c", "Mercury": "#15803d", "Jupiter": "#a16207",
         "Venus": "#be185d", "Saturn": "#1e40af", "Rahu": "#4b5563", "Ketu": "#6b21a8"}


def _short_deg(dms: str) -> str:
    """7°44'34" -> 7°44'"""
    return dms.split("'")[0] + "'" if "'" in dms else dms


def _flags(g: dict) -> str:
    f = ""
    if g.get("retrograde") and g["graha"] not in ("Rahu", "Ketu"):
        f += term("R")
    if (g.get("combustion") or {}).get("is_combust"):
        f += term("c")
    return f


def d_model(title: str, chart: dict, grahas: list[dict], with_degree: bool) -> dict:
    by = {g["graha"]: g for g in grahas}
    return {
        "title": title,
        "signs": [h["sign_index"] for h in chart["houses"]],
        "bodies": [[{"name": n, "degree": _short_deg(by[n]["degree_dms"]) if with_degree else None,
                     "flags": _flags(by[n])} for n in h["grahas"]] for h in chart["houses"]],
        "asc": term("Asc"),
    }


def transit_model(k: dict, title: str) -> dict:
    moon = next(g for g in k["grahas"] if g["graha"] == "Moon")
    signs = [((moon["sign_index"] - 1 + h) % 12) + 1 for h in range(12)]
    bodies: list[list[dict]] = [[] for _ in range(12)]
    for t in k["transits"]["positions"]:
        bodies[t["house_from_moon"] - 1].append({
            "name": t["graha"], "degree": _short_deg(t["degree_dms"]),
            "flags": term("R") if t["retrograde"] and t["graha"] not in ("Rahu", "Ketu") else ""})
    return {"title": title, "signs": signs, "bodies": bodies, "asc": term("Moon")}


# Text is laid out as HTML on top of a lines-only SVG: WeasyPrint shapes HTML
# text with HarfBuzz (correct Devanagari and other Indic conjuncts and matras)
# but not SVG text. Coordinates stay in the 408 x 422 chart space.
VB_X, VB_Y, VB_W, VB_H = -4, -4, 408, 422
UNIT_PT = 0.57  # one chart unit in points at the report's 82 mm chart width


class Canvas:
    def __init__(self):
        self.shapes: list[str] = []
        self.texts: list[str] = []

    def text(self, x: float, y: float, html: str, size: float, color: str, anchor: str = "middle",
             weight: int = 400) -> None:
        left = (x - VB_X) / VB_W * 100
        top = (y - VB_Y) / VB_H * 100
        tx = {"middle": "-50%", "end": "-100%", "start": "0"}[anchor]
        self.texts.append(f"<span class='kt' style='left:{left:.2f}%;top:{top:.2f}%;font-size:{size * UNIT_PT:.2f}pt;"
                          f"color:{color};font-weight:{weight};transform:translate({tx},-50%)'>{html}</span>")

    def html(self) -> str:
        svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='{VB_X} {VB_Y} {VB_W} {VB_H}'>"
               + "".join(self.shapes) + "</svg>")
        return f"<div class='kchart'>{svg}{''.join(self.texts)}</div>"


def _labels(cv: Canvas, bodies: list[dict], cx: float, cy: float, max_per_col: int, size: float) -> None:
    if not bodies:
        return
    cols = -(-len(bodies) // max_per_col)
    per_col = -(-len(bodies) // cols)
    col_w = size * 4.2 if any(b["degree"] for b in bodies) else size * 2.4
    line_h = size + 3
    for i, b in enumerate(bodies):
        col, row = divmod(i, per_col)
        rows_in_col = min(per_col, len(bodies) - col * per_col)
        x = cx + (col - (cols - 1) / 2) * col_w
        y = cy + (row - (rows_in_col - 1) / 2) * line_h
        flag = f"<sup>{escape(b['flags'])}</sup>" if b["flags"] else ""
        deg = f"<small>{escape(b['degree'])}</small>" if b["degree"] else ""
        cv.text(x, y, f"{escape(term(ABBR[b['name']]))}{flag}{deg}", size, COLOR[b["name"]], weight=700)


P = {"TL": (0, 0), "T": (200, 0), "TR": (400, 0), "R": (400, 200), "BR": (400, 400), "B": (200, 400),
     "BL": (0, 400), "L": (0, 200), "C": (200, 200), "a": (100, 100), "b": (300, 100), "c": (300, 300), "d": (100, 300)}
HOUSES = [
    (["T", "b", "C", "a"], (200, 92), (200, 178), 5), (["TL", "T", "a"], (100, 38), (100, 82), 2),
    (["TL", "a", "L"], (42, 100), (88, 100), 6), (["L", "a", "C", "d"], (100, 200), (180, 200), 5),
    (["L", "d", "BL"], (42, 300), (88, 300), 6), (["BL", "d", "B"], (100, 362), (100, 318), 2),
    (["B", "d", "C", "c"], (200, 300), (200, 222), 5), (["B", "c", "BR"], (300, 362), (300, 318), 2),
    (["BR", "c", "R"], (358, 300), (312, 300), 6), (["R", "c", "C", "b"], (300, 200), (220, 200), 5),
    (["R", "b", "TR"], (358, 100), (312, 100), 6), (["TR", "b", "T"], (300, 38), (300, 82), 2),
]
FRAME = "<rect x='0' y='0' width='400' height='400' fill='#fffbeb' stroke='#92400e' stroke-width='2'/>"


def _credit(cv: Canvas) -> None:
    cv.text(400, 412, f"{APP_NAME} \u00b7 by {CREATOR}", 9, "#a8a29e", anchor="end")


def north(m: dict) -> str:
    cv = Canvas()
    cv.shapes.append(FRAME)
    for i, (poly, _, _, _) in enumerate(HOUSES):
        pts = " ".join(f"{P[k][0]},{P[k][1]}" for k in poly)
        cv.shapes.append(f"<polygon points='{pts}' fill='{'#fef3c7' if i == 0 else 'none'}' stroke='#92400e' stroke-width='1.5'/>")
    for i, (_, lab, sg, per) in enumerate(HOUSES):
        cv.text(sg[0], sg[1], str(m["signs"][i]), 12, "#a16207", weight=700)
        b = m["bodies"][i]
        _labels(cv, b, lab[0], lab[1], per, 11 if len(b) > 4 else 13)
    cv.text(200, 140, escape(m["asc"]), 10, "#b45309")
    _credit(cv)
    return cv.html()


SIGN_CELL = [(1, 0), (2, 0), (3, 0), (3, 1), (3, 2), (3, 3), (2, 3), (1, 3), (0, 3), (0, 2), (0, 1), (0, 0)]


def south(m: dict) -> str:
    lagna0 = m["signs"][0] - 1
    by_sign: list[list[dict]] = [[] for _ in range(12)]
    for h, s in enumerate(m["signs"]):
        by_sign[s - 1] = m["bodies"][h]
    cv = Canvas()
    cv.shapes.append(FRAME)
    for s, (c, r) in enumerate(SIGN_CELL):
        x, y = c * 100, r * 100
        house = (s - lagna0) % 12 + 1
        is_lagna = s == lagna0
        name = term(RASHIS[s].split("(")[-1].rstrip(")"))
        cv.shapes.append(f"<rect x='{x}' y='{y}' width='100' height='100' fill='{'#fef3c7' if is_lagna else 'none'}' "
                         f"stroke='#92400e' stroke-width='1.5'/>")
        if is_lagna:
            cv.shapes.append(f"<line x1='{x}' y1='{y + 22}' x2='{x + 22}' y2='{y}' stroke='#b45309' stroke-width='1.5'/>")
            cv.text(x + 26, y + 10, escape(m["asc"]), 10, "#b45309", anchor="start", weight=700)
        cv.text(x + 94, y + 11, escape(name), 10, "#a16207", anchor="end")
        cv.text(x + 94, y + 91, str(house), 9, "#a8a29e", anchor="end")
        b = by_sign[s]
        _labels(cv, b, x + 46, y + 54, 5, 11 if len(b) > 4 else 13)
    cv.shapes.append("<rect x='100' y='100' width='200' height='200' fill='#fff7ed' stroke='#92400e' stroke-width='1.5'/>")
    cv.text(200, 200, escape(m["title"]), 16, "#78350f", weight=700)
    _credit(cv)
    return cv.html()


def chart_svg(model: dict, style: str) -> str:
    """HTML block (SVG lines + positioned text) for one chart."""
    return south(model) if style == "south" else north(model)
