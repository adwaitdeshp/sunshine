# Sunshine — backend

Sidereal (Lahiri) Vedic engine on Swiss Ephemeris, a Parashari rule interpreter, and a FastAPI service.

## Setup
```bash
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python scripts/verify_chart.py                     # default sample: 15/08/1947 00:00, New Delhi
python scripts/verify_chart.py --date DD/MM/YYYY --time "HH:MM:SS" --place "City, Country" --json out.json
python -m pytest -q
```

## API
```bash
uvicorn app.api.main:app --reload --port 8000
```
| Endpoint | Purpose |
|---|---|
| `GET /api/places?q=ako` | City type-ahead with state and district (bundled GeoNames extract `app/api/data/cities.tsv.gz`: all Indian towns >= 1000 people, elsewhere >= 5000; rebuild with `scripts/build_cities.py`). Add hints after a comma, e.g. `aurangabad, bihar` |
| `POST /api/kundli` | `{date: "DD/MM/YYYY", time: "HH:MM:SS" or "hh:mm:ss AM", place: {name, latitude, longitude}}` (or `place_query`), optional `node`, `sunrise_mode`, `fold` → `{kundli, interpretation, monthly}` (monthly = next 12 months from dasha + gochar) |
| `POST /api/narrative` | Same input; recomputes the chart server-side and passes the exact JSON + rule reading to an LLM |
| `GET /api/config` | Which optional features are on |

Environment: `SUNSHINE_LLM_PROVIDER=anthropic|gemini` (off when unset; install `requirements-llm.txt`; Anthropic uses `ANTHROPIC_API_KEY` or `ant auth login`, model `SUNSHINE_ANTHROPIC_MODEL`, default `claude-opus-5-5`; Gemini uses `GEMINI_API_KEY`, `SUNSHINE_GEMINI_MODEL`), `SUNSHINE_NOMINATIM=0` to skip Nominatim for `place_query`, `SUNSHINE_CORS_ORIGINS`.

## Interpretation (`app/interpret`)
Offline Parashari rules over the engine JSON: dignities (exaltation, moolatrikona, own, friend/enemy), a transparent strength heuristic (not Shadbala), house-lord placements, yogas (Gajakesari, Budhaditya, Pancha Mahapurusha, Raja, Dhana, Yogakaraka, Viparita, Parivartana, Neecha Bhanga, Kemadruma), Mangal dosha, dasha-lord and gochar readings. Every factor carries a `basis` naming the placements it used. `llm.py` is the optional narrative hook.

## Settings fixed by design
- `swe.set_sid_mode(SIDM_LAHIRI)`, every `calc_ut` with `FLG_SIDEREAL`; Swiss Ephemeris data files in `ephe/` (not the Moshier fallback).
- Whole sign houses; Lagna from `swe.houses_ex(..., FLG_SIDEREAL)`.
- True node by default (`--node mean` for mean); Ketu = Rahu + 180°.
- Vara from the sunrise at or before birth to the next sunrise (`swe.rise_trans`). `--sunrise drik` (upper limb + refraction, default) or `--sunrise hindu` (disc centre, no refraction).
- Combustion orbs: Mars 17°, Mercury 14° (12° retro), Jupiter 11°, Venus 10° (8° retro), Saturn 15°.
- Vimshottari to Pratyantardasha, 365.25-day years, balance from Moon's exact nakshatra position.
- Place: Nominatim first, bundled GeoNames (cities ≥15k) offline fallback, or `--lat/--lon`. Timezone via timezonefinder + zoneinfo (historical offsets; DST-gap times are rejected, ambiguous times take `fold`).

## Layout
```
app/engine/constants.py   reference tables (rashis, nakshatras, yogas, dasha years, orbs)
app/engine/ephemeris.py   Swiss Ephemeris wrapper (sidereal config, grahas, lagna, sunrise)
app/engine/geo.py         geocoding + local→UTC→JD
app/engine/zodiac.py      sign/nakshatra/pada/navamsa arithmetic
app/engine/grahas.py      positions, houses, retrograde, combustion, D9
app/engine/panchang.py    vara, tithi, nakshatra, yoga, karana (+ end times)
app/engine/dasha.py       Vimshottari MD/AD/PD
app/engine/transits.py    Gochar from Chandra Lagna, Sade Sati
app/engine/kundli.py      compute_kundli() → one JSON dict
app/engine/monthly.py     month-by-month transit snapshots and timed ingresses
app/interpret/            Parashari rules, monthly predictions, optional LLM narrative hook
app/api/                  FastAPI app and city autocomplete index
scripts/verify_chart.py   CLI verification
```
