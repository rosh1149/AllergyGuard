import { useCallback, useEffect, useState } from "react";
import { api } from "../../api/client";
import { Alert, PageHeader, Spinner } from "../../components/ui";

interface ReviewerTasks {
  proposals: Array<{
    id: number;
    kind: string;
    payload: Record<string, unknown>;
    reason: string;
    source: string;
    status: string;
    reviewer_recommendation: string;
    reviewer_notes: string;
    created_at?: string | null;
  }>;
  reports: Array<{
    id: number;
    restaurant_name: string;
    dish_name: string;
    category: string;
    status: string;
    experience_summary: string;
    proposed_ingredients?: Array<{ name: string }> | null;
    proposed_allergens?: string[] | null;
    proposed_change_note?: string;
    reviewer_recommendation: string;
    reviewer_notes: string;
    created_at?: string | null;
  }>;
  contributions: Array<{
    id: number;
    ingredient_name: string;
    normalized_concept: string;
    detected_allergen: string;
    product_name: string;
    brand: string;
    dish_name: string;
    evidence_source: string;
    label_details: string;
    status: string;
    confirmation_count: number;
    dispute_count: number;
    reviewer_recommendation: string;
    reviewer_notes: string;
  }>;
  uncertain_matches: Array<{ id: number; kind: string; key: string; summary: string; occurrences: number }>;
}

export function ReviewerDashboardPage() {
  const [tasks, setTasks] = useState<ReviewerTasks | null>(null);
  const [statusFilter, setStatusFilter] = useState<"pending" | "completed" | "all">("pending");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [notes, setNotes] = useState<Record<string, string>>({});

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api<ReviewerTasks>(`/api/reviewer/tasks?status_filter=${statusFilter}`);
      setTasks(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load review tasks.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    load();
  }, [load]);

  async function submitRecommendation(
    kind: "proposals" | "reports" | "contributions",
    id: number,
    recommendation: string
  ) {
    const key = `${kind}-${id}`;
    const noteText = (notes[key] || "").trim() || `Technical check completed: ${recommendation.replace(/_/g, " ")}`;
    setError("");
    setMsg("");
    try {
      await api(`/api/reviewer/${kind}/${id}/recommend`, {
        method: "POST",
        json: { recommendation, notes: noteText },
      });
      setMsg("Review saved and sent to Knowledge Admin for final approval.");
      load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save review.");
    }
  }

  return (
    <div className="page">
      <PageHeader
        title="Knowledge Reviewer Workspace"
        subtitle="Your job is to verify knowledge and evidence before final approval. Open a review, inspect the evidence, add notes, and recommend a decision."
      />
      {error && <Alert kind="error">{error}</Alert>}
      {msg && <Alert kind="success">{msg}</Alert>}

      <div className="row" style={{ gap: "0.5rem", marginBottom: "1rem" }}>
        {(["pending", "completed", "all"] as const).map((f) => (
          <button
            key={f}
            type="button"
            className={`btn btn-sm ${statusFilter === f ? "btn-primary" : ""}`}
            onClick={() => setStatusFilter(f)}
          >
            {f === "pending" ? "Pending Verification" : f === "completed" ? "Completed Reviews" : "All"}
          </button>
        ))}
      </div>

      {loading || !tasks ? (
        <Spinner />
      ) : (
        <div className="stack">
          <section className="card">
            <h2>1. Proposed Knowledge Changes ({tasks.proposals.length})</h2>
            {tasks.proposals.length === 0 ? (
              <p className="muted">No knowledge proposals in this view.</p>
            ) : (
              <div className="stack-sm">
                {tasks.proposals.map((p) => {
                  const key = `proposals-${p.id}`;
                  return (
                    <div key={p.id} className="card" style={{ padding: "0.85rem" }}>
                      <div className="spread">
                        <strong>Proposal #{p.id} · {p.kind.replace(/_/g, " ")}</strong>
                        <span className="badge neutral">{p.status}</span>
                      </div>
                      <p style={{ margin: "0.35rem 0" }}>{p.reason || "No reason provided."}</p>
                      <small className="muted">Source: {p.source || "Not stated"} · Details: {JSON.stringify(p.payload)}</small>
                      {p.reviewer_recommendation && (
                        <div style={{ marginTop: "0.35rem" }}>
                          <small><strong>Your recommendation:</strong> {p.reviewer_recommendation} — {p.reviewer_notes}</small>
                        </div>
                      )}
                      {p.status === "pending" && (
                        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginTop: "0.6rem" }}>
                          <input
                            type="text"
                            placeholder="Add technical verification notes..."
                            value={notes[key] || ""}
                            onChange={(e) => setNotes((prev) => ({ ...prev, [key]: e.target.value }))}
                            style={{ flex: "1 1 200px" }}
                          />
                          <button type="button" className="btn btn-primary btn-sm" onClick={() => submitRecommendation("proposals", p.id, "recommend_approve")}>
                            Recommend Approve
                          </button>
                          <button type="button" className="btn btn-sm" onClick={() => submitRecommendation("proposals", p.id, "needs_evidence")}>
                            Needs Evidence
                          </button>
                          <button type="button" className="btn btn-sm" onClick={() => submitRecommendation("proposals", p.id, "recommend_reject")}>
                            Recommend Reject
                          </button>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          <section className="card">
            <h2>2. Restaurant Reports &amp; Proposed Corrections ({tasks.reports.length})</h2>
            {tasks.reports.length === 0 ? (
              <p className="muted">No restaurant reports needing verification.</p>
            ) : (
              <div className="stack-sm">
                {tasks.reports.map((r) => {
                  const key = `reports-${r.id}`;
                  return (
                    <div key={r.id} className="card" style={{ padding: "0.85rem" }}>
                      <div className="spread">
                        <strong>Report #{r.id} · {r.restaurant_name} — {r.dish_name}</strong>
                        <span className="badge neutral">{r.status}</span>
                      </div>
                      <p style={{ margin: "0.35rem 0" }}>{r.experience_summary}</p>
                      {r.proposed_ingredients && (
                        <small className="muted">
                          Proposed ingredients: {r.proposed_ingredients.map((i) => i.name).join(", ")} · Allergens: {(r.proposed_allergens || []).join(", ") || "none"}
                        </small>
                      )}
                      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginTop: "0.6rem" }}>
                        <input
                          type="text"
                          placeholder="Add evidence check notes..."
                          value={notes[key] || ""}
                          onChange={(e) => setNotes((prev) => ({ ...prev, [key]: e.target.value }))}
                          style={{ flex: "1 1 200px" }}
                        />
                        <button type="button" className="btn btn-primary btn-sm" onClick={() => submitRecommendation("reports", r.id, "recommend_approve")}>
                          Recommend Approve
                        </button>
                        <button type="button" className="btn btn-sm" onClick={() => submitRecommendation("reports", r.id, "return_for_correction")}>
                          Return for Correction
                        </button>
                        <button type="button" className="btn btn-sm" onClick={() => submitRecommendation("reports", r.id, "recommend_reject")}>
                          Recommend Reject
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          <section className="card">
            <h2>3. Community Shared Findings ({tasks.contributions.length})</h2>
            {tasks.contributions.length === 0 ? (
              <p className="muted">No community findings awaiting review.</p>
            ) : (
              <div className="stack-sm">
                {tasks.contributions.map((c) => {
                  const key = `contributions-${c.id}`;
                  return (
                    <div key={c.id} className="card" style={{ padding: "0.85rem" }}>
                      <div className="spread">
                        <strong>Finding #{c.id} · {c.ingredient_name} ({c.detected_allergen || "unlinked"})</strong>
                        <span className="badge neutral">{c.status}</span>
                      </div>
                      <p style={{ margin: "0.35rem 0" }}>{c.label_details || "No extra label notes."}</p>
                      <small className="muted">
                        Source: {c.evidence_source} · Confirmations: {c.confirmation_count} · Disputes: {c.dispute_count}
                      </small>
                      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginTop: "0.6rem" }}>
                        <input
                          type="text"
                          placeholder="Add technical notes..."
                          value={notes[key] || ""}
                          onChange={(e) => setNotes((prev) => ({ ...prev, [key]: e.target.value }))}
                          style={{ flex: "1 1 200px" }}
                        />
                        <button type="button" className="btn btn-primary btn-sm" onClick={() => submitRecommendation("contributions", c.id, "recommend_approve")}>
                          Recommend Approve
                        </button>
                        <button type="button" className="btn btn-sm" onClick={() => submitRecommendation("contributions", c.id, "recommend_reject")}>
                          Recommend Reject
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
