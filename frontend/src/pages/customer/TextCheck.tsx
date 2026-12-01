import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import type { AnalysisResult } from "../../api/types";
import { ArrowLeftIcon } from "../../components/Icons";
import { ResultView } from "../../components/ResultView";
import { ErrorAlert, Field, Spinner } from "../../components/ui";

export function TextCheckPage() {
  const [form, setForm] = useState({ product_name: "", ingredients_text: "", may_contain_text: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);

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
          <ArrowLeftIcon size={16} /> Back to home
        </Link>
        <h1>Check an ingredient list</h1>
        <p className="muted" style={{ margin: 0 }}>
          Type or paste the exact ingredients printed on a package or website.
        </p>
      </div>

      <form className="card" onSubmit={submit}>
        <Field label="Product name (optional)">
          <input
            value={form.product_name}
            onChange={(e) => setForm({ ...form, product_name: e.target.value })}
            placeholder="e.g. Oat & Honey Granola"
          />
        </Field>
        <Field
          label="Ingredients"
          required
          hint="Copy the full list as printed, including anything in brackets."
        >
          <textarea
            required
            minLength={2}
            value={form.ingredients_text}
            onChange={(e) => setForm({ ...form, ingredients_text: e.target.value })}
            placeholder="Ingredients: wheat flour, sugar, butter (milk), salt…"
          />
        </Field>
        <Field label="Allergy advice / may contain (optional)">
          <input
            value={form.may_contain_text}
            onChange={(e) => setForm({ ...form, may_contain_text: e.target.value })}
            placeholder="May contain nuts."
          />
        </Field>
        <button className="primary block" disabled={busy}>
          {busy ? "Checking ingredients…" : "Check ingredients"}
        </button>
      </form>

      {busy && <Spinner label="Checking ingredients against your allergies…" />}
      <ErrorAlert error={error} />
      {result && <ResultView result={result} />}
    </div>
  );
}
