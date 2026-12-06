"""City type-ahead over the bundled GeoNames cities5000 dataset.

Nominatim's usage policy forbids autocomplete, so search-as-you-type is served
from this local index. Timezones come from GeoNames and are re-checked with
timezonefinder when a place is used for a chart.
"""
from __future__ import annotations

import bisect
import json
from functools import lru_cache
from pathlib import Path

from ..engine.geo import _norm


@lru_cache(maxsize=1)
def _index() -> tuple[list[str], list[tuple[int, str]], list[dict]]:
    import geonamescache
    data_dir = Path(geonamescache.__file__).parent / "data"
    cities = json.loads((data_dir / "cities5000.json").read_text())
    countries = {c["iso"]: c["name"] for c in json.loads((data_dir / "countries.json").read_text()).values()}
    records, keys = [], []
    for c in cities.values():
        rec = {"name": c["name"], "country": countries.get(c["countrycode"], c["countrycode"]),
               "country_code": c["countrycode"], "latitude": c["latitude"],
               "longitude": c["longitude"], "timezone": c["timezone"],
               "population": c["population"], "geonameid": c["geonameid"]}
        i = len(records)
        records.append(rec)
        names = {_norm(c["name"])} | {_norm(a) for a in c.get("alternatenames", []) if a and a.isascii()}
        for n in names:
            if n:
                keys.append((n, i))
    keys.sort()
    return [k for k, _ in keys], keys, records


def search_places(query: str, limit: int = 8) -> list[dict]:
    parts = [p.strip() for p in query.split(",")]
    q = _norm(parts[0])
    hint = _norm(parts[1]) if len(parts) > 1 and parts[1] else ""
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
        if hint and not (_norm(r["country"]).startswith(hint) or _norm(r["country_code"]) == hint):
            continue
        hits.append((_norm(r["name"]) != q, not _norm(r["name"]).startswith(q), -r["population"], r))
    hits.sort(key=lambda h: h[:3])
    return [{**r, "label": f'{r["name"]}, {r["country"]}'} for *_, r in hits[:limit]]
