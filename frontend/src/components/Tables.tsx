import type { Kundli } from "@/lib/types";
import { fmtDateTime, fmtTime, SIGN_SHORT, signEnglish, signSanskrit } from "@/lib/format";
import { useI18n } from "@/lib/i18n";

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
  const { t, term } = useI18n();
  const p = k.panchang;
  const ends = (iso: string) => t("ends", { when: fmtDateTime(iso) });
  const rows: [string, React.ReactNode][] = [
    [t("vara"), <>
      {term(p.vara.vara)}
      {p.vara.birth_before_civil_midnight_rollover && (
        <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-xs text-amber-800">
          {t("beforeSunrise", { day: term(p.vara.civil_weekday.split(" ")[0]) })}
        </span>
      )}
    </>],
    [t("tithi"), `${term(p.tithi.paksha)} ${term(p.tithi.name)} (${p.tithi.index}) · ${ends(p.tithi.ends_at)}`],
    [t("nakshatra"), `${t("padaLord", { nak: term(p.nakshatra.name), pada: p.nakshatra.pada, lord: term(p.nakshatra.lord) })} · ${ends(p.nakshatra.ends_at)}`],
    [t("yoga"), `${term(p.yoga.name)} · ${ends(p.yoga.ends_at)}`],
    [t("karana"), `${term(p.karana.name)} · ${ends(p.karana.ends_at)}`],
    [t("sunriseSunset"), `${fmtTime(p.vara.sunrise)} / ${fmtTime(p.vara.sunset)} · ${t("nextSunrise", { when: fmtDateTime(p.vara.next_sunrise) })}`],
  ];
  return (
    <Card title={t("panchangAtBirth")}>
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
  const { t, term } = useI18n();
  const b = k.birth;
  return (
    <div className="grid flex-1 gap-x-6 gap-y-1 text-sm text-stone-700 sm:grid-cols-2 lg:grid-cols-4">
      <div><span className="text-stone-500">{t("local")}:</span> {fmtDateTime(b.local_time)} (UTC{b.utc_offset_hours >= 0 ? "+" : ""}{b.utc_offset_hours})</div>
      <div><span className="text-stone-500">{t("utc")}:</span> {fmtDateTime(b.utc_time)} · JD {b.julian_day_ut.toFixed(5)}</div>
      <div><span className="text-stone-500">{t("place")}:</span> {b.place.name} ({b.place.latitude.toFixed(4)}, {b.place.longitude.toFixed(4)}) {b.place.timezone}</div>
      <div><span className="text-stone-500">{t("ayanamsa")}:</span> {term(k.meta.ayanamsa)} {k.meta.ayanamsa_dms} · {term(k.meta.node_type)}</div>
    </div>
  );
}

function SignCell({ full }: { full: string }) {
  const { lang, term } = useI18n();
  if (lang !== "en") return <>{term(full)}</>;
  return <>{signSanskrit(full)} <span className="text-stone-500">({signEnglish(full)})</span></>;
}

export function PlanetTable({ k }: { k: Kundli }) {
  const { t, term, sign } = useI18n();
  const comb = (d: number, orb: number) => t("fromSun", { d: d.toFixed(2), orb });
  return (
    <Card title={t("planetary")} right={<span className="text-xs text-stone-500">{t("planetNote")}</span>}>
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-amber-100">
          <thead>
            <tr>
              <th className={th}>{t("graha")}</th><th className={th}>{t("rashi")}</th><th className={th}>{t("degree")}</th>
              <th className={th}>{t("house")}</th><th className={th}>{t("nakshatra")}</th><th className={th}>{t("pada")}</th>
              <th className={th}>{t("navamsa")}</th><th className={th}>{t("vakri")}</th><th className={th}>{t("asta")}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-amber-50">
            <tr className="bg-amber-50/60">
              <td className={`${td} font-semibold`}>{term("Lagna")}</td>
              <td className={td}><SignCell full={k.lagna.sign} /></td>
              <td className={`${td} font-mono`}>{k.lagna.degree_dms}</td>
              <td className={td}>1</td>
              <td className={td}>{term(k.lagna.nakshatra.name)}</td>
              <td className={td}>{k.lagna.nakshatra.pada}</td>
              <td className={td}>{sign(k.lagna.navamsa_sign).replace(/^.*\((.+)\)$/, "$1")}</td>
              <td className={td}>–</td><td className={td}>–</td>
            </tr>
            {k.grahas.map((g) => (
              <tr key={g.graha}>
                <td className={`${td} font-semibold`}>{term(g.graha)}</td>
                <td className={td}><SignCell full={g.sign} /></td>
                <td className={`${td} font-mono`}>{g.degree_dms}</td>
                <td className={td}>{g.house}</td>
                <td className={td}>{term(g.nakshatra.name)} <span className="text-stone-400">({term(g.nakshatra.lord)})</span></td>
                <td className={td}>{g.nakshatra.pada}</td>
                <td className={td}>{sign(g.navamsa.sign).replace(/^.*\((.+)\)$/, "$1")}</td>
                <td className={td}>{g.graha === "Rahu" || g.graha === "Ketu" ? <span className="text-stone-400">{t("always")}</span> : g.retrograde ? <span className="font-semibold text-red-700">{t("yes")}</span> : t("no")}</td>
                <td className={td}>
                  {g.combustion ? (
                    g.combustion.is_combust
                      ? <span className="font-semibold text-orange-700" title={comb(g.combustion.distance_from_sun, g.combustion.orb)}>{t("yes")} ({g.combustion.distance_from_sun.toFixed(1)}°)</span>
                      : <span title={comb(g.combustion.distance_from_sun, g.combustion.orb)}>{t("no")}</span>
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
  const { t, term, sign } = useI18n();
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full divide-y divide-amber-100">
        <thead>
          <tr>
            <th className={th}>{t("graha")}</th><th className={th}>{t("rashi")}</th><th className={th}>{t("degree")}</th>
            <th className={th}>{t("nakshatra")}</th><th className={th}>{t("fromMoon")}</th><th className={th}>{t("fromLagna")}</th><th className={th}>{t("vakri")}</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-amber-50">
          {k.transits.positions.map((tr) => (
            <tr key={tr.graha}>
              <td className={`${td} font-semibold`}>{term(tr.graha)}</td>
              <td className={td}>{sign(tr.sign).replace(/^.*\((.+)\)$/, "$1")}</td>
              <td className={`${td} font-mono`}>{tr.degree_dms}</td>
              <td className={td}>{term(tr.nakshatra.name)} {tr.nakshatra.pada}</td>
              <td className={td}>{tr.house_from_moon}</td>
              <td className={td}>{tr.house_from_lagna}</td>
              <td className={td}>{tr.graha === "Rahu" || tr.graha === "Ketu" ? "–" : tr.retrograde ? t("yes") : t("no")}</td>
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

const SIGN_EN = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius",
  "Capricorn", "Aquarius", "Pisces"];

export function AshtakavargaTable({ k }: { k: Kundli }) {
  const { lang, t, term } = useI18n();
  const av = k.ashtakavarga;
  const lagna0 = k.lagna.sign_index - 1;
  const houses = Array.from({ length: 12 }, (_, h) => (lagna0 + h) % 12);
  return (
    <Card title={t("ashtakavarga")} right={<span className="text-xs text-stone-500">{t("avNote", { n: av.sav_total })}</span>}>
      <div className="overflow-x-auto">
        <table className="min-w-full text-center text-sm">
          <thead>
            <tr className="border-b border-amber-100">
              <th className={th}>{t("graha")}</th>
              {houses.map((s, h) => (
                <th key={h} className="px-1.5 py-2 text-xs font-semibold text-stone-500">
                  H{h + 1}<div className="font-normal text-stone-400">{lang === "en" ? SIGN_SHORT[s] : term(SIGN_EN[s])}</div>
                </th>
              ))}
              <th className={th}>{t("total")}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-amber-50">
            {Object.entries(av.bav).map(([g, row]) => (
              <tr key={g}>
                <td className="px-3 py-1.5 text-left font-semibold">{term(g)}</td>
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
      <p className="mt-2 text-xs text-stone-500">{t("avHelp")}</p>
    </Card>
  );
}

export function AvakhadaCard({ k }: { k: Kundli }) {
  const { t, term, sign } = useI18n();
  const a = k.avakhada;
  const [paksha, ...tithi] = a.janma_tithi.split(" ");
  const moon = k.grahas.find((g) => g.graha === "Moon");
  const moonHouse = moon ? moon.house : 1;
  const rows: [string, string][] = [
    [t("janmaRashi"), `${sign(a.janma_rashi)} · ${t("lord")} ${term(a.rashi_lord)}`],
    [t("janmaNakshatra"), t("padaLord", { nak: term(a.janma_nakshatra), pada: a.nakshatra_pada, lord: term(a.nakshatra_lord) })],
    [t("janmaTithi"), `${term(paksha)} ${term(tithi.join(" "))}`],
    [t("varna"), term(a.varna)], [t("vashya"), term(a.vashya)], [t("yoni"), term(a.yoni)], [t("gana"), term(a.gana)],
    [t("nadi"), term(a.nadi)], [t("tatva"), term(a.tatva)], [t("paya"), term(a.paya)],
  ];
  return (
    <Card title={t("avakhada")}>
      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-sm md:grid-cols-[auto_1fr_auto_1fr]">
        {rows.map(([l, v]) => (
          <div key={l} className="contents">
            <dt className="text-stone-500">{l}</dt>
            <dd className="font-medium text-stone-900">{v}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-3 text-xs text-stone-500">{t("avBasis", { n: moonHouse })}</p>
    </Card>
  );
}
