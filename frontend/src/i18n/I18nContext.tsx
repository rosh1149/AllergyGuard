import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { en, type TranslationDict, type TranslationKey } from "./en";
import { hi } from "./hi";
import { mr } from "./mr";

export type Locale = "en" | "mr" | "hi";

const DICTS: Record<Locale, TranslationDict> = { en, mr, hi };
const STORAGE_KEY = "allergyguard.lang";
const GUEST_STORAGE_KEY = "allergyguard.lang.guest";

function userStorageKey(userId: number | null): string {
  return userId != null ? `allergyguard.lang.user.${userId}` : GUEST_STORAGE_KEY;
}

function readStoredLocale(key: string): Locale | null {
  try {
    const saved = localStorage.getItem(key);
    if (saved === "en" || saved === "mr" || saved === "hi") return saved;
  } catch {
    // Ignore storage errors in private mode
  }
  return null;
}

export const LOCALES: { code: Locale; label: string; nativeLabel: string }[] = [
  { code: "en", label: "English", nativeLabel: "English" },
  { code: "mr", label: "Marathi", nativeLabel: "मराठी" },
  { code: "hi", label: "Hindi", nativeLabel: "हिन्दी" },
];

function initialLocale(): Locale {
  return readStoredLocale(STORAGE_KEY) ?? "en";
}

interface I18nValue {
  locale: Locale;
  setLocale: (loc: Locale) => void;
  bindUserLocale: (userId: number | null) => void;
  t: (key: TranslationKey, vars?: Record<string, string | number>) => string;
  formatDate: (iso: string | null) => string;
}

const I18nContext = createContext<I18nValue | null>(null);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>(initialLocale);
  const [boundUserId, setBoundUserId] = useState<number | null>(null);

  const setLocale = useCallback(
    (loc: Locale) => {
      setLocaleState(loc);
      try {
        localStorage.setItem(STORAGE_KEY, loc);
        localStorage.setItem(userStorageKey(boundUserId), loc);
      } catch {
        // Ignore storage errors
      }
    },
    [boundUserId],
  );

  const bindUserLocale = useCallback((userId: number | null) => {
    setBoundUserId(userId);
    const key = userStorageKey(userId);
    const stored = readStoredLocale(key);
    const next: Locale = stored ?? "en";
    setLocaleState(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
      if (!stored && userId != null) {
        localStorage.setItem(key, next);
      }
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

  const value = useMemo(
    () => ({ locale, setLocale, bindUserLocale, t, formatDate }),
    [locale, setLocale, bindUserLocale, t, formatDate],
  );
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

const ALLERGEN_KEY_MAP: Record<string, TranslationKey> = {
  milk: "allergen_milk",
  gluten: "allergen_gluten",
  wheat: "allergen_wheat",
  eggs: "allergen_eggs",
  egg: "allergen_eggs",
  fish: "allergen_fish",
  crustaceans: "allergen_crustaceans",
  tree_nuts: "allergen_tree_nuts",
  "tree nuts": "allergen_tree_nuts",
  peanuts: "allergen_peanuts",
  peanut: "allergen_peanuts",
  soybeans: "allergen_soybeans",
  soy: "allergen_soybeans",
  soya: "allergen_soybeans",
  sesame_seeds: "allergen_sesame_seeds",
  sesame: "allergen_sesame_seeds",
  celery: "allergen_celery",
  mustard: "allergen_mustard",
  lupin: "allergen_lupin",
  molluscs: "allergen_molluscs",
  sulphites: "allergen_sulphites",
};

export function translateAllergenName(
  codeOrName: string,
  t: (key: TranslationKey, vars?: Record<string, string | number>) => string,
  fallbackName?: string,
): string {
  const raw = (codeOrName || "").trim();
  const key = ALLERGEN_KEY_MAP[raw.toLowerCase()];
  if (key) return t(key);
  if (fallbackName) {
    const fKey = ALLERGEN_KEY_MAP[fallbackName.trim().toLowerCase()];
    if (fKey) return t(fKey);
    return fallbackName;
  }
  return raw;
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
