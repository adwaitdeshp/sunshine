#!/usr/bin/env python3
"""Build app/api/data/cities.tsv.gz: GeoNames cities (all Indian towns >= 1000 people, elsewhere >= 5000) with state (admin1)
and district (admin2) names, for type-ahead that can tell same-named towns apart.

Inputs (both derived from GeoNames, CC BY 4.0):
  - geonamescache cities1000.json (names, alternate names, population, timezone, admin1 code)
  - reverse_geocoder rg_cities1000.csv (admin1/admin2 names per city)
Run once when refreshing data:  pip install geonamescache reverse_geocoder && python scripts/build_cities.py
"""
import csv, gzip, json, os, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import geonamescache, reverse_geocoder

def norm(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().strip()

gc = json.load(open(Path(geonamescache.__file__).parent / "data" / "cities1000.json"))
rg = list(csv.DictReader(open(Path(reverse_geocoder.__file__).parent / "rg_cities1000.csv", encoding="utf-8")))
by_name = defaultdict(list)   # (cc, name) -> rows
by_cell = defaultdict(list)   # (cc, lat cell, lon cell) -> rows, 0.1 degree grid
for r in rg:
    r["lat"], r["lon"] = float(r["lat"]), float(r["lon"])
    by_name[(r["cc"], norm(r["name"]))].append(r)
    by_cell[(r["cc"], int(r["lat"] * 10), int(r["lon"] * 10))].append(r)


def d2(c, r):
    return (c["latitude"] - r["lat"]) ** 2 + (c["longitude"] - r["lon"]) ** 2


def match(c):
    """Same name within ~20 km, else the nearest listed place within ~5 km."""
    cands = [r for r in by_name.get((c["countrycode"], norm(c["name"])), []) if d2(c, r) < 0.04]
    if not cands:
        la, lo = int(c["latitude"] * 10), int(c["longitude"] * 10)
        cands = [r for i in (-1, 0, 1) for j in (-1, 0, 1)
                 for r in by_cell.get((c["countrycode"], la + i, lo + j), []) if d2(c, r) < 0.0025]
    return min(cands, key=lambda r: d2(c, r)) if cands else None

admin1_votes = defaultdict(Counter)
joined = []
for c in gc.values():
    r = match(c)
    joined.append((c, r))
    if r and r["admin1"]:
        admin1_votes[(c["countrycode"], c["admin1code"])][r["admin1"]] += 1
admin1_name = {k: v.most_common(1)[0][0] for k, v in admin1_votes.items()}

out = Path(__file__).resolve().parents[1] / "app" / "api" / "data" / "cities.tsv.gz"
n_admin2 = 0
with gzip.open(out, "wt", encoding="utf-8", compresslevel=9) as f:
    f.write("geonameid\tname\talt\tadmin1\tadmin2\tcc\tlat\tlon\ttz\tpop\n")
    for c, r in sorted(joined, key=lambda x: -x[0]["population"]):
        # Every Indian town >= 1000 people; elsewhere >= 5000 to keep the file small.
        if c["countrycode"] != "IN" and c["population"] < 5000:
            continue
        a1 = (r["admin1"] if r else "") or admin1_name.get((c["countrycode"], c["admin1code"]), "")
        a2 = r["admin2"] if r else ""
        n_admin2 += bool(a2)
        base = norm(c["name"])
        alts = sorted({norm(a) for a in c.get("alternatenames", []) if a and a.isascii()} - {base, ""})
        alts = [a for a in alts if len(a) <= 30][:4]
        f.write("\t".join([str(c["geonameid"]), c["name"], "|".join(alts), a1, a2, c["countrycode"],
                           f'{c["latitude"]:.4f}', f'{c["longitude"]:.4f}', c["timezone"], str(c["population"])]) + "\n")
print(out, os.path.getsize(out), "rows", len(joined), "with district", n_admin2)
