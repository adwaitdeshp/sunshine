#!/usr/bin/env python3
"""Math verification CLI. Prints the values to cross-check on Drik Panchang.

Examples
  python scripts/verify_chart.py                                   # default sample
  python scripts/verify_chart.py --date 15/08/1947 --time 00:00:00 --place "New Delhi"
  python scripts/verify_chart.py --date 21/03/1990 --time "07:45:00 PM" --lat 19.076 --lon 72.8777
  python scripts/verify_chart.py ... --json out.json               # dump full JSON
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.engine import compute_kundli, place_from_coords, resolve_place  # noqa: E402

DEFAULT = {"date": "15/08/1947", "time": "00:00:00", "place": "New Delhi"}


def parse_time(s: str) -> tuple[int, int, int]:
    s = s.strip().upper()
    for fmt in ("%H:%M:%S", "%H:%M", "%I:%M:%S %p", "%I:%M %p", "%I:%M:%S%p", "%I:%M%p"):
        try:
            t = datetime.strptime(s, fmt)
            return t.hour, t.minute, t.second
        except ValueError:
            continue
    raise SystemExit(f"Unrecognised time: {s!r} (use HH:MM:SS or HH:MM:SS AM/PM)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--date", default=DEFAULT["date"], help="DD/MM/YYYY")
    ap.add_argument("--time", default=DEFAULT["time"], help="HH:MM:SS (24h) or HH:MM:SS AM/PM")
    ap.add_argument("--place", default=DEFAULT["place"])
    ap.add_argument("--lat", type=float)
    ap.add_argument("--lon", type=float)
    ap.add_argument("--offline", action="store_true", help="skip Nominatim, use bundled GeoNames")
    ap.add_argument("--node", choices=["true", "mean"], default="true")
    ap.add_argument("--sunrise", choices=["drik", "hindu"], default="drik")
    ap.add_argument("--json", metavar="PATH", help="write the full JSON output here")
    a = ap.parse_args()

    d, m, y = (int(x) for x in a.date.split("/"))
    hh, mm, ss = parse_time(a.time)
    local = datetime(y, m, d, hh, mm, ss)
    place = (place_from_coords(a.lat, a.lon, a.place) if a.lat is not None and a.lon is not None
             else resolve_place(a.place, prefer_online=not a.offline))

    k = compute_kundli(local, place, node=a.node, sunrise_mode=a.sunrise)
    b, p, lg = k["birth"], k["panchang"], k["lagna"]
    moon = next(g for g in k["grahas"] if g["graha"] == "Moon")
    cur = k["dasha"]["current"]

    line = "─" * 72
    print(line)
    print(f" Birth   : {b['local_time']}  (UTC {b['utc_time']}, offset {b['utc_offset_hours']:+g}h)")
    print(f" Place   : {b['place']['name']}  [{b['place']['source']}]")
    print(f"           lat {b['place']['latitude']:.4f}, lon {b['place']['longitude']:.4f}, tz {b['place']['timezone']}")
    print(f" JD (UT) : {b['julian_day_ut']}   Ayanamsa (Lahiri): {k['meta']['ayanamsa_dms']}")
    print(line)
    print(" ★ VERIFY THESE AGAINST DRIK PANCHANG")
    print(f"   Lagna          : {lg['sign']} {lg['degree_dms']}  ({lg['nakshatra']['name']} pada {lg['nakshatra']['pada']})")
    v = p["vara"]
    note = f"  ← civil day is {v['civil_weekday']}; birth is before sunrise" if v["birth_before_civil_midnight_rollover"] else ""
    print(f"   Vara (sunrise) : {v['vara']}{note}")
    print(f"                    Vedic day: sunrise {v['sunrise'][11:19]} on {v['sunrise'][:10]} → next sunrise {v['next_sunrise'][11:19]} on {v['next_sunrise'][:10]}")
    print(f"   Moon Nakshatra : {moon['nakshatra']['name']} pada {moon['nakshatra']['pada']} (lord {moon['nakshatra']['lord']}),"
          f" Moon {moon['sign']} {moon['degree_dms']}")
    md = cur.get("mahadasha", {})
    ad = cur.get("antardasha", {})
    pd = cur.get("pratyantardasha", {})
    print(f"   Mahadasha now  : {md.get('lord')}  ({md.get('start', '')[:10]} → {md.get('end', '')[:10]})")
    print(f"   Antardasha     : {ad.get('lord')}  ({ad.get('start', '')[:10]} → {ad.get('end', '')[:10]})")
    print(f"   Pratyantardasha: {pd.get('lord')}  ({pd.get('start', '')[:10]} → {pd.get('end', '')[:10]})")
    print(f"   Dasha balance  : {k['dasha']['balance_at_birth']['lord']} {k['dasha']['balance_at_birth']['ymd']} at birth")
    print(line)
    print(f" Panchang: {p['tithi']['paksha']} {p['tithi']['name']} (ends {p['tithi']['ends_at'][:16]}),"
          f" Yoga {p['yoga']['name']}, Karana {p['karana']['name']}")
    print(line)
    print(f" {'Graha':<8}{'Sign':<22}{'Degree':>12}  {'Hs':>2}  {'Nakshatra':<18}{'Pd':>2}  {'D9':<20} R  C")
    for g in k["grahas"]:
        c = g["combustion"]["is_combust"] if g["combustion"] else None
        print(f" {g['graha']:<8}{g['sign']:<22}{g['degree_dms']:>12}  {g['house']:>2}  {g['nakshatra']['name']:<18}"
              f"{g['nakshatra']['pada']:>2}  {g['navamsa']['sign']:<20} {'R' if g['retrograde'] else '-'}  "
              f"{'C' if c else ('-' if c is False else ' ')}")
    print(line)
    ss = k["transits"]["sade_sati"]
    print(f" Transits as of {k['transits']['as_of_local'][:16]} (from Chandra Lagna {k['transits']['chandra_lagna']}):")
    for t in k["transits"]["positions"]:
        if t["graha"] in ("Saturn", "Jupiter", "Rahu", "Ketu"):
            print(f"   {t['graha']:<8}{t['sign']:<22}{t['degree_dms']:>12}  house {t['house_from_moon']} from Moon")
    print(f"   Sade Sati: {'active — ' + ss['phase'] if ss['active'] else 'not active'}")
    print(line)

    if a.json:
        Path(a.json).write_text(json.dumps(k, indent=2, ensure_ascii=False))
        print(f" Full JSON written to {a.json}")


if __name__ == "__main__":
    main()
