import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { TokenResponse } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { AllergenPicker, type AllergySelection } from "../components/AllergenPicker";
import { BrandShieldIcon } from "../components/Icons";
import { ErrorAlert, Field, PasswordInput } from "../components/ui";

function Brand() {
  return (
    <div className="auth-brand">
      <span className="brand-mark" aria-hidden="true">
        <BrandShieldIcon size={20} />
      </span>
      <span>AllergyGuard</span>
    </div>
  );
}

function AuthAside() {
  return (
    <aside className="auth-aside" aria-label="About AllergyGuard">
      <img className="auth-aside-img" src="/images/auth-botanical.jpg" alt="" />
      <div className="auth-aside-content">
        <div className="row" style={{ marginBottom: "1.5rem" }}>
          <span className="brand-mark" style={{ background: "rgba(255,255,255,0.18)" }} aria-hidden="true">
            <BrandShieldIcon size={20} />
          </span>
          <span style={{ fontFamily: "var(--ag-font-display)", fontSize: "1.35rem", fontWeight: 700 }}>
            AllergyGuard
          </span>
        </div>
        <h1>Know what&apos;s in your food. Make more informed choices.</h1>
        <p>
          Check packaged food labels, barcodes, and restaurant dishes against your personal allergy profile — with transparent sources and clear, cautious guidance.
        </p>
      </div>
      <div className="auth-aside-content" style={{ fontSize: "0.9rem", color: "#d7ece6" }}>
        Built for clarity: we never mark unverified or incomplete information as safe.
      </div>
    </aside>
  );
}

export function LoginPage() {
  const { login } = useAuth();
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
      nav(user.role === "restaurant" ? "/dashboard" : user.role === "admin" ? "/admin" : "/");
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
            <h1>Welcome back</h1>
            <p className="muted" style={{ marginBottom: "1.1rem" }}>
              Sign in to check food against your allergy profile.
            </p>
            <ErrorAlert error={error} />
            <Field label="Email" required>
              <input
                type="email"
                autoComplete="email"
                required
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </Field>
            <Field label="Password" required>
              <PasswordInput
                required
                autoComplete="current-password"
                value={password}
                onChange={setPassword}
              />
            </Field>
            <button className="primary block" disabled={busy}>
              {busy ? "Signing in…" : "Sign in"}
            </button>
            <p style={{ marginTop: "1.1rem", textAlign: "center", fontSize: "0.95rem" }}>
              New here? <Link to="/signup">Create an account</Link> ·{" "}
              <Link to="/signup/restaurant">Register a restaurant</Link>
            </p>
            {import.meta.env.DEV && (
              <div
                className="card-subtle"
                style={{ marginTop: "0.9rem", padding: "0.75rem 0.9rem", fontSize: "0.84rem" }}
              >
                <strong>Demo accounts:</strong> <code>customer@demo.allergyguard.app</code> or{" "}
                <code>owner@demo.allergyguard.app</code> (password: <code>Demo1234!</code>)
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
  const nav = useNavigate();
  const [form, setForm] = useState({ full_name: "", email: "", password: "" });
  const [allergies, setAllergies] = useState<AllergySelection>({ allergen_codes: [], custom_allergies: [] });
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const none = allergies.allergen_codes.length === 0 && allergies.custom_allergies.length === 0;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (none) {
      setError(new Error("Choose at least one allergy. AllergyGuard checks food against these."));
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
            <h1>Create your account</h1>
            <p className="muted">Set up your profile once and every food check uses it automatically.</p>
            <ErrorAlert error={error} />
            <div className="grid-2">
              <Field label="Your name" required>
                <input
                  required
                  autoComplete="name"
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                />
              </Field>
              <Field label="Email" required>
                <input
                  type="email"
                  required
                  autoComplete="email"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                />
              </Field>
            </div>
            <Field label="Password" hint="At least 8 characters." required>
              <PasswordInput
                required
                minLength={8}
                autoComplete="new-password"
                value={form.password}
                onChange={(password) => setForm({ ...form, password })}
              />
            </Field>
            <h2 style={{ marginTop: "0.5rem" }}>Your allergies</h2>
            <p className="muted">Every check uses these automatically. You can update them anytime in My allergies.</p>
            <AllergenPicker value={allergies} onChange={setAllergies} />
            <button className="primary block" style={{ marginTop: "1.25rem" }} disabled={busy}>
              {busy ? "Creating account…" : "Create account"}
            </button>
            <p style={{ marginTop: "1rem", textAlign: "center" }}>
              Already have an account? <Link to="/login">Sign in</Link>
            </p>
          </form>
        </div>
      </main>
    </div>
  );
}

export function RestaurantSignupPage() {
  const { acceptToken } = useAuth();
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
            <h1>Register your restaurant</h1>
            <p className="muted">
              Manage menus, ingredients, allergen and cross-contact records, and review customer suggestions.
            </p>
            <ErrorAlert error={error} />
            <div className="grid-2">
              <Field label="Restaurant name" required>
                <input required value={form.restaurant_name} onChange={set("restaurant_name")} />
              </Field>
              <Field label="Cuisine">
                <input value={form.cuisine} onChange={set("cuisine")} placeholder="e.g. Indian" />
              </Field>
              <Field label="First branch name" required>
                <input required value={form.branch_name} onChange={set("branch_name")} />
              </Field>
              <Field label="City">
                <input value={form.branch_city} onChange={set("branch_city")} />
              </Field>
            </div>
            <Field label="Branch address">
              <input value={form.branch_address} onChange={set("branch_address")} />
            </Field>
            <h2 style={{ marginTop: "0.75rem" }}>Owner account</h2>
            <div className="grid-2">
              <Field label="Your name" required>
                <input required value={form.full_name} onChange={set("full_name")} />
              </Field>
              <Field label="Email" required>
                <input type="email" required value={form.email} onChange={set("email")} />
              </Field>
            </div>
            <Field label="Password" hint="At least 8 characters." required>
              <PasswordInput
                required
                minLength={8}
                autoComplete="new-password"
                value={form.password}
                onChange={(password) => setForm({ ...form, password })}
              />
            </Field>
            <button className="primary block" disabled={busy}>
              {busy ? "Registering…" : "Register restaurant"}
            </button>
            <p style={{ marginTop: "1rem", textAlign: "center" }}>
              Already registered? <Link to="/login">Sign in</Link>
            </p>
          </form>
        </div>
      </main>
    </div>
  );
}
