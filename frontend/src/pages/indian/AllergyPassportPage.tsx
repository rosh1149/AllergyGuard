import { useEffect, useState, type FormEvent } from "react";
import { useParams } from "react-router-dom";
import { api } from "../../api/client";
import { PassportShieldIllustration } from "../../components/Illustrations";
import { Alert, PageHeader, Spinner } from "../../components/ui";
import { useI18n } from "../../i18n/I18nContext";

interface PassportData {
  preferred_language: "en" | "mr" | "hi";
  custom_notes: string;
  emergency_contact: string;
  consent_given: boolean;
  allergens: {
    code: string;
    name_en: string;
    name_mr: string;
    name_hi: string;
    alternative_names: string[];
  }[];
  custom_allergies: string[];
  share_tokens?: {
    id: number;
    label: string;
    expires_at: string;
    revoked_at: string | null;
    access_count: number;
    active: boolean;
  }[];
}

const HEADINGS = {
  en: { title: "Food Allergy Passport", note: "Please check ingredients and prevent cross-contact with:" },
  mr: { title: "अन्न अॅलर्जी पासपोर्ट", note: "कृपया घटक तपासा आणि या पदार्थांपासून क्रॉस-कॉन्टॅक्ट टाळा:" },
  hi: { title: "खाद्य एलर्जी पासपोर्ट", note: "कृपया सामग्री जांचें और इनसे क्रॉस-कॉन्टैक्ट से बचाएं:" },
};

export function AllergyPassportPage() {
  const { t } = useI18n();
  const [data, setData] = useState<PassportData | null>(null);
  const [lang, setLang] = useState<"en" | "mr" | "hi">("en");
  const [notes, setNotes] = useState("");
  const [emergency, setEmergency] = useState("");
  const [consent, setConsent] = useState(false);
  const [newToken, setNewToken] = useState<string>("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  function load() {
    api<PassportData>("/indian/passport")
      .then((d) => {
        setData(d);
        setLang(d.preferred_language);
        setNotes(d.custom_notes);
        setEmergency(d.emergency_contact);
        setConsent(d.consent_given);
      })
      .catch((e) => setError(e.message));
  }

  useEffect(() => {
    load();
  }, []);

  async function save(e: FormEvent) {
    e.preventDefault();
    setError("");
    setMsg("");
    try {
      await api("/indian/passport", {
        method: "PUT",
        json: { preferred_language: lang, custom_notes: notes, emergency_contact: emergency, consent_given: consent },
      });
      setMsg("Passport settings saved.");
      load();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  async function createShare() {
    setError("");
    try {
      const res = await api<{ token: string }>("/indian/passport/share", {
        method: "POST",
        json: { label: "Restaurant check", expires_hours: 24 },
      });
      setNewToken(res.token);
      load();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  if (error && !data) return <div className="page"><Alert kind="error">{error}</Alert></div>;
  if (!data) return <div className="page"><Spinner /></div>;
  const h = HEADINGS[lang] || HEADINGS.en;
  const shareUrl = newToken ? `${window.location.origin}/passport/shared/${newToken}` : "";

  return (
    <div className="page">
      <PageHeader
        title={t("passportTitle")}
        subtitle={t("passportSub")}
        action={<PassportShieldIllustration size={68} />}
      />
      {msg && <Alert kind="success">{msg}</Alert>}
      {error && <Alert kind="error">{error}</Alert>}

      <div className="card" style={{ borderLeft: "5px solid var(--ag-primary)" }}>
        <div className="row between">
          <h2>{h.title}</h2>
          <button type="button" className="secondary small" onClick={() => window.print()}>
            Print / Save PDF
          </button>
        </div>
        <p>{h.note}</p>
        <div className="grid-auto">
          {data.allergens.map((a) => (
            <div key={a.code} style={{ padding: "0.75rem", background: "var(--ag-present-bg)", border: "1px solid var(--ag-present-border)", borderRadius: "var(--ag-radius-sm)" }}>
              <strong>{lang === "mr" ? a.name_mr : lang === "hi" ? a.name_hi : a.name_en}</strong>
              <div><small>{a.name_en} · {a.name_mr} · {a.name_hi}</small></div>
              {a.alternative_names.length > 0 && (
                <div><small className="muted">Also listed as: {a.alternative_names.slice(0, 6).join(", ")}</small></div>
              )}
            </div>
          ))}
          {data.custom_allergies.map((c) => (
            <div key={c} style={{ padding: "0.75rem", background: "var(--ag-present-bg)", border: "1px solid var(--ag-present-border)", borderRadius: "var(--ag-radius-sm)" }}>
              <strong>{c}</strong>
            </div>
          ))}
        </div>
        {notes && <p style={{ marginTop: "0.75rem" }}><strong>Instructions:</strong> {notes}</p>}
        {emergency && <p><strong>Emergency contact:</strong> {emergency}</p>}
      </div>

      <form className="card" onSubmit={save}>
        <h2>Passport Preferences & Privacy</h2>
        <label htmlFor="pp-lang">Card Display Language</label>
        <select id="pp-lang" value={lang} onChange={(e) => setLang(e.target.value as "en" | "mr" | "hi")}>
          <option value="en">English</option>
          <option value="mr">मराठी (Marathi)</option>
          <option value="hi">हिन्दी (Hindi)</option>
        </select>
        <label htmlFor="pp-notes" style={{ marginTop: "0.75rem" }}>Restaurant communication note (optional)</label>
        <textarea id="pp-notes" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="e.g. Please use clean utensils and separate oil." />
        <label htmlFor="pp-emg" style={{ marginTop: "0.75rem" }}>Emergency contact (optional — only shown if you provide it)</label>
        <input id="pp-emg" value={emergency} onChange={(e) => setEmergency(e.target.value)} placeholder="Name & phone number" />
        <label className="row" style={{ gap: "0.5rem", marginTop: "0.75rem" }}>
          <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
          <span>I explicitly consent to generating temporary, revocable share links for this card (private by default).</span>
        </label>
        <div className="row between" style={{ marginTop: "0.75rem" }}>
          <button type="submit" className="primary">Save Preferences</button>
          <button type="button" className="secondary" disabled={!data.consent_given} onClick={createShare}>
            Create 24h Share Link
          </button>
        </div>
      </form>

      {shareUrl && (
        <Alert kind="info">
          <strong>Temporary Share Link (copy now — shown once):</strong>{" "}
          <span className="mono">{shareUrl}</span>
        </Alert>
      )}

      {data.share_tokens && data.share_tokens.length > 0 && (
        <div className="card">
          <h2>Active & Past Share Links</h2>
          <ul>
            {data.share_tokens.map((tok) => (
              <li key={tok.id} className="row between" style={{ padding: "0.4rem 0" }}>
                <span>
                  <span className={`pill ${tok.active ? "info" : ""}`}>{tok.active ? "Active" : "Revoked/Expired"}</span>{" "}
                  {tok.label} · views: {tok.access_count}
                </span>
                {tok.active && (
                  <button
                    type="button"
                    className="small secondary"
                    onClick={() => api(`/indian/passport/share/${tok.id}`, { method: "DELETE" }).then(load)}
                  >
                    Revoke
                  </button>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export function SharedPassportViewPage() {
  const { token } = useParams();
  const [data, setData] = useState<PassportData | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token) return;
    api<PassportData>(`/public/passport/${token}`).then(setData).catch((e) => setError(e.message));
  }, [token]);

  if (error) return <main id="main-content" className="page"><Alert kind="error">{error}</Alert></main>;
  if (!data) return <main id="main-content" className="page"><Spinner /></main>;
  const h = HEADINGS[data.preferred_language] || HEADINGS.en;

  return (
    <main id="main-content" className="page">
      <div className="card" style={{ borderLeft: "5px solid var(--ag-primary)" }}>
        <h1>{h.title}</h1>
        <p>{h.note}</p>
        <div className="grid-auto">
          {data.allergens.map((a) => (
            <div key={a.code} style={{ padding: "0.75rem", background: "var(--ag-present-bg)", border: "1px solid var(--ag-present-border)", borderRadius: "var(--ag-radius-sm)" }}>
              <strong>{data.preferred_language === "mr" ? a.name_mr : data.preferred_language === "hi" ? a.name_hi : a.name_en}</strong>
              <div><small>{a.name_en} · {a.name_mr} · {a.name_hi}</small></div>
            </div>
          ))}
        </div>
        {data.custom_notes && <p style={{ marginTop: "0.75rem" }}><strong>Note:</strong> {data.custom_notes}</p>}
        {data.emergency_contact && <p><strong>Emergency contact:</strong> {data.emergency_contact}</p>}
      </div>
    </main>
  );
}
