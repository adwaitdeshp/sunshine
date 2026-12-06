"""City type-ahead over a bundled GeoNames extract with state and district names.

Nominatim's usage policy forbids autocomplete, so search-as-you-type is served
from data/cities.tsv.gz (built by scripts/build_cities.py: every Indian town
with >= 1000 people, elsewhere >= 5000). Each result carries its state
(admin1) and district (admin2) so same-named towns can be told apart.
Timezones are re-checked with timezonefinder when a place is used for a chart.
"""
from __future__ import annotations

import bisect
import csv
import gzip
import json
from functools import lru_cache
from pathlib import Path

from ..engine.geo import _norm

DATA = Path(__file__).parent / "data" / "cities.tsv.gz"


@lru_cache(maxsize=1)
def _countries() -> dict[str, str]:
    import geonamescache
    path = Path(geonamescache.__file__).parent / "data" / "countries.json"
    return {c["iso"]: c["name"] for c in json.loads(path.read_text()).values()}


def _label(r: dict) -> str:
    parts = [r["name"]]
    if r["district"] and _norm(r["district"]) != _norm(r["name"]):
        parts.append(r["district"])
    if r["state"]:
        parts.append(r["state"])
    parts.append(r["country"])
    return ", ".join(parts)


@lru_cache(maxsize=1)
def _index() -> tuple[list[str], list[tuple[str, int]], list[dict]]:
    countries = _countries()
    records, keys = [], []
    with gzip.open(DATA, "rt", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            rec = {"name": row["name"], "state": row["admin1"], "district": row["admin2"],
                   "country": countries.get(row["cc"], row["cc"]), "country_code": row["cc"],
                   "latitude": float(row["lat"]), "longitude": float(row["lon"]),
                   "timezone": row["tz"], "population": int(row["pop"]),
                   "geonameid": int(row["geonameid"])}
            rec["label"] = _label(rec)
            i = len(records)
            records.append(rec)
            names = {_norm(row["name"])} | set(filter(None, row["alt"].split("|")))
            keys.extend((n, i) for n in names if n)
    keys.sort()
    return [k for k, _ in keys], keys, records


def _matches_hint(r: dict, hint: str) -> bool:
    return any(_norm(v).startswith(hint) for v in (r["state"], r["district"], r["country"])) \
        or _norm(r["country_code"]) == hint


def search_places(query: str, limit: int = 8) -> list[dict]:
    """`query` is a name prefix, optionally followed by ", state/district/country" hints."""
    parts = [p.strip() for p in query.split(",")]
    q = _norm(parts[0])
    hints = [_norm(p) for p in parts[1:] if p]
    if len(q) < 2:
        return []
    names, keys, records = _index()
    lo = bisect.bisect_left(names, q)
    hi = bisect.bisect_left(names, q + "￿")
    seen, hits = set(), []
    for _, i in keys[lo:hi]:
        if i in seen:
            continue
        seen.add(i)
        r = records[i]
        if not all(_matches_hint(r, h) for h in hints):
            continue
        n = _norm(r["name"])
        hits.append((n != q, not n.startswith(q), -r["population"], r))
    hits.sort(key=lambda h: h[:3])
    return [r for *_, r in hits[:limit]]
