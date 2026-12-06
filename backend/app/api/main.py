"""FastAPI service: thin HTTP layer over the engine and the rule interpreter.

Run: uvicorn app.api.main:app --reload --port 8000   (from backend/)
"""
from __future__ import annotations

import os
import re
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from ..brand import APP_NAME, COPYRIGHT, CREATOR, LICENSE_NAME, SOURCE_URL

from ..engine import compute_kundli, place_from_coords, resolve_place
from ..i18n import LANGUAGES, catalog, language_list, use_lang
from ..interpret import interpret
from ..engine.monthly import monthly_transits
from ..interpret.llm import get_provider
from ..interpret.monthly import monthly_predictions
from ..pdf import PdfUnavailable, render_pdf
from .places import search_places

@asynccontextmanager
async def lifespan(_app: FastAPI):
    search_places("de")  # build the in-memory city index once at startup
    yield


app = FastAPI(title=f"{APP_NAME} API", version="0.1.0", lifespan=lifespan,
              description=f"Created by {CREATOR}. {COPYRIGHT}", contact={"name": CREATOR})


@app.middleware("http")
async def _credit_header(request, call_next):
    response = await call_next(request)
    response.headers["X-Created-By"] = CREATOR
    return response
origins = [o for o in os.environ.get("SUNSHINE_CORS_ORIGINS", "http://localhost:3000").split(",") if o]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])

DATE_RE = re.compile(r"^\s*(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\s*$")
TIME_RE = re.compile(r"^\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\s*([AaPp][Mm])?\s*$")


def parse_date(s: str) -> tuple[int, int, int]:
    m = DATE_RE.match(s)
    if not m:
        raise ValueError("Date must be DD/MM/YYYY")
    d, mo, y = map(int, m.groups())
    datetime(y, mo, d)  # validates calendar date
    return y, mo, d


def parse_time(s: str) -> tuple[int, int, int]:
    m = TIME_RE.match(s)
    if not m:
        raise ValueError("Time must be HH:MM:SS (24h) or hh:mm:ss AM/PM")
    h, mi, sec, ampm = int(m[1]), int(m[2]), int(m[3] or 0), (m[4] or "").upper()
    if ampm:
        if not 1 <= h <= 12:
            raise ValueError("12-hour time needs an hour from 1 to 12")
        h = (h % 12) + (12 if ampm == "PM" else 0)
    if not (0 <= h < 24 and 0 <= mi < 60 and 0 <= sec < 60):
        raise ValueError("Time out of range")
    return h, mi, sec


class PlaceIn(BaseModel):
    name: str | None = None
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class BirthIn(BaseModel):
    date: str = Field(examples=["15/08/1947"])
    time: str = Field(examples=["00:00:00", "12:00:00 AM"])
    place: PlaceIn | None = None
    place_query: str | None = None
    node: Literal["true", "mean"] = "true"
    sunrise_mode: Literal["drik", "hindu"] = "drik"
    fold: Literal[0, 1] = 0
    lang: Literal[tuple(LANGUAGES)] = "en"  # language for prediction text and terms

    @field_validator("date")
    @classmethod
    def _d(cls, v):
        parse_date(v)
        return v

    @field_validator("time")
    @classmethod
    def _t(cls, v):
        parse_time(v)
        return v


def _compute(b: BirthIn) -> dict:
    if b.place:
        place = place_from_coords(b.place.latitude, b.place.longitude, b.place.name)
    elif b.place_query:
        place = resolve_place(b.place_query, prefer_online=os.environ.get("SUNSHINE_NOMINATIM", "1") == "1")
    else:
        raise HTTPException(422, "Provide place (lat/lon) or place_query")
    y, mo, d = parse_date(b.date)
    h, mi, s = parse_time(b.time)
    try:
        return compute_kundli(datetime(y, mo, d, h, mi, s), place, node=b.node,
                              sunrise_mode=b.sunrise_mode, fold=b.fold)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/config")
def config():
    name = os.environ.get("SUNSHINE_LLM_PROVIDER", "").strip().lower() or None
    # Visitor stats are off unless the GoatCounter site code is set, e.g. "sunshine-kundli".
    goat = re.sub(r"[^a-z0-9-]", "", os.environ.get("SUNSHINE_GOATCOUNTER", "").strip().lower()) or None
    return {"llm_provider": name, "nominatim": os.environ.get("SUNSHINE_NOMINATIM", "1") == "1",
            "goatcounter": goat, "source_code": SOURCE_URL, "license": LICENSE_NAME}


@app.get("/api/places")
def places(q: str = Query(min_length=1, max_length=80), limit: int = Query(8, ge=1, le=20)):
    return {"results": search_places(q, limit)}


def _monthly(k: dict, node: str, months: int = 12) -> dict:
    moon = next(g["longitude"] for g in k["grahas"] if g["graha"] == "Moon")
    start = datetime.fromisoformat(k["meta"]["computed_at_utc"])
    snaps = monthly_transits(moon, k["lagna"]["longitude"], k["birth"]["place"]["timezone"],
                             start, months=months, node=node)
    return monthly_predictions(k, snaps)


def i18n_payload(lang: str) -> dict:
    """Term translations for the frontend (planet, sign, nakshatra names...)."""
    return {"lang": lang, "terms": catalog(lang)["terms"], "languages": language_list()}


@app.get("/api/i18n")
def i18n(lang: str = Query("en", max_length=8)):
    if lang not in LANGUAGES:
        raise HTTPException(404, "Unknown language")
    return i18n_payload(lang)


@app.post("/api/kundli")
def kundli(b: BirthIn):
    k = _compute(b)
    with use_lang(b.lang):
        return {"kundli": k, "interpretation": interpret(k), "monthly": _monthly(k, b.node),
                "i18n": i18n_payload(b.lang)}


class PdfIn(BirthIn):
    chart_style: Literal["north", "south"] = "north"


@app.post("/api/pdf")
def pdf(b: PdfIn):
    """Full Kundli report as a PDF in the chosen language, watermarked
    "Created by Adwait Deshpande" on every page. Nothing is stored."""
    k = _compute(b)
    with use_lang(b.lang):
        try:
            data = render_pdf(k, interpret(k), _monthly(k, b.node), b.chart_style)
        except PdfUnavailable as e:
            raise HTTPException(503, f"PDF export is not available on this server: {e}") from e
    stamp = k["birth"]["local_time"][:10]
    return Response(data, media_type="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="sunshine-kundli-{stamp}-{b.lang}.pdf"',
        "Cache-Control": "no-store"})


@app.post("/api/narrative")
def narrative(b: BirthIn):
    """Recomputes the chart server-side and hands the exact JSON to the LLM."""
    try:
        provider = get_provider()
    except (ImportError, ValueError) as e:
        raise HTTPException(503, f"LLM provider unavailable: {e}") from e
    if provider is None:
        raise HTTPException(503, "No LLM provider configured (set SUNSHINE_LLM_PROVIDER).")
    k = _compute(b)
    rules = interpret(k)
    try:
        text = provider.narrate(k, rules)
    except Exception as e:  # provider/network errors surface as 502
        raise HTTPException(502, f"{provider.name} error: {e}") from e
    return {"provider": provider.name, "model": provider.model, "markdown": text}
