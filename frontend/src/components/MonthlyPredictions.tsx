"use client";

import { useState } from "react";
import type { MonthArea, MonthPrediction, Rating, Tone } from "@/lib/types";
import { DASHA_COLOR, fmtDate } from "@/lib/format";
import { useI18n } from "@/lib/i18n";

export const RATING_STYLE: Record<Rating, string> = {
  Excellent: "bg-emerald-600 text-white",
  Good: "bg-emerald-100 text-emerald-900",
  Mixed: "bg-stone-200 text-stone-800",
  Testing: "bg-orange-100 text-orange-900",
  Difficult: "bg-red-100 text-red-900",
};
const RATING_TILE: Record<Rating, string> = {
  Excellent: "border-emerald-400 bg-emerald-50",
  Good: "border-emerald-200 bg-emerald-50/60",
  Mixed: "border-stone-200 bg-white",
  Testing: "border-orange-200 bg-orange-50/60",
  Difficult: "border-red-200 bg-red-50/60",
};
const RATING_BAR: Record<Rating, number> = { Difficult: 1, Testing: 2, Mixed: 3, Good: 4, Excellent: 5 };
const DOT: Record<Tone, string> = { positive: "bg-emerald-500", neutral: "bg-stone-400", challenging: "bg-orange-500" };
const AREA_ORDER = ["career", "finance", "relationships", "health"] as const;

function Meter({ rating }: { rating: Rating }) {
  return (
    <span className="inline-flex gap-0.5" aria-label={rating}>
      {[1, 2, 3, 4, 5].map((i) => (
        <span key={i} className={`h-1.5 w-3 rounded-full ${i <= RATING_BAR[rating] ? "bg-amber-600" : "bg-stone-200"}`} />
      ))}
    </span>
  );
}

function AreaCard({ a }: { a: MonthArea }) {
  const [open, setOpen] = useState(false);
  const { t, term } = useI18n();
  return (
    <div className="rounded-xl border border-amber-100 bg-white p-4">
      <div className="flex items-center justify-between gap-2">
        <span className="font-semibold text-amber-900">{a.title}</span>
        <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${RATING_STYLE[a.rating]}`}>{term(a.rating)}</span>
      </div>
      <p className="mt-2 text-sm leading-relaxed text-stone-800">{a.summary}</p>
      <button type="button" onClick={() => setOpen(!open)} className="mt-2 text-xs font-medium text-amber-700 hover:underline">
        {open ? t("hideReasoning") : t("whyFactors", { n: a.factors.length })}
      </button>
      {open && (
        <ul className="mt-2 space-y-2">
          {[...a.factors].sort((x, y) => Math.abs(y.value) - Math.abs(x.value)).map((f, i) => (
            <li key={i} className="text-xs text-stone-700">
              <div className="flex gap-1.5">
                <span className={`mt-1 h-1.5 w-1.5 shrink-0 rounded-full ${DOT[f.tone]}`} aria-label={f.tone} />
                <span>{f.text}</span>
              </div>
              <div className="ml-3 mt-0.5 font-mono text-[10px] text-stone-500">{f.basis}</div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function MonthlyPredictions({ months, method }: { months: MonthPrediction[]; method: string }) {
  const [sel, setSel] = useState(0);
  const m = months[sel];
  const { lang, t, term } = useI18n();
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-3 gap-2 sm:grid-cols-4 lg:grid-cols-6 xl:grid-cols-12">
        {months.map((x, i) => (
          <button key={x.month} type="button" onClick={() => setSel(i)} aria-pressed={sel === i}
            className={`rounded-xl border px-2 py-2 text-left transition ${RATING_TILE[x.rating]} ${sel === i ? "ring-2 ring-amber-600" : "hover:brightness-95"}`}>
            <div className="text-sm font-semibold text-stone-900">{lang === "en" ? `${x.label.slice(0, 3)} ${x.label.split(" ")[1]}` : x.label}</div>
            <div className="text-[11px] text-stone-600">{term(x.rating)}</div>
            <div className="mt-1"><Meter rating={x.rating} /></div>
          </button>
        ))}
      </div>

      <article className="space-y-4 rounded-2xl border border-amber-200 bg-white/90 p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-lg font-semibold text-amber-900">{m.label}</h3>
          <div className="flex items-center gap-2">
            <Meter rating={m.rating} />
            <span className={`rounded-full px-3 py-0.5 text-sm font-medium ${RATING_STYLE[m.rating]}`}>{term(m.rating)}</span>
          </div>
        </div>
        <p className="text-sm leading-relaxed text-stone-800">{m.summary}</p>
        <div className="flex flex-wrap gap-2 text-xs">
          {m.dasha.pratyantardashas.map((p) => (
            <span key={p.start} className="rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-stone-700">
              <span className="mr-1 inline-block h-2 w-2 rounded-full align-middle" style={{ background: DASHA_COLOR[p.lord] }} />
              {term(p.md)}/{term(p.ad)}/<b>{term(p.lord)}</b> · {fmtDate(p.start)} – {fmtDate(p.end)}
            </span>
          ))}
        </div>

        <div className="grid gap-3 md:grid-cols-2">
          {AREA_ORDER.map((k) => <AreaCard key={k} a={m.areas[k]} />)}
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-stone-500">{t("keyDates")}</h4>
            {m.key_dates.length === 0 ? <p className="text-sm text-stone-500">{t("noKeyDates")}</p> : (
              <ul className="space-y-1 text-sm">
                {m.key_dates.map((d, i) => (
                  <li key={i} className="flex gap-3">
                    <span className="w-14 shrink-0 font-mono text-stone-500">{fmtDate(d.at).slice(0, 5)}</span>
                    <span className="text-stone-800">{d.text}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div>
            <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-stone-500">{t("upaya")}</h4>
            {m.remedies.length === 0 ? <p className="text-sm text-stone-500">{t("noRemedy")}</p> : (
              <ul className="space-y-2 text-sm">
                {m.remedies.map((r, i) => (
                  <li key={i} className="rounded-lg border border-amber-100 bg-amber-50/50 px-3 py-2">
                    <div className="text-stone-900"><b>{term(r.graha)}:</b> {r.text}</div>
                    <div className="text-xs text-stone-500">{t("why")} {r.why}</div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </article>
      <p className="text-xs text-stone-500">{method}</p>
    </div>
  );
}
