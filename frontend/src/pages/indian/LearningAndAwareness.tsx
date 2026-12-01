import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../../api/client";
import type { AwarenessCard, LearningModule } from "../../api/types";
import { Alert, PageHeader, Spinner } from "../../components/ui";
import { useI18n } from "../../i18n/I18nContext";

// ---- 1. Food Label Learning Mode ----

export function LearningModePage() {
  const { t, locale } = useI18n();
  const [modules, setModules] = useState<LearningModule[]>([]);
  const [active, setActive] = useState<string>("");
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  function load() {
    api<LearningModule[]>("/indian/learning/modules")
      .then((data) => {
        setModules(data);
        if (!active && data.length) setActive(data[0].slug);
      })
      .catch((e) => setError(e.message));
  }

  useEffect(() => {
    load();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const current = modules.find((m) => m.slug === active);
  const completedCount = modules.filter((m) => m.progress.completed).length;

  async function submitQuiz() {
    if (!current) return;
    setSaving(true);
    try {
      await api("/indian/learning/progress", {
        method: "POST",
        json: { module_slug: current.slug, answers },
      });
      load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="page stack">
      <PageHeader
        title={t("learnTitle")}
        subtitle={t("learnSub")}
        action={<span className="pill info">{completedCount} / {modules.length} completed</span>}
      />
      <Alert kind="info">Educational exercises only — never use a quiz example as real-world allergen verification.</Alert>
      {error && <Alert kind="error">{error}</Alert>}

      {modules.length === 0 ? (
        <Spinner />
      ) : (
        <div className="row" style={{ gap: "1rem", alignItems: "flex-start", flexWrap: "wrap" }}>
          <div className="card" style={{ flex: "1 1 260px", maxWidth: 340 }}>
            <h2>Modules</h2>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.4rem" }}>
              {modules.map((m) => {
                const title = locale === "mr" ? m.title_mr : locale === "hi" ? m.title_hi : m.title_en;
                return (
                  <button
                    key={m.slug}
                    type="button"
                    className={`small ${m.slug === active ? "primary" : "secondary"}`}
                    style={{ textAlign: "left", justifyContent: "space-between", display: "flex" }}
                    onClick={() => { setActive(m.slug); setAnswers({}); }}
                  >
                    <span>{title}</span>
                    {m.progress.completed && <span>✓</span>}
                  </button>
                );
              })}
            </div>
          </div>

          {current && (
            <div className="card" style={{ flex: "2 1 420px" }}>
              <div className="row between">
                <h2>{locale === "mr" ? current.title_mr : locale === "hi" ? current.title_hi : current.title_en}</h2>
                <span className="pill">{current.difficulty}</span>
              </div>
              <p>{locale === "mr" ? current.summary_mr : locale === "hi" ? current.summary_hi : current.summary_en}</p>

              <div style={{ padding: "0.85rem", background: "var(--ag-surface-subtle)", borderRadius: "var(--ag-radius-sm)", margin: "0.75rem 0" }}>
                <strong>Example Label</strong>
                <p className="mono" style={{ marginTop: "0.35rem" }}>{current.sample_label}</p>
                <div className="row" style={{ gap: "0.5rem", flexWrap: "wrap" }}>
                  {current.highlights.map((h, i) => (
                    <div key={i} className="pill warn" title={h.note}>
                      <strong>{h.term}</strong> → {h.tag}: {h.note}
                    </div>
                  ))}
                </div>
              </div>

              {current.quiz.map((q) => (
                <div key={q.id} style={{ marginTop: "1rem" }}>
                  <p><strong>Quick Check: {q.question_en}</strong></p>
                  {q.options.map((opt, idx) => (
                    <label key={idx} className="row" style={{ gap: "0.5rem", padding: "0.3rem 0" }}>
                      <input
                        type="radio"
                        name={q.id}
                        checked={answers[q.id] === idx}
                        onChange={() => setAnswers({ ...answers, [q.id]: idx })}
                      />
                      <span>{opt}</span>
                    </label>
                  ))}
                  {current.progress.completed && (
                    <Alert kind="success">Score: {current.progress.score}/{current.progress.total_questions}. {q.explanation_en}</Alert>
                  )}
                </div>
              ))}

              <button type="button" className="primary" style={{ marginTop: "0.75rem" }} onClick={submitQuiz} disabled={saving}>
                {saving ? "Saving..." : "Complete Module"}
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// ---- 2. Allergen Awareness Cards ----

export function AwarenessCardsPage() {
  const { t, locale } = useI18n();
  const [cards, setCards] = useState<AwarenessCard[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api<AwarenessCard[]>("/indian/awareness").then(setCards).catch((e) => setError(e.message));
  }, []);

  return (
    <div className="page stack">
      <PageHeader title={t("awarenessTitle")} subtitle={t("awarenessSub")} />
      <Alert kind="info">Jurisdictions (EU, US, India) classify some allergens differently. Always verify labels for your specific region.</Alert>
      {error && <Alert kind="error">{error}</Alert>}
      {cards.length === 0 ? (
        <Spinner />
      ) : (
        <div className="grid-auto">
          {cards.map((c) => (
            <div key={c.allergen_code} className="card">
              <div className="row between">
                <h3>{locale === "mr" && c.name_mr ? c.name_mr : locale === "hi" && c.name_hi ? c.name_hi : c.name_en}</h3>
                <span className="pill info">{c.verification_status}</span>
              </div>
              <p className="muted" style={{ fontSize: "0.85rem" }}>{c.name_en} · {c.name_mr} · {c.name_hi}</p>
              <p><strong>Other label names:</strong> {c.alternative_names.join(", ")}</p>
              <p><strong>Indian dishes:</strong> {c.indian_food_examples.join(", ")}</p>
              <p><strong>Packaged foods:</strong> {c.packaged_examples.join(", ")}</p>
              <p><strong>Hidden sources:</strong> {c.hidden_sources.join("; ")}</p>
              <Link to={`/explore/ingredients?allergen=${c.allergen_code}`} className="btn secondary small">
                Explore {c.allergen_code} ingredients →
              </Link>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ---- 3. Community Ingredient Corrections ----

export function CorrectionsPage() {
  const { t } = useI18n();
  const [sp] = useSearchParams();
  const [targetType, setTargetType] = useState(sp.get("target_type") || "ingredient");
  const [targetSlug, setTargetSlug] = useState(sp.get("target_slug") || "");
  const [kind, setKind] = useState("missing_alias");
  const [proposed, setProposed] = useState("");
  const [evidenceUrl, setEvidenceUrl] = useState("");
  const [note, setNote] = useState("");
  const [mine, setMine] = useState<{ id: number; target_type: string; target_slug: string; correction_kind: string; status: string; reviewer_note: string }[]>([]);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  function loadMine() {
    api<typeof mine>("/indian/corrections/mine").then(setMine).catch(() => {});
  }

  useEffect(() => {
    loadMine();
  }, []);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setMsg("");
    try {
      await api("/indian/corrections", {
        method: "POST",
        json: {
          target_type: targetType,
          target_slug: targetSlug,
          correction_kind: kind,
          proposed_value: { value: proposed },
          evidence_url: evidenceUrl,
          note,
        },
      });
      setMsg("Correction submitted for administrator review. Verified knowledge does not change until approved.");
      setNote("");
      setProposed("");
      loadMine();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <div className="page stack">
      <PageHeader title={t("correctionsTitle")} subtitle={t("correctionsSub")} />
      {msg && <Alert kind="success">{msg}</Alert>}
      {error && <Alert kind="error">{error}</Alert>}

      <form className="card" onSubmit={onSubmit}>
        <div className="row" style={{ gap: "0.75rem", flexWrap: "wrap" }}>
          <div style={{ flex: "1 1 180px" }}>
            <label htmlFor="cor-type">Target</label>
            <select id="cor-type" value={targetType} onChange={(e) => setTargetType(e.target.value)}>
              <option value="ingredient">Indian Ingredient</option>
              <option value="dish">Indian Dish</option>
              <option value="alias">Alternate Name / Alias</option>
              <option value="translation">Marathi / Hindi Translation</option>
              <option value="product">Packaged Product</option>
            </select>
          </div>
          <div style={{ flex: "1 1 180px" }}>
            <label htmlFor="cor-slug">Item slug or name</label>
            <input id="cor-slug" value={targetSlug} onChange={(e) => setTargetSlug(e.target.value)} placeholder="e.g. hing, besan, misal-pav" />
          </div>
          <div style={{ flex: "1 1 180px" }}>
            <label htmlFor="cor-kind">Correction type</label>
            <select id="cor-kind" value={kind} onChange={(e) => setKind(e.target.value)}>
              <option value="missing_alias">Missing alternate name</option>
              <option value="allergen_mapping">Incorrect allergen mapping</option>
              <option value="translation_fix">Translation fix</option>
              <option value="missing_ingredient">Missing ingredient</option>
              <option value="outdated_info">Outdated information</option>
            </select>
          </div>
        </div>
        <label htmlFor="cor-prop" style={{ marginTop: "0.75rem" }}>Proposed value</label>
        <input id="cor-prop" value={proposed} onChange={(e) => setProposed(e.target.value)} placeholder="Exact name, translation, or mapping..." />
        <label htmlFor="cor-ev" style={{ marginTop: "0.75rem" }}>Source / Evidence URL (optional)</label>
        <input id="cor-ev" value={evidenceUrl} onChange={(e) => setEvidenceUrl(e.target.value)} placeholder="https://..." />
        <label htmlFor="cor-note" style={{ marginTop: "0.75rem" }}>Explanation (required)</label>
        <textarea id="cor-note" rows={3} value={note} onChange={(e) => setNote(e.target.value)} required minLength={5} />
        <button type="submit" className="primary" style={{ marginTop: "0.75rem" }}>Submit for Review</button>
      </form>

      {mine.length > 0 && (
        <div className="card">
          <h2>My Submitted Corrections</h2>
          <ul>
            {mine.map((m) => (
              <li key={m.id} style={{ padding: "0.4rem 0" }}>
                <span className="pill">{m.status}</span> <strong>{m.target_type}</strong> {m.target_slug && `(${m.target_slug})`} — {m.correction_kind}
                {m.reviewer_note && <div><small className="muted">Reviewer: {m.reviewer_note}</small></div>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
