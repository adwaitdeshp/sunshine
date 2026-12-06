"use client";

import { useState } from "react";
import type { MonthPrediction, Tone } from "@/lib/types";
import { DASHA_COLOR, fmtDate } from "@/lib/format";

const MONTH_TONE: Record<MonthPrediction["tone"], string> = {
  favourable: "border-emerald-300 bg-emerald-50 text-emerald-900",
  mixed: "border-stone-200 bg-stone-50 text-stone-800",
  demanding: "border-orange-300 bg-orange-50 text-orange-900",
};
const BADGE: Record<string, string> = {
  favourable: "bg-emerald-100 text-emerald-800", supportive: "bg-emerald-100 text-emerald-800",
  mixed: "bg-stone-100 text-stone-700",
  demanding: "bg-orange-100 text-orange-800", challenging: "bg-orange-100 text-orange-800",
};
const DOT: Record<Tone, string> = { positive: "bg-emerald-500", neutral: "bg-stone-400", challenging: "bg-orange-500" };

export function MonthlyPredictions({ months, method }: { months: MonthPrediction[]; method: string }) {
  const [sel, setSel] = useState(0);
  const m = months[sel];
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-3 gap-2 sm:grid-cols-4 lg:grid-cols-6 xl:grid-cols-12">
        {months.map((x, i) => (
          <button key={x.month} type="button" onClick={() => setSel(i)} aria-pressed={sel === i}
            className={`rounded-xl border px-2 py-2 text-left transition ${MONTH_TONE[x.tone]} ${sel === i ? "ring-2 ring-amber-600" : "hover:brightness-95"}`}>
            <div className="text-sm font-semibold">{x.label.split(" ")[0].slice(0, 3)} {x.label.split(" ")[1]}</div>
            <div className="text-[11px] capitalize opacity-80">{x.tone}</div>
            <div className="mt-1 flex gap-0.5">
              {x.dasha.pratyantardashas.map((p) => (
                <span key={p.start} title={`${p.md}/${p.ad}/${p.lord}`} className="h-1.5 flex-1 rounded-full"
                  style={{ background: DASHA_COLOR[p.lord] }} />
              ))}
            </div>
          </button>
        ))}
      </div>

      <article className="rounded-2xl border border-amber-200 bg-white/90 p-5 shadow-sm">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h3 className="text-lg font-semibold text-amber-900">{m.label}</h3>
          <span className={`rounded-full px-3 py-0.5 text-sm font-medium capitalize ${BADGE[m.tone]}`}>{m.tone}</span>
        </div>
        <p className="mt-1 text-sm text-stone-700">{m.summary}</p>
        <div className="mt-2 flex flex-wrap gap-2 text-xs">
          {m.dasha.pratyantardashas.map((p) => (
            <span key={p.start} className="rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-stone-700">
              <span className="mr-1 inline-block h-2 w-2 rounded-full align-middle" style={{ background: DASHA_COLOR[p.lord] }} />
              {p.md}/{p.ad}/<b>{p.lord}</b> · {fmtDate(p.start)} – {fmtDate(p.end)}
            </span>
          ))}
        </div>

        <div className="mt-4 grid gap-4 lg:grid-cols-2">
          <div>
            <h4 className="mb-2 text-sm font-semibold uppercase tracking-wide text-stone-500">Key influences</h4>
            <ul className="space-y-1.5">
              {m.highlights.map((h, i) => (
                <li key={i} className="text-sm text-stone-800">
                  <div className="flex gap-2">
                    <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${DOT[h.tone]}`} aria-label={h.tone} />
                    <span>{h.text}</span>
                  </div>
                  <div className="ml-4 font-mono text-[11px] text-stone-500">{h.basis}</div>
                </li>
              ))}
            </ul>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {Object.entries(m.areas).map(([key, a]) => (
              <div key={key} className="rounded-xl border border-amber-100 bg-amber-50/40 p-3">
                <div className="mb-1 flex items-center justify-between">
                  <span className="text-sm font-semibold text-amber-900">{a.title}</span>
                  <span className={`rounded-full px-2 py-0.5 text-[11px] capitalize ${BADGE[a.outlook]}`}>{a.outlook}</span>
                </div>
                <ul className="space-y-1">
                  {a.factors.map((f, i) => (
                    <li key={i} className="flex gap-1.5 text-xs text-stone-700" title={f.basis}>
                      <span className={`mt-1 h-1.5 w-1.5 shrink-0 rounded-full ${DOT[f.tone]}`} />
                      <span>{f.text}</span>
                    </li>
                  ))}
                  {a.factors.length === 0 && <li className="text-xs text-stone-500">No major transit on this area.</li>}
                </ul>
              </div>
            ))}
          </div>
        </div>
      </article>
      <p className="text-xs text-stone-500">{method}</p>
    </div>
  );
}
