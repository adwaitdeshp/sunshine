import type { Kundli } from "@/lib/types";
import { fmtDateTime, fmtTime, SIGN_SHORT, signEnglish, signSanskrit } from "@/lib/format";

const th = "px-3 py-2 text-left text-xs font-semibold uppercase tracking-wide text-stone-500";
const td = "px-3 py-2 text-sm text-stone-800 whitespace-nowrap";

export function Card({ title, children, right }: { title: string; children: React.ReactNode; right?: React.ReactNode }) {
  return (
    <section className="rounded-2xl border border-amber-200 bg-white/90 p-5 shadow-sm">
      <div className="mb-3 flex items-baseline justify-between gap-3">
        <h2 className="text-lg font-semibold text-amber-900">{title}</h2>
        {right}
      </div>
      {children}
    </section>
  );
}

export function PanchangCard({ k }: { k: Kundli }) {
  const p = k.panchang;
  const rows: [string, React.ReactNode][] = [
    ["Vara", <>
      {p.vara.vara}
      {p.vara.birth_before_civil_midnight_rollover && (
        <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-xs text-amber-800">
          before sunrise · civil day {p.vara.civil_weekday.split(" ")[0]}
        </span>
      )}
    </>],
    ["Tithi", `${p.tithi.paksha} ${p.tithi.name} (${p.tithi.index}) · ends ${fmtDateTime(p.tithi.ends_at)}`],
    ["Nakshatra", `${p.nakshatra.name} pada ${p.nakshatra.pada} (lord ${p.nakshatra.lord}) · ends ${fmtDateTime(p.nakshatra.ends_at)}`],
    ["Yoga", `${p.yoga.name} · ends ${fmtDateTime(p.yoga.ends_at)}`],
    ["Karana", `${p.karana.name} · ends ${fmtDateTime(p.karana.ends_at)}`],
    ["Sunrise / Sunset", `${fmtTime(p.vara.sunrise)} / ${fmtTime(p.vara.sunset)} · next sunrise ${fmtDateTime(p.vara.next_sunrise)}`],
  ];
  return (
    <Card title="Panchang at birth">
      <dl className="grid grid-cols-[8rem_1fr] gap-x-3 gap-y-2 text-sm">
        {rows.map(([k_, v]) => (
          <div key={k_} className="contents">
            <dt className="text-stone-500">{k_}</dt>
            <dd className="text-stone-900">{v}</dd>
          </div>
        ))}
      </dl>
    </Card>
  );
}

export function BirthSummary({ k }: { k: Kundli }) {
  const b = k.birth;
  return (
    <div className="grid gap-x-6 gap-y-1 text-sm text-stone-700 sm:grid-cols-2 lg:grid-cols-4">
      <div><span className="text-stone-500">Local:</span> {fmtDateTime(b.local_time)} (UTC{b.utc_offset_hours >= 0 ? "+" : ""}{b.utc_offset_hours})</div>
      <div><span className="text-stone-500">UTC:</span> {fmtDateTime(b.utc_time)} · JD {b.julian_day_ut.toFixed(5)}</div>
      <div><span className="text-stone-500">Place:</span> {b.place.name} ({b.place.latitude.toFixed(4)}, {b.place.longitude.toFixed(4)}) {b.place.timezone}</div>
      <div><span className="text-stone-500">Ayanamsa:</span> {k.meta.ayanamsa} {k.meta.ayanamsa_dms} · {k.meta.node_type}</div>
    </div>
  );
}

export function PlanetTable({ k }: { k: Kundli }) {
  return (
    <Card title="Planetary positions (D1)" right={<span className="text-xs text-stone-500">Sidereal Lahiri · whole sign houses</span>}>
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-amber-100">
          <thead>
            <tr>
              <th className={th}>Graha</th><th className={th}>Rashi</th><th className={th}>Degree</th>
              <th className={th}>House</th><th className={th}>Nakshatra</th><th className={th}>Pada</th>
              <th className={th}>Navamsa</th><th className={th}>Vakri</th><th className={th}>Asta</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-amber-50">
            <tr className="bg-amber-50/60">
              <td className={`${td} font-semibold`}>Lagna</td>
              <td className={td}>{signSanskrit(k.lagna.sign)} <span className="text-stone-500">({signEnglish(k.lagna.sign)})</span></td>
              <td className={`${td} font-mono`}>{k.lagna.degree_dms}</td>
              <td className={td}>1</td>
              <td className={td}>{k.lagna.nakshatra.name}</td>
              <td className={td}>{k.lagna.nakshatra.pada}</td>
              <td className={td}>{signEnglish(k.lagna.navamsa_sign)}</td>
              <td className={td}>–</td><td className={td}>–</td>
            </tr>
            {k.grahas.map((g) => (
              <tr key={g.graha}>
                <td className={`${td} font-semibold`}>{g.graha}</td>
                <td className={td}>{signSanskrit(g.sign)} <span className="text-stone-500">({signEnglish(g.sign)})</span></td>
                <td className={`${td} font-mono`}>{g.degree_dms}</td>
                <td className={td}>{g.house}</td>
                <td className={td}>{g.nakshatra.name} <span className="text-stone-400">({g.nakshatra.lord})</span></td>
                <td className={td}>{g.nakshatra.pada}</td>
                <td className={td}>{signEnglish(g.navamsa.sign)}</td>
                <td className={td}>{g.graha === "Rahu" || g.graha === "Ketu" ? <span className="text-stone-400">always</span> : g.retrograde ? <span className="font-semibold text-red-700">Yes</span> : "No"}</td>
                <td className={td}>
                  {g.combustion ? (
                    g.combustion.is_combust
                      ? <span className="font-semibold text-orange-700" title={`${g.combustion.distance_from_sun.toFixed(2)}° from Sun, orb ${g.combustion.orb}°`}>Yes ({g.combustion.distance_from_sun.toFixed(1)}°)</span>
                      : <span title={`${g.combustion.distance_from_sun.toFixed(2)}° from Sun, orb ${g.combustion.orb}°`}>No</span>
                  ) : <span className="text-stone-400">–</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

export function TransitTable({ k }: { k: Kundli }) {
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full divide-y divide-amber-100">
        <thead>
          <tr>
            <th className={th}>Graha</th><th className={th}>Rashi</th><th className={th}>Degree</th>
            <th className={th}>Nakshatra</th><th className={th}>From Moon</th><th className={th}>From Lagna</th><th className={th}>Vakri</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-amber-50">
          {k.transits.positions.map((t) => (
            <tr key={t.graha}>
              <td className={`${td} font-semibold`}>{t.graha}</td>
              <td className={td}>{signEnglish(t.sign)}</td>
              <td className={`${td} font-mono`}>{t.degree_dms}</td>
              <td className={td}>{t.nakshatra.name} {t.nakshatra.pada}</td>
              <td className={td}>{t.house_from_moon}</td>
              <td className={td}>{t.house_from_lagna}</td>
              <td className={td}>{t.graha === "Rahu" || t.graha === "Ketu" ? "–" : t.retrograde ? "Yes" : "No"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function binduCls(v: number, good: number, weak: number) {
  return v >= good ? "bg-emerald-50 text-emerald-800 font-semibold" : v <= weak ? "bg-orange-50 text-orange-800" : "text-stone-700";
}

export function AshtakavargaTable({ k }: { k: Kundli }) {
  const av = k.ashtakavarga;
  const lagna0 = k.lagna.sign_index - 1;
  const houses = Array.from({ length: 12 }, (_, h) => (lagna0 + h) % 12);
  return (
    <Card title="Ashtakavarga" right={<span className="text-xs text-stone-500">bindus by house from Lagna · SAV {av.sav_total}</span>}>
      <div className="overflow-x-auto">
        <table className="min-w-full text-center text-sm">
          <thead>
            <tr className="border-b border-amber-100">
              <th className={th}>Graha</th>
              {houses.map((s, h) => (
                <th key={h} className="px-1.5 py-2 text-xs font-semibold text-stone-500">
                  H{h + 1}<div className="font-normal text-stone-400">{SIGN_SHORT[s]}</div>
                </th>
              ))}
              <th className={th}>Total</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-amber-50">
            {Object.entries(av.bav).map(([g, row]) => (
              <tr key={g}>
                <td className="px-3 py-1.5 text-left font-semibold">{g}</td>
                {houses.map((s, h) => <td key={h} className={`px-1.5 py-1.5 ${binduCls(row[s], 5, 2)}`}>{row[s]}</td>)}
                <td className="px-3 py-1.5 text-stone-600">{av.bav_totals[g]}</td>
              </tr>
            ))}
            <tr className="border-t-2 border-amber-200">
              <td className="px-3 py-1.5 text-left font-semibold text-amber-900">SAV</td>
              {av.sav_by_house.map((v, h) => <td key={h} className={`px-1.5 py-1.5 ${binduCls(v, 30, 24)}`}>{v}</td>)}
              <td className="px-3 py-1.5 font-semibold text-amber-900">{av.sav_total}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-xs text-stone-500">SAV 28+ is average; 30+ (green) strengthens a house and transits through it, 24 or fewer (orange) weakens them. In each graha&apos;s own row, 5+ bindus favour its transit through that sign.</p>
    </Card>
  );
}

export function AvakhadaCard({ k }: { k: Kundli }) {
  const a = k.avakhada;
  const rows: [string, string][] = [
    ["Janma Rashi", `${signSanskrit(a.janma_rashi)} (${signEnglish(a.janma_rashi)}) · lord ${a.rashi_lord}`],
    ["Janma Nakshatra", `${a.janma_nakshatra} pada ${a.nakshatra_pada} · lord ${a.nakshatra_lord}`],
    ["Janma Tithi", a.janma_tithi],
    ["Varna", a.varna], ["Vashya", a.vashya], ["Yoni", a.yoni], ["Gana", a.gana],
    ["Nadi", a.nadi], ["Tatva", a.tatva], ["Paya", a.paya],
  ];
  return (
    <Card title="Avakhada Chakra">
      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-sm md:grid-cols-[auto_1fr_auto_1fr]">
        {rows.map(([l, v]) => (
          <div key={l} className="contents">
            <dt className="text-stone-500">{l}</dt>
            <dd className="font-medium text-stone-900">{v}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-3 text-xs text-stone-500">{a.basis}</p>
    </Card>
  );
}
