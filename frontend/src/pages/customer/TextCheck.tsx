import { useEffect, useState, type FormEvent } from "react";
import { Link, useLocation } from "react-router-dom";
import { api } from "../../api/client";
import type { AnalysisResult } from "../../api/types";
import { ArrowLeftIcon } from "../../components/Icons";
import { ResultView } from "../../components/ResultView";
import { ErrorAlert, Field, Spinner } from "../../components/ui";
import { useI18n } from "../../i18n/I18nContext";

const EXAMPLES = [
  {
    label: "Biscuit label",
    product: "Digestive Biscuits",
    ingredients: "Wheat flour (55%), palm oil, sugar, wholemeal wheat flour, whey powder (milk), raising agents (E500, E503), salt.",
    mayContain: "May contain tree nuts and soy.",
  },
  {
    label: "Indian snack / masala",
    product: "Masala Sev",
    ingredients: "Gram flour (besan), edible vegetable oil, hing (asafoetida, wheat flour), turmeric, red chilli, salt.",
    mayContain: "Processed in a facility that handles peanuts and cashews.",
  },
  {
    label: "Chocolate bar",
    product: "Milk Chocolate Bar",
    ingredients: "Sugar, cocoa butter, whole milk powder, cocoa mass, soy lecithin, natural vanilla flavouring.",
    mayContain: "May contain hazelnuts and almonds.",
  },
];

export function TextCheckPage() {
  const { t } = useI18n();
  const loc = useLocation();
  const prefill = (loc.state as { product_name?: string; ingredients_text?: string; may_contain_text?: string } | null) ?? null;

  const queryProduct = new URLSearchParams(loc.search).get("product") ?? "";
  const [form, setForm] = useState({
    product_name: prefill?.product_name ?? queryProduct,
    ingredients_text: prefill?.ingredients_text ?? "",
    may_contain_text: prefill?.may_contain_text ?? "",
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);

  useEffect(() => {
    if (prefill?.ingredients_text || prefill?.may_contain_text) {
      setForm((prev) => ({
        ...prev,
        product_name: prefill.product_name ?? prev.product_name,
        ingredients_text: prefill.ingredients_text ?? prev.ingredients_text,
        may_contain_text: prefill.may_contain_text ?? prev.may_contain_text,
      }));
    }
  }, [prefill?.product_name, prefill?.ingredients_text, prefill?.may_contain_text]);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      setResult(await api<AnalysisResult>("/analyze/text", { method: "POST", json: form }));
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page narrow stack">
      <div>
        <Link to="/" className="back-link">
          <ArrowLeftIcon size={16} /> {t("backToHome")}
        </Link>
        <h1>{t("textTitle")}</h1>
        <p className="muted" style={{ margin: 0 }}>
          {t("textSubtitle")}
        </p>
      </div>

      <div className="chips" role="group" aria-label="Quick examples">
        <span className="muted" style={{ fontSize: "0.85rem", alignSelf: "center" }}>Quick examples:</span>
        {EXAMPLES.map((ex) => (
          <button
            key={ex.label}
            type="button"
            className="small"
            onClick={() => {
              setForm({ product_name: ex.product, ingredients_text: ex.ingredients, may_contain_text: ex.mayContain });
              setResult(null);
              setError(null);
            }}
          >
            {ex.label}
          </button>
        ))}
      </div>

      <form className="card" onSubmit={submit}>
        <Field label={t("productNameOptionalLabel")}>
          <input
            value={form.product_name}
            onChange={(e) => setForm({ ...form, product_name: e.target.value })}
            placeholder={t("textProductPlaceholder")}
          />
        </Field>
        <Field label={t("ingredientsLabel")} required hint={t("ingredientsHint")}>
          <textarea
            required
            minLength={2}
            value={form.ingredients_text}
            onChange={(e) => setForm({ ...form, ingredients_text: e.target.value })}
            placeholder={t("ingredientsPlaceholder")}
          />
        </Field>
        <Field label={t("mayContainLabel")}>
          <input
            value={form.may_contain_text}
            onChange={(e) => setForm({ ...form, may_contain_text: e.target.value })}
            placeholder={t("mayContainPlaceholder")}
          />
        </Field>
        <button className="primary block" disabled={busy}>
          {busy ? t("checkingIngredientsBtn") : t("checkIngredientsBtn")}
        </button>
      </form>

      {busy && <Spinner label={t("checkingTextBusy")} />}
      <ErrorAlert error={error} />
      {result && (
        <>
          <ResultView result={result} kind="text" />
          <p className="muted" style={{ fontSize: "0.9rem" }}>
            Unfamiliar ingredient name?{" "}
            <Link to="/tools/hidden-detector">{t("hiddenDetectorTitle")}</Link> or{" "}
            <Link to="/explore/ingredients">{t("exploreIngredientsTitle")}</Link>.
          </p>
        </>
      )}
    </div>
  );
}
