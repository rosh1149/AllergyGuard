import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { TokenResponse } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { AllergenPicker, type AllergySelection } from "../components/AllergenPicker";
import { BrandShieldIcon } from "../components/Icons";
import { ErrorAlert, Field, PasswordInput } from "../components/ui";
import { LanguageSwitcher, useI18n } from "../i18n/I18nContext";

function Brand() {
  const { t } = useI18n();
  return (
    <div className="spread" style={{ marginBottom: "1.25rem" }}>
      <div className="auth-brand" style={{ marginBottom: 0 }}>
        <span className="brand-mark" aria-hidden="true">
          <BrandShieldIcon size={20} />
        </span>
        <span>{t("brandName")}</span>
      </div>
      <LanguageSwitcher compact />
    </div>
  );
}

function AuthAside() {
  const { t } = useI18n();
  return (
    <aside className="auth-aside" aria-label={t("brandName")}>
      <img className="auth-aside-img" src="/images/auth-botanical.jpg" alt="" />
      <div className="auth-aside-content">
        <div className="row" style={{ marginBottom: "1.5rem" }}>
          <span className="brand-mark" style={{ background: "rgba(255,255,255,0.18)" }} aria-hidden="true">
            <BrandShieldIcon size={20} />
          </span>
          <span style={{ fontFamily: "var(--ag-font-display)", fontSize: "1.35rem", fontWeight: 700 }}>
            {t("brandName")}
          </span>
        </div>
        <h1>{t("authTagline")}</h1>
        <p>{t("authDesc")}</p>
      </div>
      <div className="auth-aside-content" style={{ fontSize: "0.9rem", color: "#d7ece6" }}>
        {t("authTrustNote")}
      </div>
    </aside>
  );
}

export function LoginPage() {
  const { login } = useAuth();
  const { t } = useI18n();
  const nav = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const user = await login(email, password);
      nav(
        user.role === "restaurant"
          ? "/dashboard"
          : user.role === "admin"
            ? "/admin"
            : user.role === "reviewer"
              ? "/reviewer"
              : "/"
      );
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-shell">
      <AuthAside />
      <main className="auth-main">
        <div className="auth-card">
          <Brand />
          <form className="card" onSubmit={submit}>
            <h1>{t("loginTitle")}</h1>
            <p className="muted" style={{ marginBottom: "1.1rem" }}>
              {t("loginSubtitle")}
            </p>
            <ErrorAlert error={error} />
            <Field label={t("emailLabel")} required>
              <input
                type="email"
                autoComplete="email"
                required
                placeholder={t("emailPlaceholder")}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </Field>
            <Field label={t("passwordLabel")} required>
              <PasswordInput
                required
                autoComplete="current-password"
                value={password}
                onChange={setPassword}
              />
            </Field>
            <button className="primary block" disabled={busy}>
              {busy ? t("signingInBtn") : t("signInBtn")}
            </button>
            <p style={{ marginTop: "1.1rem", textAlign: "center", fontSize: "0.95rem" }}>
              {t("newHere")} <Link to="/signup">{t("createAccountLink")}</Link> ·{" "}
              <Link to="/signup/restaurant">{t("registerRestaurantLink")}</Link>
            </p>
            {import.meta.env.DEV && (
              <div
                className="card-subtle"
                style={{ marginTop: "0.9rem", padding: "0.75rem 0.9rem", fontSize: "0.84rem" }}
              >
                <strong>{t("demoAccountsNote")}</strong> <code>customer@demo.allergyguard.app</code> /{" "}
                <code>owner@demo.allergyguard.app</code> (<code>Demo1234!</code>)
              </div>
            )}
          </form>
        </div>
      </main>
    </div>
  );
}

export function SignupPage() {
  const { acceptToken } = useAuth();
  const { t } = useI18n();
  const nav = useNavigate();
  const [form, setForm] = useState({ full_name: "", email: "", password: "" });
  const [allergies, setAllergies] = useState<AllergySelection>({ allergen_codes: [], custom_allergies: [] });
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const none = allergies.allergen_codes.length === 0 && allergies.custom_allergies.length === 0;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (none) {
      setError(new Error(t("chooseAtLeastOneAllergy")));
      return;
    }
    setBusy(true);
    setError(null);
    try {
      acceptToken(
        await api<TokenResponse>("/auth/register/customer", {
          method: "POST",
          json: { ...form, allergy_profile: allergies },
        }),
      );
      nav("/");
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-shell">
      <AuthAside />
      <main className="auth-main">
        <div className="auth-card wide">
          <Brand />
          <form className="card" onSubmit={submit}>
            <h1>{t("signupTitle")}</h1>
            <p className="muted">{t("signupSubtitle")}</p>
            <ErrorAlert error={error} />
            <div className="grid-2">
              <Field label={t("yourNameLabel")} required>
                <input
                  required
                  autoComplete="name"
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                />
              </Field>
              <Field label={t("emailLabel")} required>
                <input
                  type="email"
                  required
                  autoComplete="email"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                />
              </Field>
            </div>
            <Field label={t("passwordLabel")} hint={t("passwordHint")} required>
              <PasswordInput
                required
                minLength={8}
                autoComplete="new-password"
                value={form.password}
                onChange={(password) => setForm({ ...form, password })}
              />
            </Field>
            <h2 style={{ marginTop: "0.5rem" }}>{t("yourAllergiesHeading")}</h2>
            <p className="muted">{t("yourAllergiesDesc")}</p>
            <AllergenPicker value={allergies} onChange={setAllergies} />
            <button className="primary block" style={{ marginTop: "1.25rem" }} disabled={busy}>
              {busy ? t("creatingAccountBtn") : t("createAccountBtn")}
            </button>
            <p style={{ marginTop: "1rem", textAlign: "center" }}>
              {t("alreadyHaveAccount")} <Link to="/login">{t("signInBtn")}</Link>
            </p>
          </form>
        </div>
      </main>
    </div>
  );
}

export function RestaurantSignupPage() {
  const { acceptToken } = useAuth();
  const { t } = useI18n();
  const nav = useNavigate();
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    restaurant_name: "",
    cuisine: "",
    branch_name: "Main branch",
    branch_address: "",
    branch_city: "",
  });
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof form) => (e: { target: { value: string } }) =>
    setForm({ ...form, [k]: e.target.value });

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      acceptToken(await api<TokenResponse>("/auth/register/restaurant", { method: "POST", json: form }));
      nav("/dashboard");
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-shell">
      <AuthAside />
      <main className="auth-main">
        <div className="auth-card wide">
          <Brand />
          <form className="card" onSubmit={submit}>
            <h1>{t("restSignupTitle")}</h1>
            <p className="muted">{t("restSignupSubtitle")}</p>
            <ErrorAlert error={error} />
            <div className="grid-2">
              <Field label={t("restNameLabel")} required>
                <input required value={form.restaurant_name} onChange={set("restaurant_name")} />
              </Field>
              <Field label={t("cuisineLabel")}>
                <input value={form.cuisine} onChange={set("cuisine")} placeholder={t("cuisinePlaceholder")} />
              </Field>
              <Field label={t("firstBranchLabel")} required>
                <input required value={form.branch_name} onChange={set("branch_name")} />
              </Field>
              <Field label={t("cityLabel")}>
                <input value={form.branch_city} onChange={set("branch_city")} />
              </Field>
            </div>
            <Field label={t("branchAddressLabel")}>
              <input value={form.branch_address} onChange={set("branch_address")} />
            </Field>
            <h2 style={{ marginTop: "0.75rem" }}>{t("ownerAccountHeading")}</h2>
            <div className="grid-2">
              <Field label={t("yourNameLabel")} required>
                <input required value={form.full_name} onChange={set("full_name")} />
              </Field>
              <Field label={t("emailLabel")} required>
                <input type="email" required value={form.email} onChange={set("email")} />
              </Field>
            </div>
            <Field label={t("passwordLabel")} hint={t("passwordHint")} required>
              <PasswordInput
                required
                minLength={8}
                autoComplete="new-password"
                value={form.password}
                onChange={(password) => setForm({ ...form, password })}
              />
            </Field>
            <button className="primary block" disabled={busy}>
              {busy ? t("registeringRestBtn") : t("registerRestBtn")}
            </button>
            <p style={{ marginTop: "1rem", textAlign: "center" }}>
              {t("alreadyRegistered")} <Link to="/login">{t("signInBtn")}</Link>
            </p>
          </form>
        </div>
      </main>
    </div>
  );
}
