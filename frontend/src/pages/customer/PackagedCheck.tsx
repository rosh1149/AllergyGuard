import { useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../../api/client";
import type { PackagedAnalysis } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { PhotoPicker } from "../../components/PhotoPicker";
import { ResultView, StepsList } from "../../components/ResultView";
import { ErrorAlert, Field, Spinner } from "../../components/ui";
import { translateAllergenName, useI18n } from "../../i18n/I18nContext";

export function PackagedCheckPage() {
  const { user } = useAuth();
  const { t } = useI18n();
  const nav = useNavigate();
  const [searchParams] = useSearchParams();
  const [photos, setPhotos] = useState<File[]>([]);
  const [barcode, setBarcode] = useState(() => searchParams.get("barcode") || "");
  const [productName, setProductName] = useState(() => searchParams.get("product") || "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [data, setData] = useState<PackagedAnalysis | null>(null);
  const profileAllergies = [
    ...(user?.allergy_profile?.allergens.map((a) => translateAllergenName(a.code, t, a.name)) ?? []),
    ...(user?.allergy_profile?.custom_allergies ?? []),
  ];

  const submit = (e: FormEvent) => {
    e.preventDefault();
    run(barcode);
  };

  const run = async (code: string) => {
    if (busy) return;
    if (!photos.length && !code.trim() && !productName.trim()) {
      setError(new Error(t("packagedNeedInput")));
      return;
    }
    const fd = new FormData();
    photos.forEach((p) => fd.append("images", p));
    fd.append("barcode", code.trim());
    fd.append("product_name", productName.trim());
    const idemKey =
      typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
        ? crypto.randomUUID()
        : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
    setBusy(true);
    setError(null);
    setData(null);
    try {
      setData(
        await api<PackagedAnalysis>("/analyze/packaged", {
          method: "POST",
          body: fd,
          headers: { "Idempotency-Key": idemKey },
        }),
      );
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page narrow stack">
      <div>
        <h1>{t("packagedTitle")}</h1>
        <p className="muted" style={{ margin: 0 }}>
          {t("packagedSubtitle")}
        </p>
      </div>

      {/* Active Customer Allergens Strip */}
      <section className="card-subtle spread" style={{ padding: "0.65rem 0.9rem", gap: "0.6rem", flexWrap: "wrap" }} aria-label="Active allergy profile">
        <div className="chips" style={{ alignItems: "center" }}>
          <strong style={{ fontSize: "0.88rem" }}>{t("checkingForLabel")}</strong>
          {profileAllergies.length > 0 ? (
            profileAllergies.map((name) => (
              <span key={name} className="chip primary" style={{ fontSize: "0.82rem" }}>{name}</span>
            ))
          ) : (
            <span className="muted" style={{ fontSize: "0.88rem" }}>{t("noAllergiesSet")}</span>
          )}
        </div>
        <Link to="/profile" style={{ fontSize: "0.86rem", fontWeight: 600 }}>
          {t("editAllergiesBtn")}
        </Link>
      </section>

      <div className="photo-guide">
        <img
          src="/images/label-reading.jpg"
          alt="Example of holding a food package in bright, even light so the ingredients panel is sharp and readable"
        />
        <div>
          <strong style={{ display: "block", marginBottom: "0.2rem" }}>{t("photoTipsTitle")}</strong>
          <small className="muted" style={{ display: "block" }}>{t("photoTipsBody")}</small>
          <small className="muted" style={{ display: "block", marginTop: "0.25rem" }}>
            1-3 photos: Front (brand, product &amp; flavour) · Back (ingredients &amp; allergens) · Side (barcode &amp; net weight).
          </small>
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
        <div className="spread" style={{ marginTop: "0.65rem", gap: "0.5rem", flexWrap: "wrap" }}>
          <Link to={`/check/text${productName.trim() ? `?product=${encodeURIComponent(productName.trim())}` : ""}`} style={{ fontSize: "0.88rem", fontWeight: 600 }}>
            {t("orEnterManually")}
          </Link>
          <small className="muted">
            Privacy: Photos are processed in memory and never stored.
          </small>
        </div>
      </form>

      {busy && (
        <div className="card stack-sm">
          <Spinner label={t("packagedBusy")} />
          <small className="muted">
            Validating photos · Scanning barcodes &amp; reading label text · Checking product records &amp; identity · Preparing allergen check
          </small>
        </div>
      )}
      <ErrorAlert error={error} />

      {data && (
        <div className="stack">
          {data.identity_state === "MIXED_PRODUCTS" && (
            <div
              className="card stack-sm"
              role="alert"
              style={{ borderLeft: "4px solid var(--ag-danger)" }}
            >
              <strong>Different products detected — photos were not combined</strong>
              <p className="muted" style={{ margin: 0 }}>
                {data.result.explanation}
              </p>
              {data.detected_products && data.detected_products.length > 0 && (
                <small>
                  <strong>Detected items:</strong> {data.detected_products.join(" · ")}
                </small>
              )}
            </div>
          )}

          {data.targeted_requests && data.targeted_requests.length > 0 && data.identity_state !== "MIXED_PRODUCTS" && (
            <div
              className="card stack-sm"
              role="status"
              style={{
                borderLeft: `4px solid ${data.alert_level === "BLOCKED" ? "var(--ag-danger)" : "var(--ag-warning, #b45309)"}`,
              }}
            >
              <strong>
                {data.alert_level === "BLOCKED" ? "More information needed before relying on this result" : "Please double-check"}
              </strong>
              <ul className="plain" style={{ display: "grid", gap: "0.25rem", margin: 0 }}>
                {data.targeted_requests.map((req, idx) => (
                  <li key={idx}>
                    <small>{req}</small>
                  </li>
                ))}
              </ul>
              <div className="row" style={{ gap: "0.5rem", marginTop: "0.25rem", flexWrap: "wrap" }}>
                <Link
                  to={`/check/text${(data.product?.name || productName) ? `?product=${encodeURIComponent(data.product?.name || productName)}` : ""}`}
                  className="btn small"
                >
                  Enter ingredients manually
                </Link>
              </div>
            </div>
          )}

          {data.images.some((img) => img.issues.length > 0 || img.is_duplicate) && (
            <div className="card stack-sm">
              <strong>Photo quality notes</strong>
              <ul className="plain" style={{ display: "grid", gap: "0.25rem", margin: 0 }}>
                {data.images.map((img, idx) =>
                  img.issues.length > 0 || img.is_duplicate ? (
                    <li key={idx}>
                      <small className="muted">
                        Photo {idx + 1}:{" "}
                        {img.is_duplicate ? "Duplicate image skipped. " : ""}
                        {img.issues.join(" ")}
                      </small>
                    </li>
                  ) : null,
                )}
              </ul>
            </div>
          )}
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

          <ResultView
            result={data.result}
            saved={data.identity_state !== "MIXED_PRODUCTS" && data.result.assessment_id != null}
            kind="packaged"
          />

          {data.label.ingredients_found && (
            <details>
              <summary>{t("ocrTextSummary")}</summary>
              <p className="mono">{data.label.ingredients_text}</p>
              {data.label.raw_text && data.label.raw_text.trim() !== data.label.ingredients_text.trim() && (
                <details style={{ marginTop: "0.4rem" }}>
                  <summary><small className="muted">Raw OCR text (diagnostics)</small></summary>
                  <pre className="mono" style={{ whiteSpace: "pre-wrap", fontSize: "0.78rem" }}>{data.label.raw_text}</pre>
                </details>
              )}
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
                        may_contain_text: (data.label.may_contain_declarations ?? []).join("; "),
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
