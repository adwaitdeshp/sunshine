// Shapes of the JSON returned by the FastAPI backend. The frontend only
// renders these values; it never computes astronomical positions.

export type GrahaName =
  | "Sun" | "Moon" | "Mars" | "Mercury" | "Jupiter" | "Venus" | "Saturn" | "Rahu" | "Ketu";

export interface NakshatraInfo {
  index: number;
  name: string;
  pada: number;
  lord: string;
  fraction_elapsed: number;
}

export interface SignBlock {
  sign_index: number; // 1..12
  sign: string;
  sign_lord: string;
  degree: number;
  degree_dms: string;
  longitude: number;
}

export interface Graha extends SignBlock {
  graha: GrahaName;
  house: number;
  nakshatra: NakshatraInfo;
  speed: number;
  retrograde: boolean;
  combustion: { is_combust: boolean; distance_from_sun: number; orb: number } | null;
  navamsa: { sign_index: number; sign: string };
}

export interface ChartHouse {
  house: number;
  sign_index: number;
  sign: string;
  lord: string;
  grahas: GrahaName[];
}

export interface DivisionalChart {
  lagna_sign_index: number;
  lagna_sign: string;
  houses: ChartHouse[];
}

export interface Period {
  lord: string;
  start: string;
  end: string;
  active?: boolean;
}

export interface Antardasha extends Period {
  pratyantardashas: Period[];
}

export interface Mahadasha extends Period {
  years: number;
  antardashas: Antardasha[];
}

export interface Transit extends SignBlock {
  graha: GrahaName;
  nakshatra: NakshatraInfo;
  retrograde: boolean;
  house_from_moon: number;
  house_from_lagna: number;
}

export interface Kundli {
  meta: {
    engine_version: string;
    swisseph_version: string;
    zodiac: string;
    ayanamsa: string;
    ayanamsa_value: number;
    ayanamsa_dms: string;
    house_system: string;
    node_type: string;
    sunrise_mode: string;
    computed_at_utc: string;
  };
  birth: {
    local_time: string;
    utc_time: string;
    utc_offset_hours: number;
    julian_day_ut: number;
    place: { name: string; latitude: number; longitude: number; timezone: string; source: string };
  };
  lagna: SignBlock & { nakshatra: NakshatraInfo; navamsa_sign: string };
  panchang: {
    vara: {
      vara: string;
      sunrise: string;
      sunset: string;
      next_sunrise: string;
      civil_weekday: string;
      birth_before_civil_midnight_rollover: boolean;
    };
    tithi: { index: number; paksha: string; name: string; fraction_elapsed: number; ends_at: string };
    nakshatra: NakshatraInfo & { ends_at: string; pada_ends_at: string };
    yoga: { index: number; name: string; ends_at: string };
    karana: { index: number; name: string; ends_at: string };
  };
  grahas: Graha[];
  charts: { D1: DivisionalChart; D9: DivisionalChart };
  dasha: {
    system: string;
    balance_at_birth: { lord: string; years: number; ymd: string };
    current: { mahadasha?: Period; antardasha?: Period; pratyantardasha?: Period };
    mahadashas: Mahadasha[];
  };
  avakhada: {
    janma_rashi: string; rashi_lord: string; janma_nakshatra: string; nakshatra_pada: number; nakshatra_lord: string;
    janma_tithi: string; varna: string; vashya: string; yoni: string; gana: string; nadi: string; tatva: string;
    paya: string; basis: string;
  };
  ashtakavarga: {
    bav: Record<string, number[]>;
    sav: number[];
    sav_by_house: number[];
    bav_totals: Record<string, number>;
    sav_total: number;
  };
  transits: {
    as_of_local: string;
    chandra_lagna: string;
    positions: Transit[];
    sade_sati: { active: boolean; phase: string | null; kantaka_or_ashtama: boolean; saturn_house_from_moon: number };
  };
}

export type Tone = "positive" | "neutral" | "challenging";

export interface Factor {
  text: string;
  tone: Tone;
  basis: string;
}

export type Rating = "Excellent" | "Good" | "Mixed" | "Testing" | "Difficult";

export interface Section {
  id: string;
  title: string;
  summary: string;
  outlook?: "supportive" | "mixed" | "challenging";
  rating?: Rating;
  factors: Factor[];
}

export interface Interpretation {
  engine: string;
  version: string;
  strengths: {
    graha: GrahaName;
    dignity: string;
    d9_dignity: string;
    score: number;
    label: string;
    notes: string[];
    house: number;
    houses_owned: number[];
  }[];
  yogas: { name: string; tone: Tone; text: string; basis: string }[];
  manglik: { from_lagna: boolean; from_moon: boolean; mitigated_by_dignity: boolean; basis: string };
  sections: Section[];
  disclaimer: string;
}

export interface MonthFactor extends Factor {
  value: number;
}

export interface MonthArea {
  title: string;
  rating: Rating;
  outlook: "supportive" | "mixed" | "challenging";
  score: number;
  summary: string;
  factors: MonthFactor[];
}

export interface MonthPrediction {
  month: string; // YYYY-MM
  label: string;
  rating: Rating;
  tone: "favourable" | "mixed" | "demanding";
  score: number;
  summary: string;
  dasha: {
    mahadasha: string | null;
    antardasha: string | null;
    pratyantardasha: string | null;
    pratyantardashas: { md: string; ad: string; lord: string; start: string; end: string }[];
  };
  areas: Record<"career" | "finance" | "relationships" | "health", MonthArea>;
  key_dates: { at: string; text: string }[];
  remedies: { graha: string; text: string; why: string }[];
}

export interface KundliResponse {
  kundli: Kundli;
  interpretation: Interpretation;
  monthly: { method: string; months: MonthPrediction[] };
  i18n?: { lang: string; terms: Record<string, string> };
}

export interface PlaceResult {
  name: string;
  label: string;
  state: string;
  district: string;
  country: string;
  country_code: string;
  latitude: number;
  longitude: number;
  timezone: string;
  population: number;
  geonameid: number;
}

export interface BirthInput {
  date: string;
  time: string;
  place: { name: string; latitude: number; longitude: number };
  node: "true" | "mean";
  sunrise_mode: "drik" | "hindu";
}
