import { CREATOR } from "@/lib/brand";
import { useI18n } from "@/lib/i18n";
import { SIGN_SHORT } from "@/lib/format";
import { BodyLabels, type ChartModel } from "./common";

// South Indian (square) chart: signs are fixed, Pisces top-left, running
// clockwise; the Lagna sign is marked with a diagonal and "Asc".
const CELL = 100;
// [col, row] for sign index 0 (Aries) .. 11 (Pisces)
const SIGN_CELL: [number, number][] = [
  [1, 0], [2, 0], [3, 0], [3, 1], [3, 2], [3, 3],
  [2, 3], [1, 3], [0, 3], [0, 2], [0, 1], [0, 0],
];

const SIGN_EN = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius",
  "Capricorn", "Aquarius", "Pisces"];

export function SouthIndianChart({ model }: { model: ChartModel }) {
  const { lang, t, term } = useI18n();
  const signLabel = (s: number) => (lang === "en" ? SIGN_SHORT[s] : term(SIGN_EN[s]));
  const lagnaSign0 = model.houseSigns[0] - 1;
  // Map sign -> bodies via the house that holds that sign.
  const bySign: ChartModel["houseBodies"] = Array.from({ length: 12 }, () => []);
  model.houseSigns.forEach((s, h) => (bySign[s - 1] = model.houseBodies[h]));

  return (
    <svg viewBox="-4 -4 408 422" role="img" aria-label={`${model.title}, South Indian style`}
      className="w-full h-auto select-none">
      <rect x={0} y={0} width={400} height={400} fill="#fffbeb" stroke="#92400e" strokeWidth={2} />
      {SIGN_CELL.map(([c, r], s) => {
        const x = c * CELL, y = r * CELL;
        const house = ((s - lagnaSign0 + 12) % 12) + 1;
        const isLagna = s === lagnaSign0;
        return (
          <g key={s}>
            <rect x={x} y={y} width={CELL} height={CELL} fill={isLagna ? "#fef3c7" : "transparent"}
              stroke="#92400e" strokeWidth={1.5}>
              <title>{`${term(SIGN_EN[s])} · ${t("house")} ${house}`}</title>
            </rect>
            {isLagna && <line x1={x} y1={y + 22} x2={x + 22} y2={y} stroke="#b45309" strokeWidth={1.5} />}
            {isLagna && (
              <text x={x + 26} y={y + 12} fontSize={10} fill="#b45309" fontWeight={700}>
                {term(model.ascLabel ?? "Asc")}
              </text>
            )}
            <text x={x + CELL - 6} y={y + 14} textAnchor="end" fontSize={10} fill="#a16207">
              {signLabel(s)}
            </text>
            <text x={x + CELL - 6} y={y + CELL - 6} textAnchor="end" fontSize={9} fill="#a8a29e">
              {house}
            </text>
            <BodyLabels bodies={bySign[s]} cx={x + CELL / 2 - 4} cy={y + CELL / 2 + 4} maxPerCol={5}
              size={bySign[s].length > 4 ? 11 : 13} />
          </g>
        );
      })}
      <rect x={CELL} y={CELL} width={CELL * 2} height={CELL * 2} fill="#fff7ed" stroke="#92400e" strokeWidth={1.5} />
      <text x={200} y={196} textAnchor="middle" fontSize={16} fill="#78350f" fontWeight={700}>
        {model.title}
      </text>
      <text x={200} y={218} textAnchor="middle" fontSize={11} fill="#a16207">
        {t("south")}
      </text>
      <text x={400} y={414} textAnchor="end" fontSize={9} fill="#a8a29e">
        Sunshine Kundli · by {CREATOR}
      </text>
    </svg>
  );
}
