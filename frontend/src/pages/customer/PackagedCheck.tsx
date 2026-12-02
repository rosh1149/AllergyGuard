import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../../api/client";
import type { PackagedAnalysis } from "../../api/types";
import { ArrowLeftIcon } from "../../components/Icons";
import { PhotoPicker } from "../../components/PhotoPicker";
import { ResultView, StepsList } from "../../components/ResultView";
import { ErrorAlert, Field, Spinner } from "../../components/ui";
import { useI18n } from "../../i18n/I18nContext";

export function PackagedCheckPage() {
  const { t } = useI18n();
  const nav = useNavigate();
  const [photos, setPhotos] = useState<File[]>([]);
  const [barcode, setBarcode] = useState("");
  const [productName, setProductName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [data, setData] = useState<PackagedAnalysis | null>(null);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    run(barcode);
  };

  const run = async (code: string) => {
    if (!photos.length && !code.trim() && !productName.trim()) {
      setError(new Error(t("packagedNeedInput")));
      return;
    }
    const fd = new FormData();
    photos.forEach((p) => fd.append("images", p));
    fd.append("barcode", code.trim());
    fd.append("product_name", productName.trim());
    setBusy(true);
    setError(null);
    setData(null);
    try {
      setData(await api<PackagedAnalysis>("/analyze/packaged", { method: "POST", body: fd }));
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
        <h1>{t("packagedTitle")}</h1>
        <p className="muted" style={{ margin: 0 }}>
          {t("packagedSubtitle")}
        </p>
      </div>

      <div className="photo-guide">
        <img
          src="/images/label-reading.jpg"
          alt="Example of holding a food package in bright, even light so the ingredients panel is sharp and readable"
        />
        <div>
          <strong style={{ display: "block", marginBottom: "0.2rem" }}>{t("photoTipsTitle")}</strong>
          <small className="muted">{t("photoTipsBody")}</small>
        </div>
      </div>

      <form className="card" onSubmit={submit}>
        <Field label={t("step1PhotosLabel")} hint={t("step1PhotosHint")}>
          <PhotoPicker files={photos} onChange={setPhotos} />
        </Field>
        <div className="grid-2">
          <Field label={t("step2BarcodeLabel")} hint={t("step2BarcodeHint")}>
            <input
              inputMode="numeric"
              value={barcode}
              onChange={(e) => setBarcode(e.target.value)}
              placeholder="e.g. 5000159407236"
            />
          </Field>
          <Field label={t("productNameOptionalLabel")} hint={t("productNameOptionalHint")}>
            <input
              value={productName}
              onChange={(e) => setProductName(e.target.value)}
              placeholder={t("productNamePlaceholder")}
            />
          </Field>
        </div>
        <button className="primary block" disabled={busy}>
          {busy ? t("checkingProductBtn") : t("checkProductBtn")}
        </button>
      </form>

      {busy && <Spinner label={t("packagedBusy")} />}
      <ErrorAlert error={error} />

      {data && (
        <div className="stack">
          {data.product && (
            <div className="card">
              <div className="spread">
                <div>
                  <strong>{[data.product.brand, data.product.name].filter(Boolean).join(" ") || data.product.barcode}</strong>
                  {data.product.quantity && <span className="muted"> · {data.product.quantity}</span>}
                  <div>
                    <small className="muted">
                      {data.product.identification_method.replace(/_/g, " ")}
                      {data.product.barcode && ` · ${data.product.barcode}`}
                    </small>
                  </div>
                </div>
                <span className={`badge ${data.product.confident ? "ok" : "o-UNKNOWN"}`}>
                  {data.product.confident ? t("confidentMatch") : t("possibleMatch")}
                </span>
              </div>
            </div>
          )}

          {data.needs_confirmation && data.product_candidates && data.product_candidates.length > 0 && (
            <div className="card">
              <h3>{t("whichProductTitle")}</h3>
              <p className="muted">{t("whichProductDesc")}</p>
              <div className="row">
                {data.product_candidates.map((c) => (
                  <button
                    key={c.barcode}
                    type="button"
                    className="small"
                    onClick={() => {
                      setBarcode(c.barcode);
                      run(c.barcode);
                    }}
                  >
                    {c.name} <small className="muted">({c.barcode})</small>
                  </button>
                ))}
              </div>
            </div>
          )}

          <ResultView result={data.result} />

          {data.label.ingredients_found && (
            <details>
              <summary>{t("ocrTextSummary")}</summary>
              <p className="mono">{data.label.ingredients_text}</p>
              <div className="spread" style={{ marginTop: "0.5rem" }}>
                <small className="muted">
                  {t("readingConfidence")} {Math.round(data.label.confidence * 100)}%
                </small>
                <button
                  type="button"
                  className="small"
                  onClick={() =>
                    nav("/check/text", {
                      state: {
                        product_name: data.product?.name ?? productName,
                        ingredients_text: data.label.ingredients_text,
                      },
                    })
                  }
                >
                  Edit extracted text &amp; re-check
                </button>
              </div>
            </details>
          )}

          {data.label.ai_interpretation && (
            <section className="card stack-sm" style={{ borderLeft: "4px solid var(--ag-primary)" }}>
              <div className="spread">
                <strong>AI-Assisted Ingredient Interpretation</strong>
                <span className="badge neutral">Unverified suggestion</span>
              </div>
              <small className="muted">{data.label.ai_interpretation.unverified_note}</small>
              {data.label.ai_interpretation.suggestions.length > 0 && (
                <ul className="plain" style={{ display: "grid", gap: "0.35rem" }}>
                  {data.label.ai_interpretation.suggestions.map((s, idx) => (
                    <li key={idx}>
                      <small>
                        <code>{s.original_fragment}</code> → <strong>{s.suggested_text}</strong> — {s.reason}
                      </small>
                    </li>
                  ))}
                </ul>
              )}
              {data.label.ai_interpretation.suggested_statement && (
                <div>
                  <small className="muted">Suggested clean list:</small>
                  <p className="mono" style={{ margin: "0.25rem 0" }}>{data.label.ai_interpretation.suggested_statement}</p>
                  <button
                    type="button"
                    className="small primary"
                    onClick={() =>
                      nav("/check/text", {
                        state: {
                          product_name: data.product?.name ?? productName,
                          ingredients_text: data.label.ai_interpretation?.suggested_statement || data.label.ingredients_text,
                        },
                      })
                    }
                  >
                    Confirm &amp; re-check suggested text
                  </button>
                </div>
              )}
            </section>
          )}

          <div className="row">
            <button
              type="button"
              className="small"
              onClick={() => {
                setPhotos([]);
                setBarcode("");
                setProductName("");
                setData(null);
                setError(null);
              }}
            >
              Clear &amp; check another product
            </button>
          </div>

          <StepsList steps={data.steps} />
        </div>
      )}
    </div>
  );
}
