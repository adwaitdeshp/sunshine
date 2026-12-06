"use client";

import { useEffect, useId, useRef, useState } from "react";
import { searchPlaces } from "@/lib/api";
import type { BirthInput, PlaceResult } from "@/lib/types";
import type { ChartStyle } from "./charts/KundliChart";
import { useI18n } from "@/lib/i18n";

const MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August",
  "September", "October", "November", "December"];
const THIS_YEAR = new Date().getFullYear();
// Bundled ephemeris covers 1800-2399; list newest years first.
const YEARS = Array.from({ length: THIS_YEAR - 1800 + 1 }, (_, i) => THIS_YEAR - i);
const pad = (n: number) => String(n).padStart(2, "0");
const range = (a: number, b: number) => Array.from({ length: b - a + 1 }, (_, i) => a + i);
const daysIn = (y: number, m: number) => new Date(Date.UTC(y, m, 0)).getUTCDate();

function Select({ label, value, onChange, options, className = "" }: {
  label: string; value: string; onChange: (v: string) => void;
  options: { value: string; label: string }[]; className?: string;
}) {
  return (
    <select aria-label={label} value={value} onChange={(e) => onChange(e.target.value)}
      className={`rounded-lg border border-amber-200 bg-white px-2 py-2 text-stone-900 shadow-sm outline-none focus:border-amber-500 focus:ring-2 focus:ring-amber-200 ${value === "" ? "text-stone-400" : ""} ${className}`}>
      <option value="" disabled>{label}</option>
      {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
    </select>
  );
}

export function BirthForm({ loading, chartStyle, onChartStyle, onSubmit }: {
  loading: boolean;
  chartStyle: ChartStyle;
  onChartStyle: (s: ChartStyle) => void;
  onSubmit: (input: BirthInput) => void;
}) {
  const [day, setDay] = useState("");
  const [month, setMonth] = useState("");
  const [year, setYear] = useState("");
  const [hour, setHour] = useState("");
  const [minute, setMinute] = useState("");
  const [second, setSecond] = useState("00");
  const [clock, setClock] = useState<"12h" | "24h">("12h");
  const [ampm, setAmpm] = useState<"AM" | "PM">("AM");
  const [query, setQuery] = useState("");
  const [place, setPlace] = useState<PlaceResult | null>(null);
  const [results, setResults] = useState<PlaceResult[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [node, setNode] = useState<"true" | "mean">("true");
  const [sunrise, setSunrise] = useState<"drik" | "hindu">("drik");
  const [touched, setTouched] = useState(false);
  const listId = useId();
  const { t, term } = useI18n();
  const monthName = (i: number) => term(MONTH_NAMES[i]);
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

  const maxDay = year && month ? daysIn(+year, +month) : 31;
  const dateErr = !day || !month || !year ? t("errDate") : +day > maxDay ? t("errDays", { month: monthName(+month - 1), year, n: maxDay }) : null;
  const timeErr = hour === "" || minute === "" ? t("errTime") : null;
  const placeErr = place ? null : t("errPlace");
  const canSubmit = !dateErr && !timeErr && !placeErr && !loading;

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (!canSubmit || !place) return;
    const t = `${pad(+hour)}:${pad(+minute)}:${pad(+second)}`;
    onSubmit({
      date: `${pad(+day)}/${pad(+month)}/${year}`,
      time: clock === "24h" ? t : `${t} ${ampm}`,
      place: { name: place.label, latitude: place.latitude, longitude: place.longitude },
      node,
      sunrise_mode: sunrise,
    });
  };

  const field = "w-full rounded-lg border border-amber-200 bg-white px-3 py-2 text-stone-900 shadow-sm outline-none focus:border-amber-500 focus:ring-2 focus:ring-amber-200";
  const err = (m: string | null) => touched && m ? <p className="mt-1 text-xs text-red-700">{m}</p> : null;

  return (
    <form onSubmit={submit} className="grid gap-4 rounded-2xl border border-amber-200 bg-white/80 p-5 shadow-sm md:grid-cols-12 [&>*]:min-w-0" noValidate>
      <fieldset className="md:col-span-5 lg:col-span-4">
        <legend className="mb-1 block text-sm font-medium text-stone-700">{t("birthDate")}</legend>
        <div className="flex gap-1.5">
          <Select label={t("day")} value={day} onChange={setDay} className="w-[4.5rem] shrink-0"
            options={range(1, maxDay).map((d) => ({ value: String(d), label: pad(d) }))} />
          <Select label={t("month")} value={month} onChange={setMonth} className="min-w-0 flex-1"
            options={MONTH_NAMES.map((_, i) => ({ value: String(i + 1), label: monthName(i) }))} />
          <Select label={t("year")} value={year} onChange={setYear} className="w-[5.5rem] shrink-0"
            options={YEARS.map((y) => ({ value: String(y), label: String(y) }))} />
        </div>
        {err(dateErr)}
      </fieldset>
      <fieldset className="md:col-span-7 lg:col-span-4">
        <legend className="mb-1 block text-sm font-medium text-stone-700">{t("birthTime")}</legend>
        <div className="flex gap-1.5">
          <Select label={t("hour")} value={hour} onChange={setHour} className="min-w-0 flex-1 md:w-[4.5rem] md:flex-none"
            options={(clock === "12h" ? range(1, 12) : range(0, 23)).map((h) => ({ value: String(h), label: pad(h) }))} />
          <Select label={t("min")} value={minute} onChange={setMinute} className="min-w-0 flex-1 md:w-[4.5rem] md:flex-none"
            options={range(0, 59).map((m) => ({ value: String(m), label: pad(m) }))} />
          <Select label={t("sec")} value={second} onChange={setSecond} className="min-w-0 flex-1 md:w-[4.5rem] md:flex-none"
            options={range(0, 59).map((m) => ({ value: String(m), label: pad(m) }))} />
          {clock === "12h" && (
            <Select label="AM/PM" value={ampm} onChange={(v) => setAmpm(v as "AM" | "PM")} className="min-w-0 flex-1 md:w-[4.5rem] md:flex-none"
              options={[{ value: "AM", label: "AM" }, { value: "PM", label: "PM" }]} />
          )}
          <span className="inline-flex shrink-0 flex-col overflow-hidden rounded border border-amber-300 text-[11px]">
            {(["12h", "24h"] as const).map((c) => (
              <button key={c} type="button" aria-pressed={clock === c}
                onClick={() => {
                  if (c === clock) return;
                  if (hour !== "") {
                    const h = +hour;
                    if (c === "24h") setHour(String((h % 12) + (ampm === "PM" ? 12 : 0)));
                    else { setAmpm(h >= 12 ? "PM" : "AM"); setHour(String(h % 12 === 0 ? 12 : h % 12)); }
                  }
                  setClock(c);
                }}
                className={`px-1.5 py-0.5 ${clock === c ? "bg-amber-500 text-white" : "bg-white text-stone-600"}`}>{c}</button>
            ))}
          </span>
        </div>
        {err(timeErr)}
      </fieldset>
      <div className="relative md:col-span-12 lg:col-span-4">
        <label className="mb-1 block text-sm font-medium text-stone-700" htmlFor="pob">{t("birthPlace")}</label>
        <input id="pob" className={field} placeholder={t("placePlaceholder")} value={query} role="combobox"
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
          <ul id={listId} role="listbox" className="absolute right-0 z-20 mt-1 max-h-80 w-full min-w-[min(30rem,90vw)] overflow-auto rounded-lg border border-amber-200 bg-white shadow-lg">
            {results.map((r, i) => (
              <li key={r.geonameid} role="option" aria-selected={i === active}
                onMouseDown={(e) => { e.preventDefault(); choose(r); }}
                onMouseEnter={() => setActive(i)}
                className={`cursor-pointer px-3 py-2 text-sm ${i === active ? "bg-amber-50" : ""}`}>
                <div className="flex items-baseline justify-between gap-3">
                  <span>
                    <span className="font-medium text-stone-900">{r.name}</span>
                    <span className="text-stone-600">
                      {[r.district && r.district !== r.name ? r.district : "", r.state, r.country].filter(Boolean).map((x) => `, ${x}`).join("")}
                    </span>
                  </span>
                  <span className="shrink-0 text-xs text-stone-400">
                    {r.latitude.toFixed(2)}, {r.longitude.toFixed(2)}
                  </span>
                </div>
                <div className="text-xs text-stone-400">
                  {r.population > 0 ? `${t("pop")} ${r.population.toLocaleString("en-IN")} · ` : ""}{r.timezone}
                </div>
              </li>
            ))}
          </ul>
        )}
        {place ? (
          <p className="mt-1 text-xs text-stone-500">
            {place.label} · {place.latitude.toFixed(4)}°, {place.longitude.toFixed(4)}° · {place.timezone}
          </p>
        ) : err(placeErr)}
      </div>

      <div className="flex flex-wrap items-end gap-4 md:col-span-12">
        <fieldset>
          <legend className="mb-1 text-sm font-medium text-stone-700">{t("chartStyle")}</legend>
          <div className="inline-flex overflow-hidden rounded-lg border border-amber-300">
            {(["north", "south"] as const).map((s) => (
              <button type="button" key={s} onClick={() => onChartStyle(s)} aria-pressed={chartStyle === s}
                className={`px-3 py-1.5 text-sm ${chartStyle === s ? "bg-amber-500 text-white" : "bg-white text-stone-700 hover:bg-amber-50"}`}>
                {t(s)}
              </button>
            ))}
          </div>
        </fieldset>
        <details className="text-sm text-stone-600">
          <summary className="cursor-pointer select-none">{t("advanced")}</summary>
          <div className="mt-2 flex flex-wrap gap-4">
            <label className="flex items-center gap-2">{t("rahuKetu")}
              <select className="rounded border border-amber-200 bg-white px-2 py-1" value={node} onChange={(e) => setNode(e.target.value as typeof node)}>
                <option value="true">{t("trueNode")}</option>
                <option value="mean">{t("meanNode")}</option>
              </select>
            </label>
            <label className="flex items-center gap-2">{t("sunrise")}
              <select className="rounded border border-amber-200 bg-white px-2 py-1" value={sunrise} onChange={(e) => setSunrise(e.target.value as typeof sunrise)}>
                <option value="drik">{t("sunriseDrik")}</option>
                <option value="hindu">{t("sunriseHindu")}</option>
              </select>
            </label>
          </div>
        </details>
        <button type="submit" disabled={loading}
          className="ml-auto rounded-lg bg-amber-600 px-5 py-2 font-semibold text-white shadow hover:bg-amber-700 disabled:opacity-60">
          {loading ? t("calculating") : t("generate")}
        </button>
      </div>
    </form>
  );
}
