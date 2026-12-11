import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import type { AllergyProfile, Feedback } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { AllergenPicker, type AllergySelection } from "../../components/AllergenPicker";
import { FileTextIcon } from "../../components/Icons";
import { Alert, EmptyState, ErrorAlert, Field, Spinner } from "../../components/ui";
import { useI18n } from "../../i18n/I18nContext";

export function ProfilePage() {
  const { user, refresh } = useAuth();
  const { t } = useI18n();
  const [sel, setSel] = useState<AllergySelection>({ allergen_codes: [], custom_allergies: [] });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    const p = user?.allergy_profile;
    if (p) setSel({ allergen_codes: p.allergens.map((a) => a.code), custom_allergies: p.custom_allergies });
  }, [user]);

  const save = async () => {
    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      await api<AllergyProfile>("/me/allergy-profile", { method: "PUT", json: sel });
      await refresh();
      setSaved(true);
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page narrow stack">
      <div>
        <h1>{t("yourAllergiesPageTitle")}</h1>
        <p className="muted" style={{ margin: 0 }}>{t("yourAllergiesPageSubtitle")}</p>
      </div>

      <div className="profile-layout">
        <section className="card">
          <ErrorAlert error={error} />
          {saved && <Alert kind="success">{t("allergiesSavedMsg")}</Alert>}
          <AllergenPicker
            value={sel}
            onChange={(v) => {
              setSel(v);
              setSaved(false);
            }}
          />
          <button
            type="button"
            className="primary"
            style={{ marginTop: "1.1rem" }}
            onClick={save}
            disabled={busy || (sel.allergen_codes.length === 0 && sel.custom_allergies.length === 0)}
          >
            {busy ? t("saving") : t("saveAllergiesBtn")}
          </button>
        </section>

        <div className="stack">
          <section className="card stack-sm">
            <h2>{t("accountSectionTitle")}</h2>
            <p className="muted" style={{ margin: 0 }}>
              {t("signedInAs")} <strong>{user?.full_name}</strong> ({user?.email})
            </p>
            <div>
              <Link to="/account" className="btn small">
                Password, notifications &amp; settings →
              </Link>
            </div>
          </section>

          <YourData />
        </div>
      </div>
    </div>
  );
}

function YourData() {
  const { logout } = useAuth();
  const { t } = useI18n();
  const [password, setPassword] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  const download = async () => {
    setError(null);
    try {
      const data = await api<unknown>("/me/export");
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = "allergyguard-my-data.json";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err);
    }
  };

  const remove = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api("/me", { method: "DELETE", json: { password } });
      logout();
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  };

  return (
    <section className="card">
      <h2>{t("yourDataTitle")}</h2>
      <p className="muted">{t("yourDataDesc")}</p>
      <ErrorAlert error={error} />
      <div className="row">
        <button type="button" onClick={download}>
          {t("downloadDataBtn")}
        </button>
        <button type="button" className="danger" onClick={() => setDeleting(!deleting)}>
          {deleting ? t("cancelDeletionBtn") : t("deleteAccountBtn")}
        </button>
      </div>
      {deleting && (
        <form onSubmit={remove} style={{ marginTop: "1rem", paddingTop: "1rem", borderTop: "1px solid var(--ag-border)" }}>
          <p>{t("deleteAccountWarning")}</p>
          <Field label={t("confirmPasswordLabel")} required>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
            />
          </Field>
          <button className="danger" disabled={busy || !password}>
            {busy ? t("loading") : t("permanentlyDeleteBtn")}
          </button>
        </form>
      )}
    </section>
  );
}

const TYPE_LABELS: Record<string, string> = {
  missing_ingredient: "Missing ingredient",
  incorrect_ingredient: "Incorrect ingredient",
  missing_allergen: "Missing allergen",
  incorrect_allergen: "Incorrect allergen",
  outdated_recipe: "Outdated recipe",
  cross_contact: "Cross-contact",
  other: "Other",
};

const STATUS_LABEL: Record<string, string> = {
  unverified: "Awaiting review",
  clarification_requested: "Question for you",
  confirmed: "Confirmed",
  rejected: "Not accepted",
};

function ClarifyForm({ f, onDone }: { f: Feedback; onDone: () => void }) {
  const { t } = useI18n();
  const [answer, setAnswer] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  const send = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api(`/me/feedback/${f.id}/clarification`, { method: "POST", json: { message: answer } });
      onDone();
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={send} style={{ marginTop: "0.75rem" }}>
      <ErrorAlert error={error} />
      <Field label={t("yourAnswerLabel")} required>
        <textarea
          required
          value={answer}
          onChange={(e) => setAnswer(e.target.value)}
          style={{ minHeight: 80 }}
        />
      </Field>
      <button className="primary small" disabled={busy || !answer.trim()}>
        {busy ? t("sendingBtn") : t("sendAnswerBtn")}
      </button>
    </form>
  );
}

export function MyFeedbackPage() {
  const { t, formatDate } = useI18n();
  const [items, setItems] = useState<Feedback[] | null>(null);
  const [error, setError] = useState<unknown>(null);

  const load = () => {
    api<Feedback[]>("/me/feedback").then(setItems).catch(setError);
  };
  useEffect(load, []);

  return (
    <div className="page narrow stack">
      <div>
        <h1>{t("mySuggestionsTitle")}</h1>
        <p className="muted" style={{ margin: 0 }}>{t("mySuggestionsSubtitle")}</p>
      </div>

      <ErrorAlert error={error} />
      {!items && !error && <Spinner />}

      {items?.length === 0 && (
        <EmptyState
          icon={<FileTextIcon size={24} />}
          title={t("noSuggestionsTitle")}
          description={t("noSuggestionsDesc")}
          action={
            <Link to="/check/restaurant" className="btn primary">
              {t("checkRestaurantBtn")}
            </Link>
          }
        />
      )}

      {items?.map((f) => (
        <article className="card" key={f.id}>
          <div className="spread">
            <strong>{f.menu_item_name}</strong>
            <span
              className={`badge ${
                f.status === "confirmed"
                  ? "ok"
                  : f.status === "rejected"
                    ? "neutral"
                    : f.status === "clarification_requested"
                      ? "o-POSSIBLE_CROSS_CONTACT"
                      : "o-UNKNOWN"
              }`}
            >
              {STATUS_LABEL[f.status] ?? f.status}
            </span>
          </div>
          <p style={{ margin: "0.4rem 0" }}>
            {TYPE_LABELS[f.suggestion_type]}
            {f.ingredient_name && `: ${f.ingredient_name}`}
            {f.allergen_code && ` (${f.allergen_code})`}
          </p>
          {f.message && <p className="muted">&ldquo;{f.message}&rdquo;</p>}
          <small className="muted">{formatDate(f.created_at)}</small>

          {f.clarification_request && (
            <div className="card-subtle" style={{ marginTop: "0.75rem", padding: "0.85rem 1rem" }}>
              <div>
                <strong>{t("restaurantAsks")}</strong> {f.clarification_request}
              </div>
              {f.clarification_response && (
                <div style={{ marginTop: "0.3rem" }}>
                  <strong>{t("youAnswered")}</strong> {f.clarification_response}
                </div>
              )}
            </div>
          )}

          {f.status === "clarification_requested" && <ClarifyForm f={f} onDone={load} />}

          {f.decision_note && f.status !== "clarification_requested" && (
            <p style={{ marginTop: "0.5rem", marginBottom: 0 }}>
              <small>{f.decision_note}</small>
            </p>
          )}
          {f.resulting_version_number && (
            <p style={{ margin: "0.35rem 0 0" }}>
              <small className="ok-text">v{f.resulting_version_number}</small>
            </p>
          )}
        </article>
      ))}
    </div>
  );
}
