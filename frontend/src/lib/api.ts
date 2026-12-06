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

export async function getKundli(input: BirthInput): Promise<KundliResponse> {
  const r = await fetch("/api/kundli", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  return asJson<KundliResponse>(r);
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
