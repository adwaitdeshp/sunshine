"""Birth-place resolution and local-time -> UTC -> Julian Day conversion.

Geocoding: OpenStreetMap Nominatim (free, no key) first, falling back to the
bundled GeoNames cities dataset (geonamescache, cities >= 15k population)
so the engine also works offline. Timezone: timezonefinder + zoneinfo/tzdata,
which carries historical offsets (e.g. pre-1947 Indian zones, wartime DST).
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

import httpx
from timezonefinder import TimezoneFinder

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "sunshine-kundli/0.1 (open-source Jyotish engine)"


@dataclass
class Place:
    name: str
    latitude: float
    longitude: float
    timezone: str
    source: str
    altitude: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


@lru_cache(maxsize=1)
def _tf() -> TimezoneFinder:
    return TimezoneFinder()


def timezone_at(lat: float, lon: float) -> str:
    tz = _tf().timezone_at(lat=lat, lng=lon)
    if tz is None:
        raise ValueError(f"No timezone found for {lat},{lon}")
    return tz


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return s.lower().strip()


@lru_cache(maxsize=1)
def _cities() -> list[dict]:
    import geonamescache
    gc = geonamescache.GeonamesCache(min_city_population=15000)
    return list(gc.get_cities().values())


def search_offline(query: str, limit: int = 10) -> list[Place]:
    """Prefix/alias search over the bundled GeoNames dataset, by population."""
    q = _norm(query.split(",")[0])
    country_hint = _norm(query.split(",")[-1]) if "," in query else None
    hits = []
    for c in _cities():
        names = [c["name"], *c.get("alternatenames", [])]
        if any(_norm(n).startswith(q) for n in names if n):
            if country_hint and len(country_hint) == 2 and c["countrycode"].lower() != country_hint:
                continue
            exact = _norm(c["name"]) == q
            hits.append((not exact, -c["population"], c))
    hits.sort(key=lambda h: (h[0], h[1]))
    return [Place(f'{c["name"]}, {c["countrycode"]}', c["latitude"], c["longitude"],
                  c["timezone"], "geonames") for _, _, c in hits[:limit]]


def search_nominatim(query: str, limit: int = 5, timeout: float = 8.0) -> list[Place]:
    r = httpx.get(NOMINATIM_URL, params={"q": query, "format": "json", "limit": limit,
                                         "addressdetails": 0},
                  headers={"User-Agent": USER_AGENT}, timeout=timeout)
    r.raise_for_status()
    out = []
    for item in r.json():
        lat, lon = float(item["lat"]), float(item["lon"])
        out.append(Place(item["display_name"], lat, lon, timezone_at(lat, lon), "nominatim"))
    return out


def resolve_place(query: str, prefer_online: bool = True) -> Place:
    if prefer_online:
        try:
            res = search_nominatim(query, limit=1)
            if res:
                return res[0]
        except Exception:
            pass  # network blocked / rate-limited -> offline dataset
    res = search_offline(query, limit=1)
    if not res:
        raise ValueError(f"Could not resolve birth place: {query!r}")
    return res[0]


def place_from_coords(lat: float, lon: float, name: str | None = None) -> Place:
    return Place(name or f"{lat:.4f}, {lon:.4f}", lat, lon, timezone_at(lat, lon), "coordinates")


@dataclass
class BirthMoment:
    local: datetime        # tz-aware local civil time
    utc: datetime
    utc_offset_hours: float
    jd_ut: float


def to_utc(local_naive: datetime, tz_name: str, fold: int = 0) -> BirthMoment:
    """Attach the historical zone offset to a naive local time and convert.

    `fold` disambiguates the repeated hour at a DST fall-back (0 = first).
    A time inside a DST spring-forward gap is rejected rather than guessed.
    """
    from .ephemeris import julday_utc

    tz = ZoneInfo(tz_name)
    local = local_naive.replace(tzinfo=tz, fold=fold)
    # Detect non-existent local times (spring-forward gap)
    roundtrip = local.astimezone(timezone.utc).astimezone(tz)
    if roundtrip.replace(tzinfo=None) != local_naive:
        raise ValueError(f"{local_naive} does not exist in {tz_name} (DST gap).")
    utc = local.astimezone(timezone.utc)
    hour = utc.hour + utc.minute / 60 + (utc.second + utc.microsecond / 1e6) / 3600
    jd = julday_utc(utc.year, utc.month, utc.day, hour)
    offset = local.utcoffset() or timedelta(0)
    return BirthMoment(local, utc, offset.total_seconds() / 3600, jd)


def jd_to_local(jd_ut: float, tz_name: str) -> datetime:
    import swisseph as swe
    y, m, d, h = swe.revjul(jd_ut, swe.GREG_CAL)
    utc = datetime(y, m, d, tzinfo=timezone.utc) + timedelta(hours=h)
    return utc.astimezone(ZoneInfo(tz_name)).replace(microsecond=0)
