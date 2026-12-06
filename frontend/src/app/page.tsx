"use client";

import { useEffect, useRef, useState } from "react";
import { BirthForm } from "@/components/BirthForm";
import { DashaTimeline } from "@/components/DashaTimeline";
import { MonthlyPredictions } from "@/components/MonthlyPredictions";
import { NarrativePanel, Predictions } from "@/components/Predictions";
import { AshtakavargaTable, AvakhadaCard, BirthSummary, Card, PanchangCard, PlanetTable, TransitTable } from "@/components/Tables";
import { divisionalModel, KundliChart, transitModel, type ChartStyle } from "@/components/charts/KundliChart";
import { downloadPdf, getConfig, getKundli, PdfUnavailableError } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";
import { LanguageSelect, useI18n } from "@/lib/i18n";
import type { BirthInput, KundliResponse } from "@/lib/types";
import { CREATOR } from "@/lib/brand";

export default function Home() {
  const [style, setStyle] = useState<ChartStyle>("north");
  const [data, setData] = useState<KundliResponse | null>(null);
  const [input, setInput] = useState<BirthInput | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [llm, setLlm] = useState<string | null>(null);
  const [pdfBusy, setPdfBusy] = useState(false);
  const { lang, t, term, sign } = useI18n();
  const shownLang = useRef(lang);

  useEffect(() => {
    getConfig().then((c) => setLlm(c.llm_provider)).catch(() => setLlm(null));
  }, []);

  // Prediction text is written by the server in the chosen language, so a
  // language switch re-fetches the same chart.
  useEffect(() => {
    if (!input || shownLang.current === lang) return;
    shownLang.current = lang;
    let live = true;
    setLoading(true);
    getKundli(input, lang)
      .then((d) => live && setData(d))
      .catch((e) => live && setError((e as Error).message))
      .finally(() => live && setLoading(false));
    return () => { live = false; };
  }, [lang, input]);

  const pdf = async () => {
    if (!input) return;
    setPdfBusy(true);
    setError(null);
    try {
      await downloadPdf(input, lang, style);
    } catch (e) {
      if (e instanceof PdfUnavailableError) {
        setError(t("pdfUnavailableUsePrint"));
        window.print();
      } else setError(t("pdfFailed", { error: (e as Error).message }));
    } finally {
      setPdfBusy(false);
    }
  };

  const submit = async (b: BirthInput) => {
    setLoading(true);
    setError(null);
    try {
      shownLang.current = lang;
      setData(await getKundli(b, lang));
      setInput(b);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const k = data?.kundli;
  const ss = k?.transits.sade_sati;

  return (
    <main className="mx-auto w-full max-w-7xl flex-1 space-y-6 px-4 py-8">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-amber-900">☀ Sunshine Kundli</h1>
          <p className="text-sm text-stone-600">{t("subtitle")}</p>
          <p className="mt-1 text-sm font-medium text-amber-800">Created by {CREATOR}</p>
        </div>
        <div className="flex flex-col items-end gap-1 print:hidden">
          <LanguageSelect />
          {lang !== "en" && <p className="max-w-xs text-right text-[11px] text-stone-500">{t("translationNote")}</p>}
        </div>
      </header>

      <BirthForm loading={loading} chartStyle={style} onChartStyle={setStyle} onSubmit={submit} />
      {error && <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>}

      {k && data && input && (
        <div className="space-y-6" key={k.birth.utc_time + k.birth.place.name + k.meta.node_type}>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <BirthSummary k={k} />
            <button type="button" onClick={pdf} disabled={pdfBusy || loading}
              className="inline-flex items-center gap-2 rounded-lg bg-amber-700 px-4 py-2 text-sm font-semibold text-white shadow hover:bg-amber-800 disabled:opacity-60 print:hidden"
              title={t("pdfHint")}>
              <span aria-hidden>⬇</span>{pdfBusy ? t("preparingPdf") : t("downloadPdf")}
            </button>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            <Card title={`${t("d1")} · ${t("lagnaOf", { sign: sign(k.lagna.sign) })} ${k.lagna.degree_dms}`}>
              <KundliChart style={style} model={divisionalModel(t("d1"), k.charts.D1, k.grahas, true)} />
            </Card>
            <Card title={`${t("d9")} · ${t("lagnaOf", { sign: sign(k.charts.D9.lagna_sign) })}`}>
              <KundliChart style={style} model={divisionalModel(t("d9"), k.charts.D9, k.grahas, false)} />
            </Card>
          </div>
          <p className="-mt-3 text-xs text-stone-500">{t("chartNote")}</p>

          <div className="grid gap-6 lg:grid-cols-[3fr_2fr]">
            <PlanetTable k={k} />
            <PanchangCard k={k} />
          </div>

          <AvakhadaCard k={k} />
          <AshtakavargaTable k={k} />

          <Card title={t("vimshottari")} right={<span className="text-xs text-stone-500">{t("dashaNote")}</span>}>
            <DashaTimeline k={k} />
          </Card>

          <Card title={t("gocharTitle", { sign: sign(k.transits.chandra_lagna) })}
            right={<span className="text-xs text-stone-500">{t("asOf", { when: fmtDateTime(k.transits.as_of_local) })}</span>}>
            <div className="mb-3 flex flex-wrap gap-2 text-sm">
              {ss?.active ? (
                <span className="rounded-full bg-orange-100 px-3 py-1 text-orange-900">{t("sadeSati", { phase: term(ss.phase) })}</span>
              ) : (
                <span className="rounded-full bg-stone-100 px-3 py-1 text-stone-700">{t("noSadeSati")}</span>
              )}
              <span className="rounded-full bg-stone-100 px-3 py-1 text-stone-700">{t("saturnFromMoon", { n: ss?.saturn_house_from_moon ?? "" })}</span>
              {ss?.kantaka_or_ashtama && <span className="rounded-full bg-orange-100 px-3 py-1 text-orange-900">{t("kantakaAshtama")}</span>}
            </div>
            <div className="grid gap-6 md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
              <KundliChart style={style} model={transitModel(k, t("gochar"))} />
              <TransitTable k={k} />
            </div>
          </Card>

          <section className="space-y-3">
            <h2 className="text-xl font-semibold text-amber-900">{t("predictions")}</h2>
            <Predictions interp={data.interpretation} />
          </section>

          <section className="space-y-3">
            <h2 className="text-xl font-semibold text-amber-900">{t("monthly")}</h2>
            <MonthlyPredictions months={data.monthly.months} method={data.monthly.method} />
          </section>

          <Card title={t("aiNarrative")}>
            <NarrativePanel input={input} provider={llm} />
          </Card>
        </div>
      )}

      {!k && !loading && (
        <p className="text-sm text-stone-500">{t("intro")}</p>
      )}
    </main>
  );
}
