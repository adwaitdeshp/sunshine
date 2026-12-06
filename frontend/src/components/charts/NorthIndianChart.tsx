import { CREATOR } from "@/lib/brand";
import { useI18n } from "@/lib/i18n";
import { BodyLabels, type ChartModel } from "./common";

// North Indian (diamond) chart: houses are fixed, signs rotate.
// House 1 is the top central diamond; houses run counter-clockwise.
const S = 400;
const P = {
  TL: [0, 0], T: [200, 0], TR: [400, 0], R: [400, 200], BR: [400, 400],
  B: [200, 400], BL: [0, 400], L: [0, 200], C: [200, 200],
  a: [100, 100], b: [300, 100], c: [300, 300], d: [100, 300],
} as const;
type K = keyof typeof P;

const HOUSES: { poly: K[]; label: [number, number]; sign: [number, number]; perCol: number }[] = [
  { poly: ["T", "b", "C", "a"], label: [200, 92], sign: [200, 178], perCol: 5 },
  { poly: ["TL", "T", "a"], label: [100, 38], sign: [100, 82], perCol: 2 },
  { poly: ["TL", "a", "L"], label: [42, 100], sign: [88, 100], perCol: 6 },
  { poly: ["L", "a", "C", "d"], label: [100, 200], sign: [180, 200], perCol: 5 },
  { poly: ["L", "d", "BL"], label: [42, 300], sign: [88, 300], perCol: 6 },
  { poly: ["BL", "d", "B"], label: [100, 362], sign: [100, 318], perCol: 2 },
  { poly: ["B", "d", "C", "c"], label: [200, 300], sign: [200, 222], perCol: 5 },
  { poly: ["B", "c", "BR"], label: [300, 362], sign: [300, 318], perCol: 2 },
  { poly: ["BR", "c", "R"], label: [358, 300], sign: [312, 300], perCol: 6 },
  { poly: ["R", "c", "C", "b"], label: [300, 200], sign: [220, 200], perCol: 5 },
  { poly: ["R", "b", "TR"], label: [358, 100], sign: [312, 100], perCol: 6 },
  { poly: ["TR", "b", "T"], label: [300, 38], sign: [300, 82], perCol: 2 },
];

export function NorthIndianChart({ model }: { model: ChartModel }) {
  const { t, term } = useI18n();
  return (
    <svg viewBox={`-4 -4 ${S + 8} ${S + 22}`} role="img" aria-label={`${model.title}, North Indian style`}
      className="w-full h-auto select-none">
      <rect x={0} y={0} width={S} height={S} fill="#fffbeb" stroke="#92400e" strokeWidth={2} />
      {HOUSES.map((h, i) => (
        <polygon key={i} points={h.poly.map((k) => P[k].join(",")).join(" ")}
          fill={i === 0 ? "#fef3c7" : "transparent"} stroke="#92400e" strokeWidth={1.5}>
          <title>{`${t("house")} ${i + 1}`}</title>
        </polygon>
      ))}
      {HOUSES.map((h, i) => (
        <g key={`l${i}`}>
          <text x={h.sign[0]} y={h.sign[1]} textAnchor="middle" dominantBaseline="central"
            fontSize={12} fill="#a16207" fontWeight={700}>
            {model.houseSigns[i]}
          </text>
          <BodyLabels bodies={model.houseBodies[i]} cx={h.label[0]} cy={h.label[1]} maxPerCol={h.perCol} size={model.houseBodies[i].length > 4 ? 11 : 13} />
        </g>
      ))}
      <text x={200} y={140} textAnchor="middle" fontSize={10} fill="#b45309" opacity={0.8}>
        {term(model.ascLabel ?? "Asc")}
      </text>
      <text x={S} y={S + 14} textAnchor="end" fontSize={9} fill="#a8a29e">
        Sunshine Kundli · by {CREATOR}
      </text>
    </svg>
  );
}
