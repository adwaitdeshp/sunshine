"use client";

import { useState } from "react";
import { getNarrative } from "@/lib/api";
import type { BirthInput, Interpretation, Tone } from "@/lib/types";
import { Card } from "./Tables";
import { RATING_STYLE } from "./MonthlyPredictions";

const TONE_STYLE: Record<Tone, string> = {
  positive: "border-emerald-300 bg-emerald-50",
  neutral: "border-stone-200 bg-stone-50",
  challenging: "border-orange-300 bg-orange-50",
};
const TONE_DOT: Record<Tone, string> = {
  positive: "bg-emerald-500", neutral: "bg-stone-400", challenging: "bg-orange-500",
};
const OUTLOOK: Record<string, string> = {
  supportive: "bg-emerald-100 text-emerald-800",
  mixed: "bg-stone-100 text-stone-700",
  challenging: "bg-orange-100 text-orange-800",
};

export function Predictions({ interp }: { interp: Interpretation }) {
  const [openId, setOpenId] = useState<string>(interp.sections[0]?.id);
  return (
    <div className="space-y-6">
      <div className="grid gap-4 lg:grid-cols-2">
        {interp.sections.map((s) => {
          const open = openId === s.id;
          return (
            <article key={s.id} className="rounded-2xl border border-amber-200 bg-white/90 p-5 shadow-sm">
              <button type="button" className="flex w-full items-start justify-between gap-3 text-left"
                onClick={() => setOpenId(open ? "" : s.id)} aria-expanded={open}>
                <div>
                  <h3 className="text-base font-semibold text-amber-900">{s.title}</h3>
                  <p className="mt-1 text-sm text-stone-700">{s.summary}</p>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  {s.rating ? <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${RATING_STYLE[s.rating]}`}>{s.rating}</span> : s.outlook && <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${OUTLOOK[s.outlook]}`}>{s.outlook}</span>}
                  <span className="text-stone-400">{open ? "−" : "+"}</span>
                </div>
              </button>
              {open && (
                <ul className="mt-4 space-y-2">
                  {s.factors.map((f, i) => (
                    <li key={i} className={`rounded-lg border px-3 py-2 ${TONE_STYLE[f.tone]}`}>
                      <div className="flex gap-2 text-sm text-stone-900">
                        <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${TONE_DOT[f.tone]}`} aria-label={f.tone} />
                        <span>{f.text}</span>
                      </div>
                      <div className="ml-4 mt-1 font-mono text-[11px] text-stone-500">{f.basis}</div>
                    </li>
                  ))}
                </ul>
              )}
            </article>
          );
        })}
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Yogas detected">
          {interp.yogas.length === 0 ? <p className="text-sm text-stone-500">No classical yogas from the rule set.</p> : (
            <ul className="space-y-2">
              {interp.yogas.map((y, i) => (
                <li key={i} className={`rounded-lg border px-3 py-2 text-sm ${TONE_STYLE[y.tone]}`}>
                  <b>{y.name}</b>: {y.text}
                  <div className="mt-0.5 font-mono text-[11px] text-stone-500">{y.basis}</div>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card title="Graha strength (heuristic)" right={<span className="text-xs text-stone-500">dignity, house, combustion, D9</span>}>
          <table className="min-w-full text-sm">
            <tbody className="divide-y divide-amber-50">
              {interp.strengths.map((s) => (
                <tr key={s.graha}>
                  <td className="py-1.5 pr-2 font-semibold">{s.graha}</td>
                  <td className="py-1.5 pr-2 text-stone-700">{s.dignity}</td>
                  <td className="py-1.5 pr-2 text-stone-500">H{s.house}{s.houses_owned.length ? ` · rules ${s.houses_owned.join(", ")}` : ""}</td>
                  <td className="py-1.5 text-right">
                    <span className={`rounded px-2 py-0.5 text-xs ${s.label === "strong" || s.label === "good" ? "bg-emerald-100 text-emerald-800" : s.label === "weak" ? "bg-orange-100 text-orange-800" : "bg-stone-100 text-stone-700"}`}>
                      {s.label} ({s.score})
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </div>
      <p className="text-xs text-stone-500">{interp.disclaimer}</p>
    </div>
  );
}

/** Minimal Markdown rendering for the optional LLM narrative (headings, bold, bullets). */
function MiniMarkdown({ text }: { text: string }) {
  const inline = (s: string) =>
    s.split(/(\*\*[^*]+\*\*)/g).map((part, i) =>
      part.startsWith("**") ? <b key={i}>{part.slice(2, -2)}</b> : <span key={i}>{part}</span>);
  return (
    <div className="space-y-2 text-sm leading-relaxed text-stone-800">
      {text.split(/\n{2,}/).map((block, i) => {
        const lines = block.split("\n");
        if (/^#{1,4}\s/.test(lines[0]))
          return (
            <div key={i}>
              <h4 className="mt-3 font-semibold text-amber-900">{lines[0].replace(/^#+\s*/, "")}</h4>
              {lines.slice(1).length > 0 && <p>{inline(lines.slice(1).join(" "))}</p>}
            </div>
          );
        if (lines.every((l) => /^\s*[-*]\s/.test(l)))
          return <ul key={i} className="list-disc pl-5">{lines.map((l, j) => <li key={j}>{inline(l.replace(/^\s*[-*]\s/, ""))}</li>)}</ul>;
        return <p key={i}>{inline(lines.join(" "))}</p>;
      })}
    </div>
  );
}

export function NarrativePanel({ input, provider }: { input: BirthInput; provider: string | null }) {
  const [state, setState] = useState<{ loading: boolean; text?: string; model?: string; error?: string }>({ loading: false });
  if (!provider)
    return (
      <p className="text-sm text-stone-500">
        Optional AI narrative is off. Set <code className="rounded bg-stone-100 px-1">SUNSHINE_LLM_PROVIDER</code> on the
        backend (anthropic or gemini) to enable it. The model only receives the computed chart JSON and the rule-based reading.
      </p>
    );
  return (
    <div className="space-y-3">
      <button type="button" disabled={state.loading}
        onClick={async () => {
          setState({ loading: true });
          try {
            const r = await getNarrative(input);
            setState({ loading: false, text: r.markdown, model: r.model });
          } catch (e) {
            setState({ loading: false, error: (e as Error).message });
          }
        }}
        className="rounded-lg border border-amber-400 bg-amber-50 px-4 py-2 text-sm font-medium text-amber-900 hover:bg-amber-100 disabled:opacity-60">
        {state.loading ? "Writing narrative…" : state.text ? "Regenerate narrative" : `Generate narrative with ${provider}`}
      </button>
      {state.error && <p className="text-sm text-red-700">{state.error}</p>}
      {state.text && (
        <div>
          <MiniMarkdown text={state.text} />
          <p className="mt-2 text-xs text-stone-500">Narrative by {state.model}, grounded in the calculated chart JSON.</p>
        </div>
      )}
    </div>
  );
}
