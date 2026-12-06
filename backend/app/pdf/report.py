"""Full Kundli report as a PDF, in the active language.

Builds a self-contained HTML document from the engine JSON, the rule-based
interpretation and the monthly predictions, then renders it with WeasyPrint
using the bundled Noto Sans fonts (Latin + Indic scripts), so Hindi, Marathi
and other Indic text is shaped correctly on any server. Every page carries a
"Created by Adwait Deshpande" watermark and a footer credit.

Nothing here computes astrology: it only lays out what the engine returned.
Created by Adwait Deshpande.
"""
from __future__ import annotations

from datetime import datetime
from html import escape
from pathlib import Path

from ..brand import APP_NAME, COPYRIGHT, CREATOR, SOURCE_URL
from ..engine.constants import RASHIS
from ..i18n import T, get_lang, month_name, ordinal, term
from .charts import chart_svg, d_model, transit_model

FONTS = Path(__file__).parent / "fonts"
SCRIPTS = ["latin", "devanagari", "gujarati", "bengali", "tamil", "telugu", "kannada"]
FAMILY = ", ".join(f"'Noto {s}'" for s in SCRIPTS)
HTML_LANG = {c: c for c in ("en", "hi", "mr", "gu", "bn", "ta", "te", "kn")}


class PdfUnavailable(RuntimeError):
    """WeasyPrint (or its system libraries) is not installed on this machine."""


def _e(x) -> str:
    return escape(str(x)) if x is not None else ""


def _sign(full: str) -> str:
    """'Vrishabha (Taurus)' -> 'Vrishabha (Taurus)' in English, 'वृषभ' otherwise."""
    return term(full)


def _sign_short(idx1: int) -> str:
    return term(RASHIS[idx1 - 1].split("(")[-1].rstrip(")"))


def _dt(iso: str | None) -> str:
    if not iso:
        return ""
    d, t = iso.split("T")
    y, m, day = d.split("-")
    return f"{day}/{m}/{y} {t[:8]}"


def _date(iso: str | None) -> str:
    if not iso:
        return ""
    y, m, d = iso.split("T")[0].split("-")
    return f"{d}/{m}/{y}"


def _time(iso: str | None) -> str:
    return iso.split("T")[1][:8] if iso else ""


def _rows(pairs) -> str:
    return "".join(f"<tr><th>{_e(a)}</th><td>{b}</td></tr>" for a, b in pairs)


def _yes_no(v: bool) -> str:
    return T("Yes") if v else T("No")


def _tone_cls(tone: str) -> str:
    return {"positive": "pos", "challenging": "neg"}.get(tone, "neu")


def _css() -> str:
    faces = []
    for s in SCRIPTS:
        for w in (400, 700):
            f = FONTS / f"NotoSans-{s}-{w}.woff"
            faces.append(f"@font-face{{font-family:'Noto {s}';font-weight:{w};src:url('{f.as_uri()}') format('woff')}}")
    return "\n".join(faces) + f"""
@page {{
  size: A4; margin: 16mm 14mm 18mm 14mm;
  @bottom-left {{ content: "{APP_NAME} · Created by {CREATOR}"; font-family: {FAMILY}; font-size: 8pt; color: #92400e; }}
  @bottom-right {{ content: counter(page) " / " counter(pages); font-family: {FAMILY}; font-size: 8pt; color: #78716c; }}
}}
html {{ font-family: {FAMILY}; font-size: 9.5pt; color: #1c1917; line-height: 1.4; }}
body {{ margin: 0; }}
.watermark {{ position: fixed; top: 105mm; left: -20mm; width: 220mm; text-align: center; transform: rotate(-35deg);
  font-size: 40pt; font-weight: 700; color: rgba(180, 83, 9, 0.10); letter-spacing: 2pt; z-index: 10; }}
.watermark small {{ display: block; font-size: 16pt; letter-spacing: 1pt; }}
h1 {{ font-size: 20pt; color: #78350f; margin: 0; }}
h2 {{ font-size: 13pt; color: #78350f; border-bottom: 1.2pt solid #fcd34d; padding-bottom: 2pt; margin: 14pt 0 6pt; }}
h3 {{ font-size: 10.5pt; color: #92400e; margin: 9pt 0 3pt; }}
.credit {{ color: #b45309; font-weight: 700; margin: 2pt 0 0; }}
.muted {{ color: #78716c; font-size: 8pt; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ text-align: left; padding: 2.5pt 4pt; border-bottom: 0.5pt solid #fde68a; vertical-align: top; }}
thead th {{ background: #fffbeb; color: #78716c; font-size: 8pt; }}
table.kv th {{ width: 34%; color: #78716c; font-weight: 400; }}
.grid2 {{ display: flex; gap: 8mm; }}
.grid2 > div {{ flex: 1; }}
.chart {{ text-align: center; }}
.kchart {{ position: relative; width: 82mm; height: 84.85mm; margin: 0 auto; line-height: 1; }}
.kchart svg {{ position: absolute; left: 0; top: 0; width: 82mm; height: 84.85mm; }}
.kt {{ position: absolute; white-space: nowrap; }}
.kt sup {{ font-size: 70%; vertical-align: 35%; }}
.kt small {{ font-size: 72%; font-weight: 400; color: #57534e; margin-left: 1pt; }}
.chart .cap {{ font-weight: 700; color: #78350f; margin-bottom: 2pt; }}
.factor {{ margin: 2pt 0 2pt 0; padding-left: 6pt; border-left: 2pt solid #e7e5e4; }}
.factor.pos {{ border-color: #10b981; }} .factor.neg {{ border-color: #f97316; }}
.factor .basis {{ color: #78716c; font-size: 7.5pt; }}
.summary {{ font-weight: 700; margin: 2pt 0 4pt; }}
.badge {{ display: inline-block; padding: 0 4pt; border-radius: 3pt; background: #fef3c7; color: #78350f; font-size: 8pt; }}
.month {{ break-inside: avoid; margin-bottom: 8pt; }}
.active td {{ background: #fff7ed; font-weight: 700; }}
.cover {{ border: 1pt solid #fcd34d; border-radius: 6pt; padding: 8pt 10pt; background: #fffbeb; }}
.pb {{ break-before: page; }}
.nobreak {{ break-inside: avoid; }}
"""


def _birth(k: dict) -> str:
    b, m = k["birth"], k["meta"]
    off = b["utc_offset_hours"]
    pairs = [
        (T("Date and time of birth"), f"{_e(_dt(b['local_time']))} (UTC{'+' if off >= 0 else ''}{off})"),
        (T("Place of birth"), _e(b["place"]["name"])),
        (T("Latitude / longitude"), f"{b['place']['latitude']:.4f}, {b['place']['longitude']:.4f}"),
        (T("Time zone"), _e(b["place"]["timezone"])),
        (T("Ayanamsa"), f"{_e(term(m['ayanamsa']))} {_e(m['ayanamsa_dms'])}"),
        (T("Rahu/Ketu"), _e(term(m["node_type"]))),
        (T("Lagna"), f"{_e(_sign(k['lagna']['sign']))} {_e(k['lagna']['degree_dms'])}"),
    ]
    return f"<table class='kv'>{_rows(pairs)}</table>"


def _panchang(k: dict) -> str:
    p = k["panchang"]
    v = p["vara"]
    vara = _e(term(v["vara"]))
    if v["birth_before_civil_midnight_rollover"]:
        vara += f" <span class='muted'>({_e(T('before sunrise; civil day {day}', day=term(v['civil_weekday'].split(' ')[0])))})</span>"
    pairs = [
        (T("Vara"), vara),
        (T("Tithi"), f"{_e(term(p['tithi']['paksha']))} {_e(term(p['tithi']['name']))} ({p['tithi']['index']})"),
        (T("Nakshatra"), _e(T("{nak} pada {pada} (lord {lord})", nak=term(p["nakshatra"]["name"]),
                              pada=p["nakshatra"]["pada"], lord=term(p["nakshatra"]["lord"])))),
        (T("Yoga"), _e(term(p["yoga"]["name"]))),
        (T("Karana"), _e(term(p["karana"]["name"]))),
        (T("Sunrise / Sunset"), f"{_time(v['sunrise'])} / {_time(v['sunset'])}"),
    ]
    return f"<table class='kv'>{_rows(pairs)}</table>"


def _avakhada(k: dict) -> str:
    a = k["avakhada"]
    paksha, _, tname = a["janma_tithi"].partition(" ")
    pairs = [
        (T("Janma Rashi"), f"{_e(_sign(a['janma_rashi']))} · {_e(T('lord'))} {_e(term(a['rashi_lord']))}"),
        (T("Janma Nakshatra"), _e(T("{nak} pada {pada} (lord {lord})", nak=term(a["janma_nakshatra"]),
                                    pada=a["nakshatra_pada"], lord=term(a["nakshatra_lord"])))),
        (T("Janma Tithi"), f"{_e(term(paksha))} {_e(term(tname))}"),
        (T("Varna"), _e(term(a["varna"]))), (T("Vashya"), _e(term(a["vashya"]))),
        (T("Yoni"), _e(term(a["yoni"]))), (T("Gana"), _e(term(a["gana"]))),
        (T("Nadi"), _e(term(a["nadi"]))), (T("Tatva"), _e(term(a["tatva"]))), (T("Paya"), _e(term(a["paya"]))),
    ]
    return f"<table class='kv'>{_rows(pairs)}</table>"


def _planets(k: dict) -> str:
    head = "".join(f"<th>{_e(h)}</th>" for h in (T("Graha"), T("Rashi"), T("Degree"), T("House"), T("Nakshatra"),
                                                  T("Pada"), T("Navamsa"), T("Vakri"), T("Asta")))
    lg = k["lagna"]
    rows = [f"<tr><td><b>{_e(term('Lagna'))}</b></td><td>{_e(_sign(lg['sign']))}</td><td>{_e(lg['degree_dms'])}</td>"
            f"<td>1</td><td>{_e(term(lg['nakshatra']['name']))}</td><td>{lg['nakshatra']['pada']}</td>"
            f"<td>{_e(_sign(lg['navamsa_sign']))}</td><td>–</td><td>–</td></tr>"]
    for g in k["grahas"]:
        node = g["graha"] in ("Rahu", "Ketu")
        comb = g.get("combustion")
        rows.append(
            f"<tr><td><b>{_e(term(g['graha']))}</b></td><td>{_e(_sign(g['sign']))}</td><td>{_e(g['degree_dms'])}</td>"
            f"<td>{g['house']}</td><td>{_e(term(g['nakshatra']['name']))} <span class='muted'>({_e(term(g['nakshatra']['lord']))})</span></td>"
            f"<td>{g['nakshatra']['pada']}</td><td>{_e(_sign(g['navamsa']['sign']))}</td>"
            f"<td>{'–' if node else _yes_no(g['retrograde'])}</td>"
            f"<td>{'–' if not comb else _yes_no(comb['is_combust'])}</td></tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>"


def _dasha(k: dict) -> str:
    d = k["dasha"]
    bal = d["balance_at_birth"]
    out = [f"<p class='muted'>{_e(T('Balance at birth: {lord} {ymd}', lord=term(bal['lord']), ymd=bal['ymd']))}</p>"]
    head = f"<tr><th>{_e(T('Mahadasha'))}</th><th>{_e(T('Start'))}</th><th>{_e(T('End'))}</th></tr>"
    rows = []
    cur_md = None
    for md in d["mahadashas"]:
        cls = " class='active'" if md.get("active") else ""
        if md.get("active"):
            cur_md = md
        rows.append(f"<tr{cls}><td>{_e(term(md['lord']))}</td><td>{_date(md['start'])}</td><td>{_date(md['end'])}</td></tr>")
    out.append(f"<table><thead>{head}</thead><tbody>{''.join(rows)}</tbody></table>")
    if cur_md:
        out.append(f"<h3>{_e(T('Antardashas of the current {lord} Mahadasha', lord=term(cur_md['lord'])))}</h3>")
        head = f"<tr><th>{_e(T('Antardasha'))}</th><th>{_e(T('Start'))}</th><th>{_e(T('End'))}</th></tr>"
        rows = []
        for ad in cur_md["antardashas"]:
            cls = " class='active'" if ad.get("active") else ""
            rows.append(f"<tr{cls}><td>{_e(term(cur_md['lord']))} / {_e(term(ad['lord']))}</td>"
                        f"<td>{_date(ad['start'])}</td><td>{_date(ad['end'])}</td></tr>")
        out.append(f"<table><thead>{head}</thead><tbody>{''.join(rows)}</tbody></table>")
    cur = d["current"]
    now = " / ".join(term(cur[x]["lord"]) for x in ("mahadasha", "antardasha", "pratyantardasha") if x in cur)
    if now:
        out.insert(0, f"<p class='summary'>{_e(T('Running now: {periods}', periods=now))}</p>")
    return "".join(out)


def _transits(k: dict) -> str:
    tr = k["transits"]
    ss = tr["sade_sati"]
    head = "".join(f"<th>{_e(h)}</th>" for h in (T("Graha"), T("Rashi"), T("Degree"), T("From Moon"),
                                                  T("From Lagna"), T("Vakri")))
    rows = []
    for t in tr["positions"]:
        node = t["graha"] in ("Rahu", "Ketu")
        rows.append(f"<tr><td>{_e(term(t['graha']))}</td><td>{_e(_sign(t['sign']))}</td><td>{_e(t['degree_dms'])}</td>"
                    f"<td>{t['house_from_moon']}</td><td>{t['house_from_lagna']}</td>"
                    f"<td>{'–' if node else _yes_no(t['retrograde'])}</td></tr>")
    sade = (T("Sade Sati: {phase}", phase=term(ss["phase"])) if ss["active"] else T("No Sade Sati"))
    return (f"<p><span class='badge'>{_e(sade)}</span> <span class='muted'>"
            f"{_e(T('as of {when}', when=_dt(tr['as_of_local'])))}</span></p>"
            f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>")


def _factor(f: dict) -> str:
    return (f"<div class='factor {_tone_cls(f['tone'])}'>{_e(f['text'])}"
            f"<div class='basis'>{_e(f['basis'])}</div></div>")


def _predictions(interp: dict) -> str:
    out = []
    for s in interp["sections"]:
        rating = f" <span class='badge'>{_e(term(s['rating']))}</span>" if s.get("rating") else ""
        out.append(f"<div><h3>{_e(s['title'])}{rating}</h3><p class='summary'>{_e(s['summary'])}</p>"
                   + "".join(_factor(f) for f in s["factors"]) + "</div>")
    if interp["yogas"]:
        out.append(f"<h3>{_e(T('Yogas'))}</h3>")
        out += [f"<div class='factor {_tone_cls(y['tone'])}'><b>{_e(y['name'])}</b>: {_e(y['text'])}"
                f"<div class='basis'>{_e(y['basis'])}</div></div>" for y in interp["yogas"]]
    mg = interp["manglik"]
    present = mg["from_lagna"] or mg["from_moon"]
    mtxt = (T("Mangal dosha: not present") if not present else
            T("Mangal dosha: present, cancelled by Mars's dignity") if mg["mitigated_by_dignity"] else
            T("Mangal dosha: present"))
    out.append(f"<p><span class='badge'>{_e(mtxt)}</span> <span class='muted'>{_e(mg['basis'])}</span></p>")
    return "".join(out)


AREA_ORDER = ("career", "finance", "relationships", "health")


def _monthly(monthly: dict) -> str:
    out = [f"<p class='muted'>{_e(monthly['method'])}</p>"]
    for m in monthly["months"]:
        y, mo = map(int, m["month"].split("-"))
        areas = "".join(
            f"<tr><th>{_e(m['areas'][a]['title'])}</th><td><span class='badge'>{_e(term(m['areas'][a]['rating']))}</span> "
            f"{_e(m['areas'][a]['summary'])}</td></tr>" for a in AREA_ORDER)
        dates = "".join(f"<li>{_date(d['at'])}: {_e(d['text'])}</li>" for d in m["key_dates"][:8])
        rem = "".join(f"<li>{_e(term(r['graha']))}: {_e(r['text'])} <span class='muted'>({_e(r['why'])})</span></li>"
                      for r in m["remedies"])
        out.append(
            f"<div class='month'><h3>{_e(month_name(mo))} {y} <span class='badge'>{_e(term(m['rating']))}</span></h3>"
            f"<p>{_e(m['summary'])}</p><table class='kv'>{areas}</table>"
            + (f"<p class='muted'><b>{_e(T('Key dates'))}</b></p><ul class='muted'>{dates}</ul>" if dates else "")
            + (f"<p class='muted'><b>{_e(T('Remedies (upaya)'))}</b></p><ul>{rem}</ul>" if rem else "")
            + "</div>")
    return "".join(out)


def report_html(k: dict, interp: dict, monthly: dict, style: str = "north") -> str:
    lang = get_lang()
    d1 = chart_svg(d_model(T("D1 Rashi"), k["charts"]["D1"], k["grahas"], True), style)
    d9 = chart_svg(d_model(T("D9 Navamsa"), k["charts"]["D9"], k["grahas"], False), style)
    gochar = chart_svg(transit_model(k, T("Gochar")), style)
    created = datetime.now().strftime("%d/%m/%Y")
    lagna = _sign(k["lagna"]["sign"])
    body = f"""
<div class="watermark">Created by {CREATOR}<small>{APP_NAME}</small></div>
<header>
  <h1>{_e(T("Vedic birth chart (Kundli)"))}</h1>
  <p class="credit">{APP_NAME} · Created by {CREATOR}</p>
  <p class="muted">{_e(T("Swiss Ephemeris, sidereal Lahiri ayanamsa, whole sign houses. Report generated on {date}.", date=created))}</p>
</header>
<div class="grid2 nobreak">
  <div><h2>{_e(T("Birth details"))}</h2>{_birth(k)}</div>
  <div><h2>{_e(T("Panchang at birth"))}</h2>{_panchang(k)}</div>
</div>
<div class="grid2 nobreak">
  <div class="chart"><h2>{_e(T("D1 Rashi"))} · {_e(T("{sign} Lagna", sign=lagna))}</h2>{d1}</div>
  <div class="chart"><h2>{_e(T("D9 Navamsa"))} · {_e(T("{sign} Lagna", sign=_sign(k["charts"]["D9"]["lagna_sign"])))}</h2>{d9}</div>
</div>
<p class="muted">{_e(T("North Indian charts show rashi numbers (1 = Mesha). Marks: R = vakri (retrograde), c = asta (combust)."))}</p>
<h2>{_e(T("Planetary positions (D1)"))}</h2>{_planets(k)}
<div class="nobreak"><h2>{_e(T("Avakhada Chakra"))}</h2>{_avakhada(k)}</div>
<div class="pb"></div>
<h2>{_e(T("Vimshottari Dasha"))}</h2>{_dasha(k)}
<div class="nobreak"><h2>{_e(T("Gochar (transits) from Chandra Lagna"))} · {_e(_sign(k["transits"]["chandra_lagna"]))}</h2>
<div class="grid2"><div class="chart">{gochar}</div><div>{_transits(k)}</div></div></div>
<div class="pb"></div>
<h2>{_e(T("Predictions (Parashari rules)"))}</h2>{_predictions(interp)}
<div class="pb"></div>
<h2>{_e(T("Monthly predictions (next 12 months)"))}</h2>{_monthly(monthly)}
<h2>{_e(T("About this report"))}</h2>
<p>{_e(interp["disclaimer"])}</p>
<p class="credit">{APP_NAME} · Created by {CREATOR}</p>
<p class="muted">{_e(COPYRIGHT)} {_e(T("Source code"))}: {_e(SOURCE_URL)}</p>
"""
    return (f"<!DOCTYPE html><html lang='{HTML_LANG.get(lang, 'en')}'><head><meta charset='utf-8'>"
            f"<title>{APP_NAME} · Created by {CREATOR}</title><meta name='author' content='{CREATOR}'>"
            f"<style>{_css()}</style></head><body>{body}</body></html>")


def _fonts_only_fetcher():
    """Only the bundled font files may be loaded: no network, no other files."""
    prefix = FONTS.as_uri() + "/"

    def allowed(url: str) -> None:
        if not url.startswith(prefix) or ".." in url:
            raise ValueError(f"blocked resource: {url}")

    try:  # WeasyPrint >= 68
        from weasyprint.urls import URLFetcher

        class FontsOnly(URLFetcher):
            def fetch(self, url, headers=None):
                allowed(url)
                return super().fetch(url, headers)

        return FontsOnly(allowed_protocols={"file"})
    except ImportError:  # older WeasyPrint: function-style fetcher
        from weasyprint import default_url_fetcher

        def fetch(url, *args, **kwargs):
            allowed(url)
            return default_url_fetcher(url, *args, **kwargs)
        return fetch


def render_pdf(k: dict, interp: dict, monthly: dict, style: str = "north") -> bytes:
    try:
        from weasyprint import HTML
    except (ImportError, OSError) as e:  # OSError: pango/cairo system libraries missing
        raise PdfUnavailable(str(e)) from e
    html = report_html(k, interp, monthly, style)
    return HTML(string=html, url_fetcher=_fonts_only_fetcher()).write_pdf()
