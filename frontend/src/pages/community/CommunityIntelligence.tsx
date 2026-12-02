import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../../api/client";
import { useSync } from "../../api/sync";
import { XIcon } from "../../components/Icons";
import { Alert, PageHeader, Spinner } from "../../components/ui";

interface DiscoveryItem {
  restaurant_id: number;
  restaurant_name: string;
  menu_item_id: number;
  dish_name: string;
  category: string;
  availability_status: string;
  verification_status: string;
  last_updated?: string | null;
  declared_allergens: string[];
  matching_user_allergens: string[];
  ingredient_count: number;
  incomplete_warning: boolean;
  community_report_count: number;
  is_following: boolean;
}

interface CommunityReportItem {
  id: number;
  restaurant_id: number;
  restaurant_name: string;
  menu_item_id: number;
  dish_name: string;
  category: string;
  status: string;
  visit_date?: string | null;
  relevant_allergens: string[];
  disclosed_ingredients: string;
  cross_contact_discussed?: boolean | null;
  experience_summary: string;
  written_feedback: string;
  rating?: number | null;
  proposed_ingredients?: Array<{ name: string; quantity_label?: string; notes?: string }> | null;
  proposed_allergens?: string[] | null;
  proposed_change_note?: string;
  created_at?: string | null;
  responses: Array<{ id: number; action_type: string; response_text: string; created_at?: string | null }>;
  moderation_decisions?: Array<{ id: number; decision: string; new_status: string; notes: string; created_at?: string | null }>;
}

interface DishInsights {
  restaurant: { id: number; name: string; cuisine: string };
  dish: {
    menu_item_id: number;
    dish_name: string;
    description: string;
    availability_status: string;
    version_number: number;
    verification_status: string;
    declaration_source: string;
    preparation_notes: string;
    last_updated?: string | null;
    ingredients: Array<{ name: string; quantity_label?: string; notes?: string }>;
    declared_allergens: string[];
    cross_contacts: Array<{ allergen_code: string; level: string; kind: string; description: string }>;
  };
  trust_labels: {
    source_label: string;
    verification_label: string;
    has_disputed_reports: boolean;
    has_reports_under_review: boolean;
    safety_notice: string;
  };
  community_summary: {
    total_reports: number;
    disputed_count: number;
    under_review_count: number;
    commonly_reported_concerns: Record<string, number>;
  };
  experiences: CommunityReportItem[];
  is_following_dish: boolean;
  is_following_restaurant: boolean;
}

export function CustomerCommunityPage() {
  const { subscribeRoom, unsubscribeRoom, onEvent } = useSync();
  const [items, setItems] = useState<DiscoveryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [q, setQ] = useState("");
  const [verifiedOnly, setVerifiedOnly] = useState(false);
  const [followedOnly, setFollowedOnly] = useState(false);

  const [selected, setSelected] = useState<{ restaurantId: number; menuItemId: number } | null>(null);
  const [insights, setInsights] = useState<DishInsights | null>(null);
  const [insightsLoading, setInsightsLoading] = useState(false);
  const [filterType, setFilterType] = useState("all");
  const modalTitleRef = useRef<HTMLHeadingElement>(null);

  // Report form state
  const [category, setCategory] = useState("missing_ingredient");
  const [summary, setSummary] = useState("");
  const [disclosed, setDisclosed] = useState("");
  const [feedback, setFeedback] = useState("");
  const [isPublic, setIsPublic] = useState(true);
  const [shareAllergens, setShareAllergens] = useState(false);
  const [consentAccepted, setConsentAccepted] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<{ summary?: string; consent?: string }>({});
  const [submitting, setSubmitting] = useState(false);
  const [submitMsg, setSubmitMsg] = useState("");

  const loadDiscovery = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams();
      if (q.trim()) params.set("q", q.trim());
      if (verifiedOnly) params.set("has_verified_info", "true");
      if (followedOnly) params.set("followed_only", "true");
      const data = await api<{ items: DiscoveryItem[] }>(`/community/discovery?${params.toString()}`);
      setItems(data.items);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load community discovery.");
    } finally {
      setLoading(false);
    }
  }, [q, verifiedOnly, followedOnly]);

  const loadInsights = useCallback(
    async (restaurantId: number, menuItemId: number) => {
      try {
        const data = await api<DishInsights>(
          `/community/restaurants/${restaurantId}/dishes/${menuItemId}/insights?filter_type=${encodeURIComponent(filterType)}`
        );
        setInsights(data);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Failed to load dish insights.");
      }
    },
    [filterType]
  );

  useEffect(() => {
    loadDiscovery();
  }, [loadDiscovery]);

  useEffect(() => {
    if (!selected) return;
    const rRoom = `public:restaurant:${selected.restaurantId}`;
    const dRoom = `public:dish:${selected.menuItemId}`;
    subscribeRoom(rRoom);
    subscribeRoom(dRoom);
    loadInsights(selected.restaurantId, selected.menuItemId);
    return () => {
      unsubscribeRoom(rRoom);
      unsubscribeRoom(dRoom);
    };
  }, [selected, subscribeRoom, unsubscribeRoom, loadInsights]);

  useEffect(() => {
    return onEvent((ev) => {
      loadDiscovery();
      if (selected && (ev.menu_item_id === selected.menuItemId || ev.restaurant_id === selected.restaurantId)) {
        loadInsights(selected.restaurantId, selected.menuItemId);
      }
    });
  }, [onEvent, loadDiscovery, loadInsights, selected]);

  async function toggleFollowDish(menuItemId: number, following: boolean) {
    await api(`/community/follows/dishes/${menuItemId}`, {
      method: following ? "DELETE" : "POST",
    });
    loadDiscovery();
    if (selected?.menuItemId === menuItemId) {
      loadInsights(selected.restaurantId, selected.menuItemId);
    }
  }

  async function submitExperience(e: React.FormEvent) {
    e.preventDefault();
    if (!selected || submitting) return;
    const errs: { summary?: string; consent?: string } = {};
    if (summary.trim().length < 5) {
      errs.summary = "Please enter at least 5 characters describing what you observed.";
    }
    if (!consentAccepted) {
      errs.consent = "Please confirm consent before submitting your experience.";
    }
    if (errs.summary || errs.consent) {
      setFieldErrors(errs);
      return;
    }
    setFieldErrors({});
    setSubmitting(true);
    setSubmitMsg("");
    setError("");
    try {
      await api("/community/reports", {
        method: "POST",
        json: {
          restaurant_id: selected.restaurantId,
          menu_item_id: selected.menuItemId,
          category,
          experience_summary: summary.trim(),
          disclosed_ingredients: disclosed.trim(),
          written_feedback: feedback.trim(),
          is_public: isPublic,
          share_allergen_context: shareAllergens,
          consent_accepted: consentAccepted,
        },
      });
      setSummary("");
      setDisclosed("");
      setFeedback("");
      setConsentAccepted(false);
      setSubmitMsg("Experience submitted for restaurant & admin review.");
      loadInsights(selected.restaurantId, selected.menuItemId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not submit experience.");
    } finally {
      setSubmitting(false);
    }
  }

  useEffect(() => {
    if (!selected) return;
    setInsightsLoading(true);
    setSubmitMsg("");
    setFieldErrors({});
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") setSelected(null);
    };
    window.addEventListener("keydown", onKey);
    const timer = window.setTimeout(() => modalTitleRef.current?.focus(), 40);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.clearTimeout(timer);
    };
  }, [selected]);

  useEffect(() => {
    if (insights) setInsightsLoading(false);
  }, [insights]);

  return (
    <div className="page">
      <PageHeader
        title="Community Intelligence"
        subtitle="Conservative dish discovery, verified declarations, and moderated community experiences."
      />
      {error && <Alert kind="error">{error}</Alert>}
      {submitMsg && <Alert kind="success">{submitMsg}</Alert>}

      <section className="card" style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", alignItems: "center" }}>
        <input
          type="search"
          placeholder="Search restaurants or dishes..."
          value={q}
          onChange={(e) => setQ(e.target.value)}
          style={{ flex: "1 1 220px" }}
        />
        <label style={{ display: "flex", gap: "0.4rem", alignItems: "center" }}>
          <input type="checkbox" checked={verifiedOnly} onChange={(e) => setVerifiedOnly(e.target.checked)} />
          Verified declarations only
        </label>
        <label style={{ display: "flex", gap: "0.4rem", alignItems: "center" }}>
          <input type="checkbox" checked={followedOnly} onChange={(e) => setFollowedOnly(e.target.checked)} />
          Followed only
        </label>
      </section>

      {loading ? (
        <Spinner />
      ) : items.length === 0 ? (
        <section className="card">
          <p className="muted">No matching dishes found.</p>
        </section>
      ) : (
        <div style={{ display: "grid", gap: "0.75rem" }}>
          {items.map((it) => (
            <section key={it.menu_item_id} className="card">
              <div className="spread" style={{ gap: "0.75rem", flexWrap: "wrap" }}>
                <div>
                  <strong>{it.dish_name}</strong>{" "}
                  <small className="muted">at {it.restaurant_name}</small>
                  <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap", marginTop: "0.35rem" }}>
                    <span className={`badge ${it.verification_status === "verified" ? "ok" : "neutral"}`}>
                      {it.verification_status === "verified" ? "Verified" : "Unverified"}
                    </span>
                    {it.matching_user_allergens.length > 0 && (
                      <span className="badge o-PRESENT">
                        Matches your allergens: {it.matching_user_allergens.join(", ")}
                      </span>
                    )}
                    {it.incomplete_warning && (
                      <span className="badge o-UNKNOWN">Incomplete / unverified info</span>
                    )}
                    <span className="badge neutral">{it.community_report_count} community reports</span>
                  </div>
                </div>
                <div style={{ display: "flex", gap: "0.5rem" }}>
                  <button
                    type="button"
                    className="btn btn-sm"
                    onClick={() => toggleFollowDish(it.menu_item_id, it.is_following)}
                  >
                    {it.is_following ? "Following" : "Follow dish"}
                  </button>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => setSelected({ restaurantId: it.restaurant_id, menuItemId: it.menu_item_id })}
                  >
                    View Insights &amp; Report
                  </button>
                </div>
              </div>
            </section>
          ))}
        </div>
      )}

      {selected && (
        <div
          className="modal-backdrop"
          role="presentation"
          onMouseDown={(e) => {
            if (e.target === e.currentTarget) setSelected(null);
          }}
        >
          <section
            className="modal-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="dish-insights-title"
          >
            <div className="modal-header">
              <div>
                <h2 id="dish-insights-title" ref={modalTitleRef} tabIndex={-1} style={{ margin: 0 }}>
                  {insights ? `${insights.dish.dish_name} — ${insights.restaurant.name}` : "Dish Insights & Report"}
                </h2>
                {insights && (
                  <small className="muted">
                    {insights.trust_labels.source_label} · {insights.trust_labels.verification_label} · Version {insights.dish.version_number}
                  </small>
                )}
              </div>
              <button
                type="button"
                className="icon-btn"
                aria-label="Close dish insights dialog"
                onClick={() => setSelected(null)}
              >
                <XIcon size={18} />
              </button>
            </div>

            <div className="modal-body stack">
              {error && <Alert kind="error">{error}</Alert>}
              {submitMsg && <Alert kind="success">{submitMsg}</Alert>}

              {insightsLoading || !insights ? (
                <Spinner label="Loading dish insights..." />
              ) : (
                <>
                  <Alert kind="info">{insights.trust_labels.safety_notice}</Alert>

                  <div className="card-subtle" style={{ padding: "0.85rem 1rem" }}>
                    <strong>Current Declaration</strong>
                    <p style={{ margin: "0.3rem 0" }}>
                      <strong>Ingredients:</strong>{" "}
                      {insights.dish.ingredients.length
                        ? insights.dish.ingredients.map((i) => (i.quantity_label ? `${i.name} (${i.quantity_label})` : i.name)).join(", ")
                        : "Not listed"}
                    </p>
                    <p style={{ margin: "0.25rem 0 0" }}>
                      <strong>Declared allergens:</strong>{" "}
                      {insights.dish.declared_allergens.length ? insights.dish.declared_allergens.join(", ") : "None listed"}
                    </p>
                  </div>

                  <div>
                    <div className="spread" style={{ marginBottom: "0.5rem" }}>
                      <strong>Community Experiences ({insights.community_summary.total_reports})</strong>
                      <select
                        aria-label="Filter community experiences"
                        value={filterType}
                        onChange={(e) => setFilterType(e.target.value)}
                        style={{ width: "auto" }}
                      >
                        <option value="all">All experiences</option>
                        <option value="ingredient_concerns">Ingredient concerns</option>
                        <option value="cross_contact_concerns">Cross-contact concerns</option>
                        <option value="restaurant_responses">With restaurant responses</option>
                        <option value="verified_updates">Verified updates</option>
                      </select>
                    </div>

                    {insights.experiences.length === 0 ? (
                      <p className="muted" style={{ margin: 0 }}>No public community experiences for this filter.</p>
                    ) : (
                      <ul className="plain" style={{ display: "grid", gap: "0.5rem" }}>
                        {insights.experiences.map((exp) => (
                          <li key={exp.id} className="card" style={{ padding: "0.75rem" }}>
                            <div className="spread">
                              <span className="badge neutral">{exp.category.replace(/_/g, " ")}</span>
                              <span className="badge neutral">{exp.status}</span>
                            </div>
                            <p style={{ margin: "0.35rem 0" }}>{exp.experience_summary}</p>
                            {exp.disclosed_ingredients && (
                              <small className="muted">Disclosed: {exp.disclosed_ingredients}</small>
                            )}
                            {exp.responses.map((resp) => (
                              <div key={resp.id} style={{ marginTop: "0.4rem", paddingLeft: "0.75rem", borderLeft: "2px solid var(--ag-primary)" }}>
                                <small><strong>Restaurant response ({resp.action_type}):</strong> {resp.response_text}</small>
                              </div>
                            ))}
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>

                  <form onSubmit={submitExperience} className="card-subtle" style={{ padding: "1rem", display: "grid", gap: "0.65rem" }} noValidate>
                    <h3 style={{ margin: 0 }}>Submit Food Experience</h3>
                    <p className="muted" style={{ margin: 0, fontSize: "0.88rem" }}>
                      Share what staff told you or what you observed. Unverified reports are reviewed before affecting dish declarations.
                    </p>
                    <label className="field">
                      <span className="field-label">Report category</span>
                      <select value={category} onChange={(e) => setCategory(e.target.value)}>
                        <option value="missing_ingredient">Missing ingredient</option>
                        <option value="confirmed_ingredient">Restaurant confirmed ingredient</option>
                        <option value="cross_contact_unclear">Cross-contact precautions unclear</option>
                        <option value="outdated_menu">Menu information outdated</option>
                        <option value="additional_allergen_info">Additional allergen info provided</option>
                        <option value="reaction_concern">Experienced a concern after eating</option>
                        <option value="info_mismatch">Dish info differed from published</option>
                      </select>
                    </label>
                    <label className="field">
                      <span className="field-label">What did you observe or learn? <span className="req-mark">*</span></span>
                      <textarea
                        required
                        minLength={5}
                        rows={3}
                        placeholder="Describe what you observed or were told (no private health details needed)..."
                        value={summary}
                        aria-invalid={Boolean(fieldErrors.summary)}
                        onChange={(e) => {
                          setSummary(e.target.value);
                          if (fieldErrors.summary) setFieldErrors((prev) => ({ ...prev, summary: undefined }));
                        }}
                      />
                      {fieldErrors.summary && <small className="field-error">{fieldErrors.summary}</small>}
                    </label>
                    <input
                      type="text"
                      placeholder="Ingredients disclosed by staff (optional)"
                      value={disclosed}
                      onChange={(e) => setDisclosed(e.target.value)}
                    />
                    <input
                      type="text"
                      placeholder="Optional written feedback"
                      value={feedback}
                      onChange={(e) => setFeedback(e.target.value)}
                    />
                    <div style={{ display: "grid", gap: "0.4rem" }}>
                      <label style={{ display: "flex", gap: "0.45rem", alignItems: "center" }}>
                        <input type="checkbox" checked={isPublic} onChange={(e) => setIsPublic(e.target.checked)} />
                        Visible in public community insights
                      </label>
                      <label style={{ display: "flex", gap: "0.45rem", alignItems: "center" }}>
                        <input type="checkbox" checked={shareAllergens} onChange={(e) => setShareAllergens(e.target.checked)} />
                        Share relevant allergen context
                      </label>
                      <label style={{ display: "flex", gap: "0.45rem", alignItems: "center" }}>
                        <input
                          type="checkbox"
                          checked={consentAccepted}
                          onChange={(e) => {
                            setConsentAccepted(e.target.checked);
                            if (fieldErrors.consent) setFieldErrors((prev) => ({ ...prev, consent: undefined }));
                          }}
                        />
                        <span>I confirm this reflects my observation and consent to moderation review. <span className="req-mark">*</span></span>
                      </label>
                      {fieldErrors.consent && <small className="field-error">{fieldErrors.consent}</small>}
                    </div>
                    <div className="row" style={{ justifyContent: "flex-end", gap: "0.5rem" }}>
                      <button type="button" className="secondary" onClick={() => setSelected(null)}>
                        Cancel
                      </button>
                      <button type="submit" className="primary" disabled={submitting}>
                        {submitting ? "Submitting..." : "Submit Experience"}
                      </button>
                    </div>
                  </form>
                </>
              )}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}

export function RestaurantCommunityPage() {
  const { onEvent } = useSync();
  const [reports, setReports] = useState<CommunityReportItem[]>([]);
  const [analytics, setAnalytics] = useState<{
    total_reports: number;
    pending_responses: number;
    resolved_reports: number;
    disputed_reports: number;
    by_dish: Record<string, number>;
    by_category: Record<string, number>;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [activeId, setActiveId] = useState<number | null>(null);
  const [actionType, setActionType] = useState("respond");
  const [responseText, setResponseText] = useState("");
  const [proposedIngs, setProposedIngs] = useState("");
  const [proposedAllergens, setProposedAllergens] = useState("");

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [repData, anData] = await Promise.all([
        api<{ items: CommunityReportItem[] }>("/community/restaurant/reports"),
        api<typeof analytics>("/community/restaurant/analytics"),
      ]);
      setReports(repData.items);
      setAnalytics(anData);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load restaurant community data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
    return onEvent(() => loadAll());
  }, [loadAll, onEvent]);

  async function sendResponse(e: React.FormEvent) {
    e.preventDefault();
    if (!activeId) return;
    setError("");
    setMsg("");
    try {
      await api(`/community/restaurant/reports/${activeId}/respond`, {
        method: "POST",
        json: {
          action_type: actionType,
          response_text: responseText,
          proposed_ingredients:
            actionType === "propose_correction"
              ? proposedIngs
                  .split(",")
                  .map((s) => s.trim())
                  .filter(Boolean)
                  .map((name) => ({ name }))
              : undefined,
          proposed_allergens:
            actionType === "propose_correction"
              ? proposedAllergens
                  .split(",")
                  .map((s) => s.trim())
                  .filter(Boolean)
              : undefined,
          proposed_change_note: responseText,
        },
      });
      setMsg("Response recorded and sent to customer/admin.");
      setActiveId(null);
      setResponseText("");
      loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to send response.");
    }
  }

  return (
    <div className="page">
      <PageHeader
        title="Restaurant Community Reports & Analytics"
        subtitle="Review customer experiences, propose verified corrections, and track feedback trends."
      />
      {error && <Alert kind="error">{error}</Alert>}
      {msg && <Alert kind="success">{msg}</Alert>}

      {analytics && (
        <section className="card" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: "0.75rem" }}>
          <div><small className="muted">Total Reports</small><div style={{ fontSize: "1.4rem", fontWeight: 700 }}>{analytics.total_reports}</div></div>
          <div><small className="muted">Pending</small><div style={{ fontSize: "1.4rem", fontWeight: 700 }}>{analytics.pending_responses}</div></div>
          <div><small className="muted">Resolved / Approved</small><div style={{ fontSize: "1.4rem", fontWeight: 700 }}>{analytics.resolved_reports}</div></div>
          <div><small className="muted">Disputed</small><div style={{ fontSize: "1.4rem", fontWeight: 700 }}>{analytics.disputed_reports}</div></div>
        </section>
      )}

      {loading ? (
        <Spinner />
      ) : reports.length === 0 ? (
        <section className="card"><p className="muted">No community reports yet.</p></section>
      ) : (
        <div style={{ display: "grid", gap: "0.75rem" }}>
          {reports.map((r) => (
            <section key={r.id} className="card">
              <div className="spread">
                <strong>#{r.id} · {r.dish_name}</strong>
                <span className="badge neutral">{r.status}</span>
              </div>
              <p style={{ margin: "0.35rem 0" }}>{r.experience_summary}</p>
              <small className="muted">Category: {r.category.replace(/_/g, " ")}</small>
              <div style={{ marginTop: "0.5rem" }}>
                <button type="button" className="btn btn-sm btn-primary" onClick={() => setActiveId(r.id)}>
                  Respond / Propose Correction
                </button>
              </div>
            </section>
          ))}
        </div>
      )}

      {activeId && (
        <form onSubmit={sendResponse} className="card" style={{ marginTop: "1rem", display: "grid", gap: "0.6rem" }}>
          <h3>Respond to Report #{activeId}</h3>
          <select value={actionType} onChange={(e) => setActionType(e.target.value)}>
            <option value="respond">Respond to customer</option>
            <option value="confirm_ingredient">Confirm ingredient</option>
            <option value="propose_correction">Propose ingredient/allergen correction (requires Admin approval)</option>
            <option value="clarify_cross_contact">Clarify cross-contact precautions</option>
            <option value="dispute">Dispute report (retains original submission)</option>
          </select>
          <textarea
            required
            minLength={3}
            placeholder="Response or explanation..."
            value={responseText}
            onChange={(e) => setResponseText(e.target.value)}
          />
          {actionType === "propose_correction" && (
            <>
              <input
                type="text"
                placeholder="Proposed ingredients (comma-separated, e.g. paneer, cream, cashew paste)"
                value={proposedIngs}
                onChange={(e) => setProposedIngs(e.target.value)}
              />
              <input
                type="text"
                placeholder="Proposed allergen codes (comma-separated, e.g. milk, tree_nuts)"
                value={proposedAllergens}
                onChange={(e) => setProposedAllergens(e.target.value)}
              />
            </>
          )}
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <button type="submit" className="btn btn-primary">Submit</button>
            <button type="button" className="btn" onClick={() => setActiveId(null)}>Cancel</button>
          </div>
        </form>
      )}
    </div>
  );
}

export function AdminCommunityPage() {
  const { onEvent } = useSync();
  const [reports, setReports] = useState<CommunityReportItem[]>([]);
  const [audit, setAudit] = useState<Array<{ id: number; action: string; user_role: string; entity_type: string; reason: string; approval_status: string; created_at?: string | null }>>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [notes, setNotes] = useState<Record<number, string>>({});

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [repData, audData] = await Promise.all([
        api<{ items: CommunityReportItem[] }>("/community/admin/reports"),
        api<{ items: typeof audit }>("/community/admin/audit?page_size=20"),
      ]);
      setReports(repData.items);
      setAudit(audData.items);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load admin moderation queue.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
    return onEvent(() => loadAll());
  }, [loadAll, onEvent]);

  async function moderate(reportId: number, decision: string) {
    setError("");
    setMsg("");
    try {
      await api(`/community/admin/reports/${reportId}/moderate`, {
        method: "POST",
        json: { decision, notes: notes[reportId] || `Admin decision: ${decision}` },
      });
      setMsg(`Report #${reportId} updated (${decision}).`);
      loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Moderation failed.");
    }
  }

  return (
    <div className="page">
      <PageHeader
        title="Admin Community Moderation & Audit"
        subtitle="Review customer reports, restaurant-proposed corrections, disputes, and full audit history."
      />
      {error && <Alert kind="error">{error}</Alert>}
      {msg && <Alert kind="success">{msg}</Alert>}

      {loading ? (
        <Spinner />
      ) : (
        <div style={{ display: "grid", gap: "0.75rem" }}>
          {reports.map((r) => (
            <section key={r.id} className="card">
              <div className="spread">
                <strong>#{r.id} · {r.restaurant_name} — {r.dish_name}</strong>
                <span className="badge neutral">{r.status}</span>
              </div>
              <p style={{ margin: "0.35rem 0" }}>{r.experience_summary}</p>
              {r.proposed_ingredients && (
                <div style={{ margin: "0.4rem 0", padding: "0.5rem", background: "rgba(15,118,110,0.06)", borderRadius: 6 }}>
                  <small>
                    <strong>Proposed correction:</strong>{" "}
                    {r.proposed_ingredients.map((i) => i.name).join(", ")} | Allergens:{" "}
                    {(r.proposed_allergens || []).join(", ") || "none"}
                  </small>
                </div>
              )}
              <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginTop: "0.5rem" }}>
                <input
                  type="text"
                  placeholder="Moderation note..."
                  value={notes[r.id] || ""}
                  onChange={(e) => setNotes((prev) => ({ ...prev, [r.id]: e.target.value }))}
                  style={{ flex: "1 1 200px" }}
                />
                <button type="button" className="btn btn-primary btn-sm" onClick={() => moderate(r.id, "approve")}>Approve</button>
                <button type="button" className="btn btn-sm" onClick={() => moderate(r.id, "reject")}>Reject</button>
                <button type="button" className="btn btn-sm" onClick={() => moderate(r.id, "escalate_dispute")}>Escalate</button>
                <button type="button" className="btn btn-sm" onClick={() => moderate(r.id, "resolve")}>Resolve</button>
              </div>
            </section>
          ))}
        </div>
      )}

      <section className="card" style={{ marginTop: "1.25rem" }}>
        <h3>Recent Audit Trail</h3>
        {audit.length === 0 ? (
          <p className="muted">No audit entries yet.</p>
        ) : (
          <ul className="plain" style={{ display: "grid", gap: "0.35rem" }}>
            {audit.map((a) => (
              <li key={a.id}>
                <small>
                  <strong>{a.action}</strong> ({a.user_role || "system"}) · {a.entity_type} · {a.approval_status}
                  {a.reason && ` — ${a.reason}`}
                </small>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
