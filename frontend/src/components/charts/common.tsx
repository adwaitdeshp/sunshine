import type { Graha, GrahaName } from "@/lib/types";
import { GRAHA_ABBR, GRAHA_COLOR, grahaFlags, shortDeg } from "@/lib/format";
import { useI18n } from "@/lib/i18n";

/** One body to draw inside a chart cell. All values come from engine JSON. */
export interface ChartBody {
  name: GrahaName;
  degree?: string; // shown in D1 / transit charts, omitted in D9
  flags?: string; // "R", "c"
}

export interface ChartModel {
  title: string;
  /** Rashi number (1..12) in each house, index 0 = house 1. */
  houseSigns: number[];
  /** Bodies in each house, index 0 = house 1. */
  houseBodies: ChartBody[][];
  ascLabel?: string;
}

export function bodiesFor(names: GrahaName[], byName: Map<GrahaName, Graha>, withDegree: boolean): ChartBody[] {
  return names.map((n) => {
    const g = byName.get(n);
    return {
      name: n,
      degree: withDegree && g ? shortDeg(g.degree_dms) : undefined,
      flags: g ? grahaFlags(g) : undefined,
    };
  });
}

/** Stacked planet labels centred on (cx, cy). */
export function BodyLabels({ bodies, cx, cy, maxPerCol = 4, size = 13 }: {
  bodies: ChartBody[]; cx: number; cy: number; maxPerCol?: number; size?: number;
}) {
  const { term } = useI18n();
  if (!bodies.length) return null;
  const cols = Math.ceil(bodies.length / maxPerCol);
  const perCol = Math.ceil(bodies.length / cols);
  const colW = bodies.some((b) => b.degree) ? size * 4.2 : size * 2.4;
  const lineH = size + 3;
  return (
    <g>
      {bodies.map((b, i) => {
        const col = Math.floor(i / perCol);
        const row = i % perCol;
        const rowsInCol = Math.min(perCol, bodies.length - col * perCol);
        const x = cx + (col - (cols - 1) / 2) * colW;
        const y = cy + (row - (rowsInCol - 1) / 2) * lineH;
        return (
          <text key={b.name} x={x} y={y} textAnchor="middle" dominantBaseline="central"
            fontSize={size} fill={GRAHA_COLOR[b.name]} fontWeight={600}>
            <title>{`${term(b.name)}${b.degree ? ` ${b.degree}` : ""}${b.flags?.includes("R") ? ` ${term("retrograde")}` : ""}${b.flags?.includes("c") ? ` ${term("combust")}` : ""}`}</title>
            {term(GRAHA_ABBR[b.name])}
            {b.flags ? <tspan fontSize={size * 0.7} dy={-4}>{b.flags.split("").map((f) => term(f)).join("")}</tspan> : null}
            {b.degree ? (
              <tspan fontSize={size * 0.72} fontWeight={400} fill="#57534e" dy={b.flags ? 4 : 0} dx={2}>
                {b.degree}
              </tspan>
            ) : null}
          </text>
        );
      })}
    </g>
  );
}
