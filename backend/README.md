# Sunshine — calculation engine (step 2)

Sidereal (Lahiri) Vedic engine on Swiss Ephemeris. No frontend yet.

## Setup
```bash
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python scripts/verify_chart.py                     # default sample: 15/08/1947 00:00, New Delhi
python scripts/verify_chart.py --date DD/MM/YYYY --time "HH:MM:SS" --place "City, Country" --json out.json
python -m pytest -q
```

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
scripts/verify_chart.py   CLI verification
```
