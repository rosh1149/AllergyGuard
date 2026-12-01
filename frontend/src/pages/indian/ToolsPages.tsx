import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../../api/client";
import type { IndianDishSummary } from "../../api/types";
import { LabelScanIllustration } from "../../components/Illustrations";
import { Alert, OutcomeBadge, PageHeader, Spinner } from "../../components/ui";
import { useI18n } from "../../i18n/I18nContext";

// ---- 1. Hidden Ingredient Detector ----

interface DetectorResponse {
  knowledge_version: number;
  items: {
    original_text: string;
    text: string;
    match_method: string;
    match_confidence: number;
    status: string;
    concept: string | null;
    concept_name?: string | null;
    foodon_id: string | null;
    allergens?: string[];
    possible_allergens?: string[];
    relationship_path?: string;
  }[];
  indian_matches: {
    slug: string;
    name_en: string;
    name_mr: string;
    name_hi: string;
    matched_term: string;
    allergen_links: { allergen_code: string; certainty: string; note: string }[];
    verification_status: string;
    cross_contact_notes: string;
  }[];
}

export function HiddenDetectorPage() {
  const { t } = useI18n();
  const [text, setText] = useState("sodium caseinate, whey, maida, compounded hing, besan, peanut flour");
  const [ocr, setOcr] = useState(false);
  const [res, setRes] = useState<DetectorResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!text.trim()) return;
    setLoading(true);
    setError("");
    try {
      const data = await api<DetectorResponse>("/indian/hidden-detector", {
        method: "POST",
        json: { text, ocr },
      });
      setRes(data);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page stack">
      <PageHeader
        title={t("hiddenDetectorTitle")}
        subtitle={t("hiddenDetectorSub")}
        action={<LabelScanIllustration size={68} />}
      />

      <form className="card" onSubmit={onSubmit}>
        <label htmlFor="hd-text">Ingredient text or label snippet</label>
        <textarea
          id="hd-text"
          rows={3}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="e.g. casein, sodium caseinate, whey, milk solids, peanut flour, soy protein, besan, hing..."
        />
        <div className="row between" style={{ marginTop: "0.75rem" }}>
          <label className="row" style={{ gap: "0.5rem", margin: 0 }}>
            <input type="checkbox" checked={ocr} onChange={(e) => setOcr(e.target.checked)} />
            <span>Apply OCR typo correction (e.g. Caseln → casein)</span>
          </label>
          <button type="submit" className="primary" disabled={loading}>
            {loading ? "Analyzing..." : "Detect hidden ingredients"}
          </button>
        </div>
      </form>

      {error && <Alert kind="error">{error}</Alert>}
      {res && (
        <>
          <div className="card">
            <h2>Engine Normalization & Allergen Trace (KB v{res.knowledge_version})</h2>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Original Text</th>
                    <th>Normalized</th>
                    <th>Method</th>
                    <th>Status</th>
                    <th>Allergens & Trace</th>
                  </tr>
                </thead>
                <tbody>
                  {res.items.map((it, idx) => (
                    <tr key={idx}>
                      <td><strong>{it.original_text}</strong></td>
                      <td>{it.text}</td>
                      <td>{it.match_method} ({Math.round(it.match_confidence * 100)}%)</td>
                      <td><span className={`pill ${it.status === "unresolved" ? "warn" : "info"}`}>{it.status}</span></td>
                      <td>
                        {(it.allergens ?? []).map((a) => <span key={a} className="pill danger" style={{ marginRight: 4 }}>{a} (definite)</span>)}
                        {(it.possible_allergens ?? []).map((a) => <span key={a} className="pill warn" style={{ marginRight: 4 }}>{a} (possible)</span>)}
                        {it.relationship_path && <div><small className="muted">{it.relationship_path}</small></div>}
                        {it.foodon_id && <div><small className="muted">{it.foodon_id}</small></div>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {res.indian_matches.length > 0 && (
            <div className="card">
              <h2>Indian Dictionary Matches</h2>
              <div className="grid-auto">
                {res.indian_matches.map((m) => (
                  <div key={m.slug} className="card" style={{ margin: 0 }}>
                    <div className="row between">
                      <Link to={`/explore/ingredients/${m.slug}`}><strong>{m.name_en}</strong></Link>
                      <span className="pill">{m.verification_status}</span>
                    </div>
                    <p className="muted" style={{ fontSize: "0.85rem" }}>{m.name_mr} · {m.name_hi} (matched: "{m.matched_term}")</p>
                    {m.allergen_links.map((l, i) => (
                      <div key={i}><span className={`pill ${l.certainty === "confirmed" ? "danger" : "warn"}`}>{l.allergen_code} ({l.certainty})</span> <small>{l.note}</small></div>
                    ))}
                    {m.cross_contact_notes && <small className="muted">{m.cross_contact_notes}</small>}
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

// ---- 2. Restaurant Question Assistant ----

interface QuestionResponse {
  language: string;
  dish_name: string;
  allergens_considered: string[];
  ingredient_questions: { allergen: string; question: string }[];
  cross_contact_questions: { allergen: string; question: string }[];
  disclaimer: string;
}

export function RestaurantQuestionsPage() {
  const { t, locale } = useI18n();
  const [searchParams] = useSearchParams();
  const [dishes, setDishes] = useState<IndianDishSummary[]>([]);
  const [dishSlug, setDishSlug] = useState(searchParams.get("dish") || "");
  const [dishName, setDishName] = useState("");
  const [lang, setLang] = useState<"en" | "mr" | "hi">(locale);
  const [res, setRes] = useState<QuestionResponse | null>(null);
  const [checked, setChecked] = useState<Record<string, boolean>>({});
  const [notes, setNotes] = useState("");
  const [copied, setCopied] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api<IndianDishSummary[]>("/indian/dishes").then(setDishes).catch(() => {});
  }, []);

  async function generate(e?: FormEvent) {
    e?.preventDefault();
    setLoading(true);
    setError("");
    try {
      const data = await api<QuestionResponse>("/indian/restaurant-questions", {
        method: "POST",
        json: { language: lang, dish_slug: dishSlug || null, dish_name: dishName },
      });
      setRes(data);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    generate();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  function copyAll() {
    if (!res) return;
    const all = [
      ...res.ingredient_questions.map((q) => `• ${q.question}`),
      ...res.cross_contact_questions.map((q) => `• ${q.question}`),
    ].join("\n");
    navigator.clipboard?.writeText(all);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return (
    <div className="page stack">
      <PageHeader title={t("questionAssistantTitle")} subtitle={t("questionAssistantSub")} />

      <form className="card" onSubmit={generate}>
        <div className="row" style={{ gap: "0.75rem", flexWrap: "wrap" }}>
          <div style={{ flex: "1 1 220px" }}>
            <label htmlFor="qa-dish">Select Indian Dish (optional)</label>
            <select id="qa-dish" value={dishSlug} onChange={(e) => setDishSlug(e.target.value)}>
              <option value="">General / Custom dish</option>
              {dishes.map((d) => <option key={d.slug} value={d.slug}>{d.name_en} ({d.region})</option>)}
            </select>
          </div>
          <div style={{ flex: "1 1 200px" }}>
            <label htmlFor="qa-custom">Or type dish name</label>
            <input id="qa-custom" value={dishName} onChange={(e) => setDishName(e.target.value)} placeholder="e.g. Paneer Tikka Masala" />
          </div>
          <div style={{ flex: "0 1 160px" }}>
            <label htmlFor="qa-lang">Question Language</label>
            <select id="qa-lang" value={lang} onChange={(e) => setLang(e.target.value as "en" | "mr" | "hi")}>
              <option value="en">English</option>
              <option value="mr">मराठी (Marathi)</option>
              <option value="hi">हिन्दी (Hindi)</option>
            </select>
          </div>
        </div>
        <div className="row between" style={{ marginTop: "0.75rem" }}>
          <button type="submit" className="primary" disabled={loading}>
            {loading ? "Generating..." : "Generate Questions"}
          </button>
          {res && (
            <button type="button" className="secondary" onClick={copyAll}>
              {copied ? "Copied!" : "Copy All Questions"}
            </button>
          )}
        </div>
      </form>

      {error && <Alert kind="error">{error}</Alert>}
      {res && (
        <>
          <Alert kind="warn">{res.disclaimer}</Alert>
          <div className="card">
            <h2>Ingredient Questions</h2>
            {res.ingredient_questions.map((q, i) => {
              const key = `ing_${i}`;
              return (
                <label key={key} className="row" style={{ gap: "0.6rem", padding: "0.45rem 0", alignItems: "flex-start" }}>
                  <input type="checkbox" checked={!!checked[key]} onChange={() => setChecked({ ...checked, [key]: !checked[key] })} />
                  <span>{q.question}</span>
                </label>
              );
            })}
          </div>
          <div className="card">
            <h2>Cross-Contact & Kitchen Questions</h2>
            {res.cross_contact_questions.map((q, i) => {
              const key = `cc_${i}`;
              return (
                <label key={key} className="row" style={{ gap: "0.6rem", padding: "0.45rem 0", alignItems: "flex-start" }}>
                  <input type="checkbox" checked={!!checked[key]} onChange={() => setChecked({ ...checked, [key]: !checked[key] })} />
                  <span>{q.question}</span>
                </label>
              );
            })}
          </div>
          <div className="card">
            <label htmlFor="qa-notes">Staff Response Notes (local reminder)</label>
            <textarea id="qa-notes" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Record what the server or chef confirmed..." />
          </div>
        </>
      )}
    </div>
  );
}

// ---- 3. Product Comparison ----

interface ComparisonResult {
  id: number | null;
  knowledge_version: number;
  common_ingredients: string[];
  note: string;
  products: {
    label: string;
    brand: string;
    barcode: string;
    ingredients: string[];
    unique_ingredients: string[];
    unresolved: string[];
    overall_outcome: "PRESENT" | "POSSIBLE_CROSS_CONTACT" | "UNKNOWN" | "NOT_LISTED_IN_VERIFIED_RECORDS";
    overall_label: string;
    your_allergens: { code: string; name: string; outcome: string; outcome_label: string; reasons: string[] }[];
    limitations: string[];
  }[];
}

export function CompareProductsPage() {
  const { t } = useI18n();
  const [p1Label, setP1Label] = useState("Product A (Biscuit)");
  const [p1Ing, setP1Ing] = useState("wheat flour, sugar, palm oil, milk solids");
  const [p1Cc, setP1Cc] = useState("May contain peanuts");
  const [p2Label, setP2Label] = useState("Product B (Crackers)");
  const [p2Ing, setP2Ing] = useState("rice flour, sugar, sunflower oil, salt");
  const [p2Cc, setP2Cc] = useState("");
  const [res, setRes] = useState<ComparisonResult | null>(null);
  const [saved, setSaved] = useState<{ id: number; title: string; created_at: string }[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function loadSaved() {
    api<{ id: number; title: string; created_at: string }[]>("/indian/comparisons").then(setSaved).catch(() => {});
  }

  useEffect(() => {
    loadSaved();
  }, []);

  async function onCompare(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const data = await api<ComparisonResult>("/indian/comparisons", {
        method: "POST",
        json: {
          products: [
            { label: p1Label, ingredients_text: p1Ing, may_contain_text: p1Cc },
            { label: p2Label, ingredients_text: p2Ing, may_contain_text: p2Cc },
          ],
          save: true,
        },
      });
      setRes(data);
      loadSaved();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page stack">
      <PageHeader title={t("compareTitle")} subtitle={t("compareSub")} />

      <form className="card" onSubmit={onCompare}>
        <div className="grid-auto">
          <div>
            <h3>Product 1</h3>
            <label htmlFor="cmp-p1-name">Name</label>
            <input id="cmp-p1-name" value={p1Label} onChange={(e) => setP1Label(e.target.value)} required />
            <label htmlFor="cmp-p1-ing">Ingredients</label>
            <textarea id="cmp-p1-ing" rows={2} value={p1Ing} onChange={(e) => setP1Ing(e.target.value)} required />
            <label htmlFor="cmp-p1-cc">May contain (optional)</label>
            <input id="cmp-p1-cc" value={p1Cc} onChange={(e) => setP1Cc(e.target.value)} />
          </div>
          <div>
            <h3>Product 2</h3>
            <label htmlFor="cmp-p2-name">Name</label>
            <input id="cmp-p2-name" value={p2Label} onChange={(e) => setP2Label(e.target.value)} required />
            <label htmlFor="cmp-p2-ing">Ingredients</label>
            <textarea id="cmp-p2-ing" rows={2} value={p2Ing} onChange={(e) => setP2Ing(e.target.value)} required />
            <label htmlFor="cmp-p2-cc">May contain (optional)</label>
            <input id="cmp-p2-cc" value={p2Cc} onChange={(e) => setP2Cc(e.target.value)} />
          </div>
        </div>
        <div style={{ marginTop: "0.75rem" }}>
          <button type="submit" className="primary" disabled={loading}>
            {loading ? "Comparing..." : "Compare Side-by-Side"}
          </button>
        </div>
      </form>

      {error && <Alert kind="error">{error}</Alert>}
      {loading && <Spinner />}

      {res && (
        <div className="card">
          <Alert kind="info">{res.note}</Alert>
          <div className="grid-auto" style={{ marginTop: "0.75rem" }}>
            {res.products.map((p, idx) => (
              <div key={idx} className="card" style={{ margin: 0 }}>
                <div className="row between">
                  <h3>{p.label}</h3>
                  <OutcomeBadge outcome={p.overall_outcome} />
                </div>
                <p><strong>Unique ingredients:</strong> {p.unique_ingredients.join(", ") || "None"}</p>
                {p.unresolved.length > 0 && (
                  <p><span className="pill warn">Unresolved:</span> {p.unresolved.join(", ")}</p>
                )}
                <ul>
                  {p.your_allergens.map((a) => (
                    <li key={a.code}><strong>{a.name}:</strong> {a.outcome_label}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      )}

      {saved.length > 0 && (
        <div className="card">
          <h2>Saved Comparisons</h2>
          <ul>
            {saved.map((s) => (
              <li key={s.id} className="row between" style={{ padding: "0.35rem 0" }}>
                <span>{s.title}</span>
                <button
                  type="button"
                  className="small secondary"
                  onClick={() => api(`/indian/comparisons/${s.id}`, { method: "DELETE" }).then(loadSaved).catch((err) => setError((err as Error).message))}
                >
                  Remove
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
