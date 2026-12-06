"use client";

import type { DivisionalChart, Graha, GrahaName, Kundli, Transit } from "@/lib/types";
import { shortDeg } from "@/lib/format";
import { bodiesFor, type ChartBody, type ChartModel } from "./common";
import { NorthIndianChart } from "./NorthIndianChart";
import { SouthIndianChart } from "./SouthIndianChart";

export type ChartStyle = "north" | "south";

export function divisionalModel(title: string, chart: DivisionalChart, grahas: Graha[], withDegree: boolean): ChartModel {
  const byName = new Map(grahas.map((g) => [g.graha, g] as [GrahaName, Graha]));
  return {
    title,
    houseSigns: chart.houses.map((h) => h.sign_index),
    houseBodies: chart.houses.map((h) => bodiesFor(h.grahas, byName, withDegree)),
  };
}

/** Gochar chart counted from the natal Moon sign (Chandra Lagna), using the
 * engine's `house_from_moon` for each transiting graha. */
export function transitModel(k: Kundli, title = "Gochar"): ChartModel {
  const moon = k.grahas.find((g) => g.graha === "Moon")!;
  const houseSigns = Array.from({ length: 12 }, (_, h) => ((moon.sign_index - 1 + h) % 12) + 1);
  const houseBodies: ChartBody[][] = Array.from({ length: 12 }, () => []);
  k.transits.positions.forEach((t: Transit) => {
    houseBodies[t.house_from_moon - 1].push({
      name: t.graha,
      degree: shortDeg(t.degree_dms),
      flags: t.retrograde && t.graha !== "Rahu" && t.graha !== "Ketu" ? "R" : "",
    });
  });
  return { title, houseSigns, houseBodies, ascLabel: "Moon" };
}

export function KundliChart({ model, style }: { model: ChartModel; style: ChartStyle }) {
  return style === "north" ? <NorthIndianChart model={model} /> : <SouthIndianChart model={model} />;
}
