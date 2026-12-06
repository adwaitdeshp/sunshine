import type { BirthInput, KundliResponse, PlaceResult } from "./types";

async function asJson<T>(r: Response): Promise<T> {
  if (!r.ok) {
    let detail = `${r.status} ${r.statusText}`;
    try {
      const body = await r.json();
      if (typeof body.detail === "string") detail = body.detail;
      else if (Array.isArray(body.detail))
        detail = body.detail.map((d: { msg: string }) => d.msg.replace(/^Value error, /, "")).join("; ");
    } catch {
      /* keep status text */
    }
    throw new Error(detail);
  }
  return r.json() as Promise<T>;
}

export async function searchPlaces(q: string, signal?: AbortSignal): Promise<PlaceResult[]> {
  const r = await fetch(`/api/places?q=${encodeURIComponent(q)}&limit=8`, { signal });
  return (await asJson<{ results: PlaceResult[] }>(r)).results;
}

export async function getKundli(input: BirthInput, lang = "en"): Promise<KundliResponse> {
  const r = await fetch("/api/kundli", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...input, lang }),
  });
  return asJson<KundliResponse>(r);
}

export class PdfUnavailableError extends Error {}

/** Full report as a PDF (rendered on the server with Indic fonts and the
 * "Created by Adwait Deshpande" watermark). Triggers a file download. */
export async function downloadPdf(input: BirthInput, lang: string, chartStyle: string): Promise<void> {
  const r = await fetch("/api/pdf", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...input, lang, chart_style: chartStyle }),
  });
  if (r.status === 503) throw new PdfUnavailableError("unavailable");
  if (!r.ok) await asJson(r);
  const blob = await r.blob();
  const name = /filename="([^"]+)"/.exec(r.headers.get("Content-Disposition") ?? "")?.[1] ?? "sunshine-kundli.pdf";
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30_000);
}

export async function getConfig(): Promise<{ llm_provider: string | null; goatcounter?: string | null }> {
  return asJson(await fetch("/api/config"));
}

export async function getNarrative(input: BirthInput): Promise<{ provider: string; model: string; markdown: string }> {
  const r = await fetch("/api/narrative", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  return asJson(r);
}
