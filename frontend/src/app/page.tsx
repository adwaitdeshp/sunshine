"use client";

import { useEffect, useState } from "react";
import { BirthForm } from "@/components/BirthForm";
import { DashaTimeline } from "@/components/DashaTimeline";
import { MonthlyPredictions } from "@/components/MonthlyPredictions";
import { NarrativePanel, Predictions } from "@/components/Predictions";
import { AshtakavargaTable, AvakhadaCard, BirthSummary, Card, PanchangCard, PlanetTable, TransitTable } from "@/components/Tables";
import { divisionalModel, KundliChart, transitModel, type ChartStyle } from "@/components/charts/KundliChart";
import { getConfig, getKundli } from "@/lib/api";
import { fmtDateTime, signEnglish } from "@/lib/format";
import type { BirthInput, KundliResponse } from "@/lib/types";
import { CREATOR } from "@/lib/brand";

export default function Home() {
  const [style, setStyle] = useState<ChartStyle>("north");
  const [data, setData] = useState<KundliResponse | null>(null);
  const [input, setInput] = useState<BirthInput | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [llm, setLlm] = useState<string | null>(null);

  useEffect(() => {
    getConfig().then((c) => setLlm(c.llm_provider)).catch(() => setLlm(null));
  }, []);

  const submit = async (b: BirthInput) => {
    setLoading(true);
    setError(null);
    try {
      setData(await getKundli(b));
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
      <header className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-amber-900">☀ Sunshine Kundli</h1>
          <p className="text-sm text-stone-600">
            Vedic birth chart · Swiss Ephemeris, sidereal Lahiri, whole sign houses
          </p>
          <p className="mt-1 text-sm font-medium text-amber-800">Created by {CREATOR}</p>
        </div>
      </header>

      <BirthForm loading={loading} chartStyle={style} onChartStyle={setStyle} onSubmit={submit} />
      {error && <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>}

      {k && data && input && (
        <div className="space-y-6" key={k.birth.utc_time + k.birth.place.name + k.meta.node_type}>
          <BirthSummary k={k} />

          <div className="grid gap-6 md:grid-cols-2">
            <Card title={`D1 Rashi · ${signEnglish(k.lagna.sign)} Lagna ${k.lagna.degree_dms}`}>
              <KundliChart style={style} model={divisionalModel("D1 Rashi", k.charts.D1, k.grahas, true)} />
            </Card>
            <Card title={`D9 Navamsa · ${signEnglish(k.charts.D9.lagna_sign)} Lagna`}>
              <KundliChart style={style} model={divisionalModel("D9 Navamsa", k.charts.D9, k.grahas, false)} />
            </Card>
          </div>
          <p className="-mt-3 text-xs text-stone-500">
            Numbers in North Indian cells are rashi numbers (1 = Aries). Superscript R = vakri (retrograde), c = asta (combust).
          </p>

          <div className="grid gap-6 lg:grid-cols-[3fr_2fr]">
            <PlanetTable k={k} />
            <PanchangCard k={k} />
          </div>

          <AvakhadaCard k={k} />
          <AshtakavargaTable k={k} />

          <Card title="Vimshottari Dasha" right={<span className="text-xs text-stone-500">365.25-day years · red marks the current period</span>}>
            <DashaTimeline k={k} />
          </Card>

          <Card title={`Gochar (transits) from Chandra Lagna · ${signEnglish(k.transits.chandra_lagna)}`}
            right={<span className="text-xs text-stone-500">as of {fmtDateTime(k.transits.as_of_local)}</span>}>
            <div className="mb-3 flex flex-wrap gap-2 text-sm">
              {ss?.active ? (
                <span className="rounded-full bg-orange-100 px-3 py-1 text-orange-900">Sade Sati: {ss.phase}</span>
              ) : (
                <span className="rounded-full bg-stone-100 px-3 py-1 text-stone-700">No Sade Sati</span>
              )}
              <span className="rounded-full bg-stone-100 px-3 py-1 text-stone-700">Saturn {ss?.saturn_house_from_moon} from Moon</span>
              {ss?.kantaka_or_ashtama && <span className="rounded-full bg-orange-100 px-3 py-1 text-orange-900">Kantaka/Ashtama Shani</span>}
            </div>
            <div className="grid gap-6 md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
              <KundliChart style={style} model={transitModel(k)} />
              <TransitTable k={k} />
            </div>
          </Card>

          <section className="space-y-3">
            <h2 className="text-xl font-semibold text-amber-900">Predictions (Parashari rules)</h2>
            <Predictions interp={data.interpretation} />
          </section>

          <section className="space-y-3">
            <h2 className="text-xl font-semibold text-amber-900">Monthly predictions (next 12 months)</h2>
            <MonthlyPredictions months={data.monthly.months} method={data.monthly.method} />
          </section>

          <Card title="AI narrative (optional)">
            <NarrativePanel input={input} provider={llm} />
          </Card>
        </div>
      )}

      {!k && !loading && (
        <p className="text-sm text-stone-500">
          Enter birth details to calculate the chart. Positions, panchang and dashas are computed on the server with
          Swiss Ephemeris; this page only renders them.
        </p>
      )}
    </main>
  );
}
