"use client";

import { useState } from "react";
import type { Kundli, Period } from "@/lib/types";
import { DASHA_COLOR, fmtDate, toMs } from "@/lib/format";
import { useI18n } from "@/lib/i18n";

/** Proportional bar of periods with a "now" marker. Click selects a period. */
function Bar({ periods, selected, onSelect, nowMs, label }: {
  periods: Period[]; selected: number | null; onSelect?: (i: number) => void; nowMs: number; label: string;
}) {
  const t0 = toMs(periods[0].start);
  const t1 = toMs(periods[periods.length - 1].end);
  const nowPct = ((nowMs - t0) / (t1 - t0)) * 100;
  const { lang, t, term } = useI18n();
  return (
    <div>
      <div className="mb-1 text-xs font-medium uppercase tracking-wide text-stone-500">{label}</div>
      <div className="relative flex h-11 w-full overflow-hidden rounded-lg border border-amber-200" role="list">
        {periods.map((p, i) => {
          const w = ((toMs(p.end) - toMs(p.start)) / (t1 - t0)) * 100;
          const isSel = selected === i;
          return (
            <button key={`${p.lord}-${p.start}`} type="button" role="listitem" onClick={() => onSelect?.(i)}
              title={`${term(p.lord)}: ${fmtDate(p.start)} – ${fmtDate(p.end)}${p.active ? ` (${t("current")})` : ""}`}
              style={{ width: `${w}%`, background: DASHA_COLOR[p.lord] }}
              className={`relative h-full min-w-0 border-r border-white/70 text-[11px] font-semibold text-stone-800 transition
                ${onSelect ? "cursor-pointer hover:brightness-95" : "cursor-default"}
                ${isSel ? "ring-2 ring-inset ring-amber-700" : ""} ${p.active ? "outline-2 outline-red-600 -outline-offset-2" : ""}`}>
              <span className="block truncate px-1">{w > 3.5 ? (lang === "en" ? p.lord.slice(0, w > 7 ? 10 : 2) : w > 7 ? term(p.lord) : term(p.lord.slice(0, 2))) : ""}</span>
            </button>
          );
        })}
        {nowPct >= 0 && nowPct <= 100 && (
          <div className="pointer-events-none absolute inset-y-0 w-0.5 bg-red-600" style={{ left: `${nowPct}%` }} aria-hidden />
        )}
      </div>
      <div className="mt-0.5 flex justify-between text-[11px] text-stone-500">
        <span>{fmtDate(periods[0].start)}</span><span>{fmtDate(periods[periods.length - 1].end)}</span>
      </div>
    </div>
  );
}

export function DashaTimeline({ k }: { k: Kundli }) {
  const mds = k.dasha.mahadashas;
  const nowMs = toMs(k.meta.computed_at_utc);
  const activeMd = Math.max(0, mds.findIndex((m) => m.active));
  const [mdIdx, setMdIdx] = useState(activeMd);
  const md = mds[mdIdx];
  const activeAd = md.antardashas.findIndex((a) => a.active);
  const [adSel, setAdSel] = useState<{ md: number; ad: number }>({ md: activeMd, ad: Math.max(0, activeAd) });
  const adIdx = adSel.md === mdIdx ? adSel.ad : Math.max(0, activeAd);
  const ad = md.antardashas[adIdx];
  const cur = k.dasha.current;
  const { t, term } = useI18n();

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2 text-sm">
        {(["mahadasha", "antardasha", "pratyantardasha"] as const).map((lvl) => cur[lvl] && (
          <span key={lvl} className="rounded-full border border-red-200 bg-red-50 px-3 py-1 text-red-900">
            <span className="text-red-700">{t(lvl)}</span>: <b>{term(cur[lvl]!.lord)}</b>{" "}
            <span className="text-red-700/80">({fmtDate(cur[lvl]!.start)} – {fmtDate(cur[lvl]!.end)})</span>
          </span>
        ))}
        <span className="rounded-full bg-stone-100 px-3 py-1 text-stone-600">
          {t("balanceAtBirth", { lord: term(k.dasha.balance_at_birth.lord), ymd: k.dasha.balance_at_birth.ymd })}
        </span>
      </div>

      <Bar label={t("mdBar")} periods={mds} selected={mdIdx} nowMs={nowMs}
        onSelect={(i) => setMdIdx(i)} />
      <Bar label={t("adOf", { lord: term(md.lord) })} periods={md.antardashas} selected={adIdx} nowMs={nowMs}
        onSelect={(i) => setAdSel({ md: mdIdx, ad: i })} />
      <Bar label={t("pdOf", { md: term(md.lord), ad: term(ad.lord) })} periods={ad.pratyantardashas} selected={null} nowMs={nowMs} />

      <div className="overflow-x-auto">
        <table className="min-w-full text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wide text-stone-500">
              <th className="px-2 py-1">{term(md.lord)}/{term(ad.lord)}/…</th><th className="px-2 py-1">{t("start")}</th><th className="px-2 py-1">{t("end")}</th>
            </tr>
          </thead>
          <tbody>
            {ad.pratyantardashas.map((p) => (
              <tr key={p.start} className={p.active ? "bg-red-50 font-semibold text-red-900" : "text-stone-800"}>
                <td className="px-2 py-1">
                  <span className="mr-2 inline-block h-2.5 w-2.5 rounded-full align-middle" style={{ background: DASHA_COLOR[p.lord] }} />
                  {term(p.lord)}{p.active && ` · ${t("now")}`}
                </td>
                <td className="px-2 py-1 font-mono">{fmtDate(p.start)}</td>
                <td className="px-2 py-1 font-mono">{fmtDate(p.end)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
