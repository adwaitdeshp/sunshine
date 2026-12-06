import type { Graha, GrahaName } from "./types";

export const GRAHA_ABBR: Record<GrahaName, string> = {
  Sun: "Su", Moon: "Mo", Mars: "Ma", Mercury: "Me", Jupiter: "Ju",
  Venus: "Ve", Saturn: "Sa", Rahu: "Ra", Ketu: "Ke",
};

export const GRAHA_COLOR: Record<GrahaName, string> = {
  Sun: "#c2410c", Moon: "#475569", Mars: "#b91c1c", Mercury: "#15803d", Jupiter: "#a16207",
  Venus: "#be185d", Saturn: "#1e40af", Rahu: "#4b5563", Ketu: "#6b21a8",
};

export const DASHA_COLOR: Record<string, string> = {
  Ketu: "#a78bfa", Venus: "#f9a8d4", Sun: "#fdba74", Moon: "#cbd5e1", Mars: "#fca5a5",
  Rahu: "#9ca3af", Jupiter: "#fde047", Saturn: "#93c5fd", Mercury: "#86efac",
};

export const SIGN_SHORT = [
  "Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis",
];

/** "Vrishabha (Taurus)" -> "Taurus" */
export function signEnglish(sign: string): string {
  const m = sign.match(/\(([^)]+)\)/);
  return m ? m[1] : sign;
}

/** "Vrishabha (Taurus)" -> "Vrishabha" */
export function signSanskrit(sign: string): string {
  return sign.split(" (")[0];
}

/** Short degree for chart cells: 7°44'34" -> 7°44' */
export function shortDeg(dms: string): string {
  return dms.replace(/'\d+"$/, "'");
}

export function grahaFlags(g: Graha): string {
  const f: string[] = [];
  if (g.retrograde && g.graha !== "Rahu" && g.graha !== "Ketu") f.push("R");
  if (g.combustion?.is_combust) f.push("c");
  return f.join("");
}

/** Dates from the backend are ISO strings with the birth place's offset. Show
 * the wall-clock date/time as given (no browser timezone conversion). */
export function fmtDate(iso: string): string {
  const [d] = iso.split("T");
  const [y, m, day] = d.split("-");
  return `${day}/${m}/${y}`;
}

export function fmtDateTime(iso: string): string {
  const [d, t] = iso.split("T");
  const [y, m, day] = d.split("-");
  return `${day}/${m}/${y} ${t.slice(0, 8)}`;
}

export function fmtTime(iso: string): string {
  return iso.split("T")[1].slice(0, 8);
}

export function toMs(iso: string): number {
  return new Date(iso).getTime();
}
