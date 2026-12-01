import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { en, type TranslationDict, type TranslationKey } from "./en";
import { hi } from "./hi";
import { mr } from "./mr";

export type Locale = "en" | "mr" | "hi";

const DICTS: Record<Locale, TranslationDict> = { en, mr, hi };
const STORAGE_KEY = "allergyguard.lang";

export const LOCALES: { code: Locale; label: string; nativeLabel: string }[] = [
  { code: "en", label: "English", nativeLabel: "English" },
  { code: "mr", label: "Marathi", nativeLabel: "मराठी" },
  { code: "hi", label: "Hindi", nativeLabel: "हिन्दी" },
];

function initialLocale(): Locale {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === "en" || saved === "mr" || saved === "hi") return saved;
  } catch {
    // Ignore storage errors in private mode
  }
  return "en";
}

interface I18nValue {
  locale: Locale;
  setLocale: (loc: Locale) => void;
  t: (key: TranslationKey, vars?: Record<string, string | number>) => string;
  formatDate: (iso: string | null) => string;
}

const I18nContext = createContext<I18nValue | null>(null);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>(initialLocale);

  const setLocale = useCallback((loc: Locale) => {
    setLocaleState(loc);
    try {
      localStorage.setItem(STORAGE_KEY, loc);
    } catch {
      // Ignore storage errors
    }
  }, []);

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  const t = useCallback(
    (key: TranslationKey, vars?: Record<string, string | number>): string => {
      let text = DICTS[locale][key] ?? en[key];
      if (vars) {
        for (const [k, v] of Object.entries(vars)) {
          text = text.replaceAll(`{${k}}`, String(v));
        }
      }
      return text;
    },
    [locale],
  );

  const formatDate = useCallback(
    (iso: string | null): string => {
      if (!iso) return "";
      const tag = locale === "mr" ? "mr-IN" : locale === "hi" ? "hi-IN" : undefined;
      return new Date(iso).toLocaleString(tag, { dateStyle: "medium", timeStyle: "short" });
    },
    [locale],
  );

  const value = useMemo(() => ({ locale, setLocale, t, formatDate }), [locale, setLocale, t, formatDate]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18nValue {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n must be used inside I18nProvider");
  return ctx;
}

export function LanguageSwitcher({ compact = false }: { compact?: boolean }) {
  const { locale, setLocale, t } = useI18n();
  return (
    <div className={`lang-switch${compact ? " compact" : ""}`} role="group" aria-label={t("languageLabel")}>
      {LOCALES.map((item) => (
        <button
          key={item.code}
          type="button"
          className="lang-btn"
          aria-pressed={locale === item.code}
          aria-label={item.label}
          onClick={() => setLocale(item.code)}
        >
          {item.nativeLabel}
        </button>
      ))}
    </div>
  );
}

/** Pick `prefix_mr` / `prefix_hi` / `prefix_en` from a multilingual backend object with English fallback. */
export function locField(obj: Record<string, unknown>, prefix: string, locale: Locale): string {
  const localized = obj[`${prefix}_${locale}`];
  if (typeof localized === "string" && localized.trim()) return localized;
  const fallback = obj[`${prefix}_en`];
  return typeof fallback === "string" ? fallback : "";
}
