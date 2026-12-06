"use client";

import { useEffect, useId, useRef, useState } from "react";
import { searchPlaces } from "@/lib/api";
import type { BirthInput, PlaceResult } from "@/lib/types";
import type { ChartStyle } from "./charts/KundliChart";

const DATE_RE = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/;
const TIME_RE = /^(\d{1,2}):(\d{2})(?::(\d{2}))?$/;

function validDate(s: string): string | null {
  const m = s.trim().match(DATE_RE);
  if (!m) return "Use DD/MM/YYYY";
  const [d, mo, y] = [+m[1], +m[2], +m[3]];
  const dt = new Date(Date.UTC(y, mo - 1, d));
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== mo - 1 || dt.getUTCDate() !== d) return "Not a real date";
  if (y < 1800 || y > 2399) return "Ephemeris covers 1800–2399";
  return null;
}

function validTime(s: string, mode: "24h" | "AM" | "PM"): string | null {
  const m = s.trim().match(TIME_RE);
  if (!m) return "Use HH:MM:SS";
  const [h, mi, sec] = [+m[1], +m[2], +(m[3] ?? 0)];
  if (mi > 59 || sec > 59) return "Minutes and seconds must be 0–59";
  if (mode === "24h" ? h > 23 : h < 1 || h > 12) return mode === "24h" ? "Hour must be 0–23" : "Hour must be 1–12";
  return null;
}

export function BirthForm({ loading, chartStyle, onChartStyle, onSubmit }: {
  loading: boolean;
  chartStyle: ChartStyle;
  onChartStyle: (s: ChartStyle) => void;
  onSubmit: (input: BirthInput) => void;
}) {
  const [date, setDate] = useState("");
  const [time, setTime] = useState("");
  const [mode, setMode] = useState<"24h" | "AM" | "PM">("24h");
  const [query, setQuery] = useState("");
  const [place, setPlace] = useState<PlaceResult | null>(null);
  const [results, setResults] = useState<PlaceResult[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [node, setNode] = useState<"true" | "mean">("true");
  const [sunrise, setSunrise] = useState<"drik" | "hindu">("drik");
  const [touched, setTouched] = useState(false);
  const listId = useId();
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    if (place && query === place.label) return;
    const q = query.trim();
    if (q.length < 2) return;
    const t = setTimeout(async () => {
      abortRef.current?.abort();
      const ac = new AbortController();
      abortRef.current = ac;
      try {
        const r = await searchPlaces(q, ac.signal);
        setResults(r);
        setActive(0);
        setOpen(true);
      } catch {
        /* aborted or offline */
      }
    }, 150);
    return () => clearTimeout(t);
  }, [query, place]);

  const choose = (p: PlaceResult) => {
    setPlace(p);
    setQuery(p.label);
    setOpen(false);
  };

  const dateErr = validDate(date);
  const timeErr = validTime(time, mode);
  const placeErr = place ? null : "Pick a city from the list";
  const canSubmit = !dateErr && !timeErr && !placeErr && !loading;

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (!canSubmit || !place) return;
    const t = time.trim().split(":").length === 2 ? `${time.trim()}:00` : time.trim();
    onSubmit({
      date: date.trim(),
      time: mode === "24h" ? t : `${t} ${mode}`,
      place: { name: place.label, latitude: place.latitude, longitude: place.longitude },
      node,
      sunrise_mode: sunrise,
    });
  };

  const field = "w-full rounded-lg border border-amber-200 bg-white px-3 py-2 text-stone-900 shadow-sm outline-none focus:border-amber-500 focus:ring-2 focus:ring-amber-200";
  const err = (m: string | null) => touched && m ? <p className="mt-1 text-xs text-red-700">{m}</p> : null;

  return (
    <form onSubmit={submit} className="grid gap-4 rounded-2xl border border-amber-200 bg-white/80 p-5 shadow-sm md:grid-cols-12" noValidate>
      <div className="md:col-span-3">
        <label className="mb-1 block text-sm font-medium text-stone-700" htmlFor="dob">Birth date</label>
        <input id="dob" className={field} placeholder="DD/MM/YYYY" inputMode="numeric" value={date}
          onChange={(e) => setDate(e.target.value)} autoComplete="off" />
        {err(dateErr)}
      </div>
      <div className="md:col-span-3">
        <label className="mb-1 block text-sm font-medium text-stone-700" htmlFor="tob">Birth time</label>
        <div className="flex gap-2">
          <input id="tob" className={field} placeholder="HH:MM:SS" inputMode="numeric" value={time}
            onChange={(e) => setTime(e.target.value)} autoComplete="off" />
          <select aria-label="Time format" className="rounded-lg border border-amber-200 bg-white px-2 text-sm"
            value={mode} onChange={(e) => setMode(e.target.value as typeof mode)}>
            <option value="24h">24h</option>
            <option value="AM">AM</option>
            <option value="PM">PM</option>
          </select>
        </div>
        {err(timeErr)}
      </div>
      <div className="relative md:col-span-6">
        <label className="mb-1 block text-sm font-medium text-stone-700" htmlFor="pob">Birth place</label>
        <input id="pob" className={field} placeholder="Start typing a city…" value={query} role="combobox"
          aria-expanded={open} aria-controls={listId} aria-autocomplete="list" autoComplete="off"
          onChange={(e) => { setQuery(e.target.value); setPlace(null); if (e.target.value.trim().length < 2) { setResults([]); setOpen(false); } }}
          onFocus={() => results.length && !place && setOpen(true)}
          onBlur={() => setTimeout(() => setOpen(false), 120)}
          onKeyDown={(e) => {
            if (!open || !results.length) return;
            if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => Math.min(a + 1, results.length - 1)); }
            if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
            if (e.key === "Enter") { e.preventDefault(); choose(results[active]); }
            if (e.key === "Escape") setOpen(false);
          }} />
        {open && results.length > 0 && (
          <ul id={listId} role="listbox" className="absolute z-20 mt-1 max-h-72 w-full overflow-auto rounded-lg border border-amber-200 bg-white shadow-lg">
            {results.map((r, i) => (
              <li key={r.geonameid} role="option" aria-selected={i === active}
                onMouseDown={(e) => { e.preventDefault(); choose(r); }}
                onMouseEnter={() => setActive(i)}
                className={`cursor-pointer px-3 py-2 text-sm ${i === active ? "bg-amber-50" : ""}`}>
                <span className="font-medium text-stone-900">{r.name}</span>
                <span className="text-stone-500">, {r.country}</span>
                <span className="float-right text-xs text-stone-400">
                  {r.latitude.toFixed(2)}, {r.longitude.toFixed(2)} · {r.timezone}
                </span>
              </li>
            ))}
          </ul>
        )}
        {place ? (
          <p className="mt-1 text-xs text-stone-500">
            {place.latitude.toFixed(4)}°, {place.longitude.toFixed(4)}° · {place.timezone} (historical offsets applied by the server)
          </p>
        ) : err(placeErr)}
      </div>

      <div className="flex flex-wrap items-end gap-4 md:col-span-12">
        <fieldset>
          <legend className="mb-1 text-sm font-medium text-stone-700">Chart style</legend>
          <div className="inline-flex overflow-hidden rounded-lg border border-amber-300">
            {(["north", "south"] as const).map((s) => (
              <button type="button" key={s} onClick={() => onChartStyle(s)} aria-pressed={chartStyle === s}
                className={`px-3 py-1.5 text-sm ${chartStyle === s ? "bg-amber-500 text-white" : "bg-white text-stone-700 hover:bg-amber-50"}`}>
                {s === "north" ? "North Indian" : "South Indian"}
              </button>
            ))}
          </div>
        </fieldset>
        <details className="text-sm text-stone-600">
          <summary className="cursor-pointer select-none">Advanced</summary>
          <div className="mt-2 flex flex-wrap gap-4">
            <label className="flex items-center gap-2">Rahu/Ketu
              <select className="rounded border border-amber-200 bg-white px-2 py-1" value={node} onChange={(e) => setNode(e.target.value as typeof node)}>
                <option value="true">True node</option>
                <option value="mean">Mean node</option>
              </select>
            </label>
            <label className="flex items-center gap-2">Sunrise
              <select className="rounded border border-amber-200 bg-white px-2 py-1" value={sunrise} onChange={(e) => setSunrise(e.target.value as typeof sunrise)}>
                <option value="drik">Upper limb + refraction (Drik)</option>
                <option value="hindu">Disc centre, no refraction</option>
              </select>
            </label>
          </div>
        </details>
        <button type="submit" disabled={loading}
          className="ml-auto rounded-lg bg-amber-600 px-5 py-2 font-semibold text-white shadow hover:bg-amber-700 disabled:opacity-60">
          {loading ? "Calculating…" : "Generate Kundli"}
        </button>
      </div>
    </form>
  );
}
