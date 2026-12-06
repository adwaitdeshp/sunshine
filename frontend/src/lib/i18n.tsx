"use client";

/**
 * Language support for the whole UI.
 *
 * - `t(key, params)` translates fixed UI text (labels, buttons, notes) from the
 *   dictionaries in ./messages.
 * - `term(x)` translates Jyotish names that come from the engine JSON (planets,
 *   signs, nakshatras, tithis, Avakhada values...). Term tables live in the
 *   backend (backend/app/i18n/locales) and are fetched from /api/i18n, so the
 *   website and the PDF always use the same words.
 * - Prediction sentences are written by the backend in the chosen language.
 *
 * Created by Adwait Deshpande.
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { MESSAGES, type MessageKey } from "./messages";

export type Lang = "en" | "hi" | "mr" | "gu" | "bn" | "ta" | "te" | "kn";

export const LANGUAGES: { code: Lang; name: string; english: string }[] = [
  { code: "en", name: "English", english: "English" },
  { code: "hi", name: "हिन्दी", english: "Hindi" },
  { code: "mr", name: "मराठी", english: "Marathi" },
  { code: "gu", name: "ગુજરાતી", english: "Gujarati" },
  { code: "bn", name: "বাংলা", english: "Bengali" },
  { code: "ta", name: "தமிழ்", english: "Tamil" },
  { code: "te", name: "తెలుగు", english: "Telugu" },
  { code: "kn", name: "ಕನ್ನಡ", english: "Kannada" },
];

const STORAGE_KEY = "sunshine.lang";

function fill(s: string, params?: Record<string, string | number>): string {
  return params ? s.replace(/\{(\w+)\}/g, (m, k) => (k in params ? String(params[k]) : m)) : s;
}

interface I18n {
  lang: Lang;
  setLang: (l: Lang) => void;
  t: (key: MessageKey, params?: Record<string, string | number>) => string;
  term: (x: string | null | undefined) => string;
  /** Sign for display: "Vrishabha (Taurus)" in English, "वृषभ" otherwise. */
  sign: (full: string) => string;
}

const Ctx = createContext<I18n | null>(null);

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");
  const [termsByLang, setTermsByLang] = useState<Partial<Record<Lang, Record<string, string>>>>({ en: {} });

  useEffect(() => {
    // Restore the visitor's last choice after hydration (localStorage is browser-only).
    const saved = window.localStorage.getItem(STORAGE_KEY) as Lang | null;
    if (saved && saved !== "en" && LANGUAGES.some((l) => l.code === saved)) {
      queueMicrotask(() => setLangState(saved));
    }
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang;
    if (termsByLang[lang]) return;
    let live = true;
    fetch(`/api/i18n?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : { terms: {} }))
      .then((d: { terms: Record<string, string> }) => {
        if (live) setTermsByLang((m) => ({ ...m, [lang]: d.terms }));
      })
      .catch(() => undefined);
    return () => { live = false; };
  }, [lang, termsByLang]);

  const setLang = useCallback((l: Lang) => {
    setLangState(l);
    window.localStorage.setItem(STORAGE_KEY, l);
  }, []);

  const value = useMemo<I18n>(() => {
    const dict = MESSAGES[lang];
    const terms = termsByLang[lang] ?? {};
    const term = (x: string | null | undefined) => (x ? terms[x] ?? x : "");
    return {
      lang,
      setLang,
      t: (key, params) => fill(dict[key] ?? MESSAGES.en[key], params),
      term,
      sign: (full) => (lang === "en" ? full : term(full)),
    };
  }, [lang, setLang, termsByLang]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useI18n(): I18n {
  const v = useContext(Ctx);
  if (!v) throw new Error("useI18n must be used inside I18nProvider");
  return v;
}

export function LanguageSelect({ className = "" }: { className?: string }) {
  const { lang, setLang, t } = useI18n();
  return (
    <label className={`inline-flex items-center gap-2 text-sm text-stone-700 ${className}`}>
      <span aria-hidden>🌐</span>
      <span className="sr-only">{t("language")}</span>
      <select value={lang} onChange={(e) => setLang(e.target.value as Lang)} aria-label={t("language")}
        className="rounded-lg border border-amber-300 bg-white px-2 py-1.5 text-stone-900 shadow-sm outline-none focus:border-amber-500 focus:ring-2 focus:ring-amber-200">
        {LANGUAGES.map((l) => (
          <option key={l.code} value={l.code}>{l.code === "en" ? l.name : `${l.name} (${l.english})`}</option>
        ))}
      </select>
    </label>
  );
}
