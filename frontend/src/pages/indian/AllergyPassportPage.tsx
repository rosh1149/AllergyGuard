import { useEffect, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { useParams } from "react-router-dom";
import { api, getToken } from "../../api/client";
import { useAuth } from "../../auth/AuthContext";
import { BrandShieldIcon, CheckCircleIcon, IdCardIcon, OutcomeIcon } from "../../components/Icons";
import { Alert, PageHeader, Spinner } from "../../components/ui";
import { useI18n } from "../../i18n/I18nContext";

interface PassportAllergen {
  code: string;
  name_en: string;
  name_mr: string;
  name_hi: string;
  alternative_names: string[];
}

interface PassportData {
  holder_name?: string;
  preferred_language: "en" | "mr" | "hi";
  custom_notes: string;
  emergency_contact: string;
  consent_given: boolean;
  updated_at?: string | null;
  allergens: PassportAllergen[];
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

type PrintMode = "quick" | "detailed";

const COPY = {
  en: {
    kicker: "PERSONAL COMMUNICATION CARD",
    title: "Food Allergy Passport",
    subtitle: "Communicates declared food allergies for safer dining and travel.",
    langLabel: "English",
    holderLabel: "Cardholder",
    updatedLabel: "Updated",
    allergiesHeading: "Declared Food Allergies",
    noAllergies: "No allergens currently saved in profile.",
    instructionsHeading: "Instructions for Kitchen & Staff",
    defaultInstructions: "Please check all ingredients, sauces, garnishes, and cooking oils, and use clean utensils and surfaces.",
    crossContactHeading: "Cross-Contact Precautions",
    crossContactBody: "Even trace amounts from shared fryers, grills, cutting boards, or ladles may cause a reaction.",
    aliasesHeading: "Common Alternative & Regional Names",
    aliasesSummary: "View common ingredient aliases",
    emergencyHeading: "Emergency Contact",
    safetyHeading: "Important Safety Note",
    safetyNote:
      "This personal card communicates declared allergies and cannot guarantee food safety. Please confirm ingredients and cross-contact precautions directly with restaurant staff.",
  },
  mr: {
    kicker: "वैयक्तिक संवाद कार्ड",
    title: "अन्न अॅलर्जी पासपोर्ट",
    subtitle: "सुरक्षित जेवण व प्रवासासाठी घोषित अन्न अॅलर्जीची माहिती.",
    langLabel: "मराठी",
    holderLabel: "कार्डधारक",
    updatedLabel: "अद्यतनित",
    allergiesHeading: "घोषित अन्न अॅलर्जी",
    noAllergies: "प्रोफाइलमध्ये सध्या कोणतीही अॅलर्जी नोंदवलेली नाही.",
    instructionsHeading: "स्वयंपाकघर व कर्मचाऱ्यांसाठी सूचना",
    defaultInstructions: "कृपया सर्व घटक, मसाले, तेल आणि सजावट तपासा व स्वच्छ भांडी आणि साधने वापरा.",
    crossContactHeading: "क्रॉस-कॉन्टॅक्ट खबरदारी",
    crossContactBody: "सामायिक कढई, तवा, कटिंग बोर्ड किंवा चमच्यांमधून सूक्ष्म अंश आल्यासही त्रास होऊ शकतो.",
    aliasesHeading: "इतर सामान्य व प्रादेशिक नावे",
    aliasesSummary: "घटकांची इतर नावे पहा",
    emergencyHeading: "आपत्कालीन संपर्क",
    safetyHeading: "महत्त्वाची सुरक्षा सूचना",
    safetyNote:
      "हे वैयक्तिक कार्ड केवळ घोषित अॅलर्जी दर्शवते; अन्न सुरक्षिततेची हमी देत नाही. कृपया स्वयंपाकघरातील कर्मचाऱ्यांशी घटक व क्रॉस-कॉन्टॅक्टची खात्री करा.",
  },
  hi: {
    kicker: "व्यक्तिगत संवाद कार्ड",
    title: "खाद्य एलर्जी पासपोर्ट",
    subtitle: "सुरक्षित भोजन और यात्रा के लिए घोषित खाद्य एलर्जी का विवरण।",
    langLabel: "हिन्दी",
    holderLabel: "कार्डधारक",
    updatedLabel: "अपडेट किया गया",
    allergiesHeading: "घोषित खाद्य एलर्जी",
    noAllergies: "प्रोफ़ाइल में अभी कोई एलर्जी दर्ज नहीं है।",
    instructionsHeading: "रसोई और स्टाफ के लिए निर्देश",
    defaultInstructions: "कृपया सभी सामग्री, मसाले, तेल और गार्निश जांचें तथा साफ बर्तन और अलग सतह का उपयोग करें।",
    crossContactHeading: "क्रॉस-कॉन्टैक्ट सावधानियां",
    crossContactBody: "साझा फ्रायर, तवा, कटिंग बोर्ड या चम्मच से आने वाले सूक्ष्म अंश भी एलर्जी पैदा कर सकते हैं।",
    aliasesHeading: "अन्य सामान्य व क्षेत्रीय नाम",
    aliasesSummary: "सामग्री के अन्य नाम देखें",
    emergencyHeading: "आपातकालीन संपर्क",
    safetyHeading: "महत्वपूर्ण सुरक्षा सूचना",
    safetyNote:
      "यह व्यक्तिगत कार्ड घोषित एलर्जी की जानकारी देता है, भोजन की पूर्ण सुरक्षा की गारंटी नहीं। कृपया स्टाफ से सामग्री और क्रॉस-कॉन्टैक्ट की पुष्टि अवश्य करें।",
  },
} as const;

function allergenPrimaryName(a: PassportAllergen, lang: "en" | "mr" | "hi"): string {
  return lang === "mr" ? a.name_mr : lang === "hi" ? a.name_hi : a.name_en;
}

function formatUpdated(iso?: string | null): string {
  if (!iso) return new Date().toLocaleDateString(undefined, { dateStyle: "medium" });
  return new Date(iso).toLocaleDateString(undefined, { dateStyle: "medium" });
}

function PassportCardBody({
  data,
  lang,
  notes,
  emergency,
  holderName,
  mode = "interactive",
}: {
  data: PassportData;
  lang: "en" | "mr" | "hi";
  notes: string;
  emergency: string;
  holderName?: string;
  mode?: "interactive" | "quick" | "detailed";
}) {
  const c = COPY[lang] || COPY.en;
  const hasAllergens = data.allergens.length > 0 || data.custom_allergies.length > 0;
  const hasAliases = data.allergens.some((a) => a.alternative_names.length > 0);

  return (
    <article className={`passport-doc passport-mode-${mode}`} lang={lang}>
      <header className="passport-doc-header">
        <div className="passport-doc-brand">
          <span className="passport-doc-seal" aria-hidden="true">
            <BrandShieldIcon size={22} />
          </span>
          <div>
            <div className="passport-doc-kicker">ALLERGYGUARD · {c.kicker}</div>
            <h2 className="passport-doc-title">{c.title}</h2>
          </div>
        </div>
        <div className="passport-doc-meta">
          {holderName && (
            <span>
              <strong>{c.holderLabel}:</strong> {holderName}
            </span>
          )}
          <span>
            <strong>{c.langLabel}</strong> · {c.updatedLabel}: {formatUpdated(data.updated_at)}
          </span>
        </div>
      </header>

      <p className="passport-doc-intro">{c.subtitle}</p>

      <section className="passport-section">
        <h3 className="passport-section-title">{c.allergiesHeading}</h3>
        {!hasAllergens ? (
          <p className="muted" style={{ margin: 0 }}>{c.noAllergies}</p>
        ) : (
          <div className="passport-allergen-grid">
            {data.allergens.map((a) => (
              <div key={a.code} className="passport-allergen-pill">
                <span className="passport-allergen-icon" aria-hidden="true">
                  <OutcomeIcon outcome="PRESENT" size={16} />
                </span>
                <div>
                  <div className="passport-allergen-name">{allergenPrimaryName(a, lang)}</div>
                  {lang !== "en" && <div className="passport-allergen-sub">{a.name_en}</div>}
                </div>
              </div>
            ))}
            {data.custom_allergies.map((custom) => (
              <div key={custom} className="passport-allergen-pill">
                <span className="passport-allergen-icon" aria-hidden="true">
                  <OutcomeIcon outcome="PRESENT" size={16} />
                </span>
                <div>
                  <div className="passport-allergen-name">{custom}</div>
                  <div className="passport-allergen-sub">Custom</div>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="passport-instructions-box">
        <h3 className="passport-section-title">{c.instructionsHeading}</h3>
        <p className="passport-instructions-text">{notes.trim() || c.defaultInstructions}</p>
      </section>

      {mode !== "quick" && (
        <section className="passport-section passport-two-col">
          <div className="passport-subbox">
            <h3 className="passport-section-title">{c.crossContactHeading}</h3>
            <p style={{ margin: 0, fontSize: "0.92rem", lineHeight: 1.5 }}>{c.crossContactBody}</p>
          </div>
          {emergency.trim() && (
            <div className="passport-subbox passport-emergency-box">
              <h3 className="passport-section-title">{c.emergencyHeading}</h3>
              <p style={{ margin: 0, fontWeight: 700, fontSize: "0.98rem" }}>{emergency}</p>
            </div>
          )}
        </section>
      )}

      {mode === "quick" && emergency.trim() && (
        <section className="passport-quick-emergency">
          <strong>{c.emergencyHeading}:</strong> {emergency}
        </section>
      )}

      {mode === "interactive" && hasAliases && (
        <details className="passport-aliases-disclosure">
          <summary>
            <span>{c.aliasesHeading}</span>
            <small className="muted">{c.aliasesSummary}</small>
          </summary>
          <ul className="passport-aliases-list">
            {data.allergens
              .filter((a) => a.alternative_names.length > 0)
              .map((a) => (
                <li key={a.code}>
                  <strong>{allergenPrimaryName(a, lang)}:</strong>{" "}
                  <span>{a.alternative_names.slice(0, 8).join(", ")}</span>
                </li>
              ))}
          </ul>
        </details>
      )}

      {mode === "detailed" && hasAliases && (
        <section className="passport-section">
          <h3 className="passport-section-title">{c.aliasesHeading}</h3>
          <ul className="passport-aliases-list">
            {data.allergens
              .filter((a) => a.alternative_names.length > 0)
              .map((a) => (
                <li key={a.code}>
                  <strong>
                    {allergenPrimaryName(a, lang)}
                    {lang !== "en" ? ` (${a.name_en})` : ""}:
                  </strong>{" "}
                  <span>{a.alternative_names.slice(0, 8).join(", ")}</span>
                </li>
              ))}
          </ul>
        </section>
      )}

      <footer className="passport-doc-footer">
        <strong>{c.safetyHeading}:</strong> {c.safetyNote}
      </footer>
    </article>
  );
}

export function AllergyPassportPage() {
  const { user } = useAuth();
  const { t } = useI18n();
  const [data, setData] = useState<PassportData | null>(null);
  const [lang, setLang] = useState<"en" | "mr" | "hi">("en");
  const [notes, setNotes] = useState("");
  const [emergency, setEmergency] = useState("");
  const [consent, setConsent] = useState(false);
  const [newToken, setNewToken] = useState<string>("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [printMode, setPrintMode] = useState<PrintMode>("quick");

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
    setSaving(true);
    setError("");
    setMsg("");
    try {
      await api("/indian/passport", {
        method: "PUT",
        json: { preferred_language: lang, custom_notes: notes, emergency_contact: emergency, consent_given: consent },
      });
      setMsg("Passport preferences saved.");
      load();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSaving(false);
    }
  }

  async function createShare() {
    if (!data?.consent_given) return;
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

  async function downloadPdf(mode: PrintMode) {
    setError("");
    setPrintMode(mode);
    try {
      const token = getToken();
      const res = await fetch(`/api/indian/passport/pdf?mode=${mode}&lang=${lang}`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) throw new Error(`Could not generate PDF (${res.status}).`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `AllergyGuard-Passport-${mode}-${lang}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  function triggerPrint(mode: PrintMode) {
    setPrintMode(mode);
    const prevTitle = document.title;
    document.title =
      mode === "quick" ? "AllergyGuard-Quick-Allergy-Card" : "AllergyGuard-Detailed-Allergy-Passport";
    window.setTimeout(() => {
      window.print();
      window.setTimeout(() => {
        document.title = prevTitle;
      }, 300);
    }, 60);
  }

  if (error && !data) return <div className="page"><Alert kind="error">{error}</Alert></div>;
  if (!data) return <div className="page"><Spinner /></div>;

  const shareUrl = newToken ? `${window.location.origin}/passport/shared/${newToken}` : "";
  const holderName = data.holder_name || user?.full_name;

  return (
    <>
      <div className="page stack no-print">
        <PageHeader
          title={t("passportTitle")}
          subtitle={t("passportSub")}
          action={
            <div className="row" style={{ gap: "0.5rem", flexWrap: "wrap" }}>
              <button type="button" className="secondary small" onClick={() => downloadPdf("quick")}>
                <IdCardIcon size={16} /> Quick Allergy Card (1-Page PDF)
              </button>
              <button type="button" className="primary small" onClick={() => downloadPdf("detailed")}>
                <IdCardIcon size={16} /> Detailed Passport (PDF)
              </button>
              <button type="button" className="small" onClick={() => triggerPrint("quick")}>
                Print
              </button>
            </div>
          }
        />

        {msg && <Alert kind="success">{msg}</Alert>}
        {error && <Alert kind="error">{error}</Alert>}

        <div className="passport-workspace">
          <div>
            <PassportCardBody
              data={data}
              lang={lang}
              notes={notes}
              emergency={emergency}
              holderName={holderName}
              mode="interactive"
            />
          </div>

          <div className="stack">
            <form className="card stack-sm" onSubmit={save}>
              <h2 style={{ margin: 0 }}>Passport Preferences &amp; Privacy</h2>
              <p className="muted" style={{ margin: 0, fontSize: "0.9rem" }}>
                Customize how your card displays to kitchen staff and control temporary link sharing.
              </p>

              <label className="field">
                <span className="field-label">Card Display Language</span>
                <select id="pp-lang" value={lang} onChange={(e) => setLang(e.target.value as "en" | "mr" | "hi")}>
                  <option value="en">English</option>
                  <option value="mr">मराठी (Marathi)</option>
                  <option value="hi">हिन्दी (Hindi)</option>
                </select>
              </label>

              <label className="field">
                <span className="field-label">Restaurant communication note (optional)</span>
                <textarea
                  id="pp-notes"
                  rows={2}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="e.g. Please use clean utensils and separate oil."
                />
              </label>

              <label className="field">
                <span className="field-label">Emergency contact (optional — shown only if entered)</span>
                <input
                  id="pp-emg"
                  value={emergency}
                  onChange={(e) => setEmergency(e.target.value)}
                  placeholder="Name & phone number"
                />
              </label>

              <div className="card-subtle" style={{ padding: "0.8rem 0.95rem", fontSize: "0.86rem" }}>
                <strong>Privacy summary</strong>
                <ul style={{ margin: "0.35rem 0 0", paddingLeft: "1.1rem" }}>
                  <li>Private by default: only you can view this passport unless you create a link.</li>
                  <li>Shared link shows: cardholder name, declared allergies, instructions, and emergency contact (if provided).</li>
                  <li>Links expire automatically after 24 hours and can be revoked anytime.</li>
                </ul>
              </div>

              <label className="row" style={{ gap: "0.5rem", alignItems: "flex-start" }}>
                <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} style={{ marginTop: 3 }} />
                <span style={{ fontSize: "0.9rem" }}>
                  I explicitly consent to generating temporary, revocable share links for this card.
                </span>
              </label>

              <div className="row between" style={{ gap: "0.5rem" }}>
                <button type="submit" className="primary" disabled={saving}>
                  {saving ? "Saving..." : "Save Preferences"}
                </button>
                <button
                  type="button"
                  className="secondary"
                  disabled={!data.consent_given}
                  title={!data.consent_given ? "Enable consent and save preferences first" : undefined}
                  onClick={createShare}
                >
                  Create 24h Share Link
                </button>
              </div>
            </form>

            {shareUrl && (
              <Alert kind="info" title="Temporary Share Link (copy now — shown once)">
                <span className="mono" style={{ wordBreak: "break-all" }}>{shareUrl}</span>
              </Alert>
            )}

            {data.share_tokens && data.share_tokens.length > 0 && (
              <section className="card">
                <h2 style={{ marginTop: 0 }}>Active &amp; Past Share Links</h2>
                <ul className="plain">
                  {data.share_tokens.map((tok) => (
                    <li key={tok.id} className="row between" style={{ padding: "0.45rem 0" }}>
                      <span>
                        <span className={`pill ${tok.active ? "info" : ""}`}>
                          {tok.active ? <><CheckCircleIcon size={12} /> Active</> : "Revoked / Expired"}
                        </span>{" "}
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
              </section>
            )}
          </div>
        </div>
      </div>

      {createPortal(
        <div className="passport-print-root" aria-hidden="true">
          <PassportCardBody
            data={data}
            lang={lang}
            notes={notes}
            emergency={emergency}
            holderName={holderName}
            mode={printMode}
          />
        </div>,
        document.body
      )}
    </>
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

  return (
    <main id="main-content" className="page" style={{ maxWidth: 820 }}>
      <PassportCardBody
        data={data}
        lang={data.preferred_language}
        notes={data.custom_notes}
        emergency={data.emergency_contact}
        holderName={data.holder_name}
        mode="detailed"
      />
    </main>
  );
}
