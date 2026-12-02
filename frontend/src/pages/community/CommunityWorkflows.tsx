import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api } from "../../api/client";
import { Alert, PageHeader, Spinner } from "../../components/ui";

export interface CommunityContributionItem {
  id: number;
  display_author: string;
  source_kind: string;
  normalized_concept: string;
  ingredient_name: string;
  detected_allergen: string;
  product_name: string;
  brand: string;
  product_variant: string;
  restaurant_id?: number | null;
  restaurant_name: string;
  branch_id?: number | null;
  branch_name: string;
  dish_name: string;
  evidence_source: string;
  observation_date?: string | null;
  label_details: string;
  status: string;
  confirmation_count: number;
  dispute_count: number;
  exact_branch_match?: boolean;
  has_conflict?: boolean;
  created_at?: string | null;
}

export function RestaurantFeedbackPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const restaurantId = Number(params.get("restaurantId") || 0);
  const menuItemId = Number(params.get("dishId") || 0);
  const dishName = params.get("dishName") || "Dish";

  const [category, setCategory] = useState("missing_ingredient");
  const [summary, setSummary] = useState("");
  const [disclosed, setDisclosed] = useState("");
  const [feedback, setFeedback] = useState("");
  const [isPublic, setIsPublic] = useState(true);
  const [shareAllergens, setShareAllergens] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const created = await api<{ id: number }>("/api/community/reports", {
        method: "POST",
        json: {
          restaurant_id: restaurantId,
          menu_item_id: menuItemId,
          category,
          experience_summary: summary,
          disclosed_ingredients: disclosed,
          written_feedback: feedback,
          is_public: isPublic,
          share_allergen_context: shareAllergens,
          consent_accepted: true,
        },
      });
      navigate(`/community/reports/${created.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not send feedback to restaurant.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="page narrow">
      <PageHeader
        title={`Send Feedback to Restaurant: ${dishName}`}
        subtitle="Send an allergy concern or question directly to the restaurant team. This is saved as a customer experience report—not as verified safety proof."
      />
      {error && <Alert kind="error">{error}</Alert>}
      {!restaurantId || !menuItemId ? (
        <section className="card">
          <p className="muted">Please select a restaurant dish from <Link to="/check/restaurant">Restaurant food</Link> or <Link to="/community">Community</Link> first.</p>
        </section>
      ) : (
        <form onSubmit={submit} className="card stack-sm">
          <label className="field">
            <span className="field-label">What happened?</span>
            <select value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="missing_ingredient">Ingredient information was missing</option>
              <option value="confirmed_ingredient">Staff confirmed an ingredient</option>
              <option value="cross_contact_unclear">Cross-contact precautions were unclear</option>
              <option value="outdated_menu">Menu information looked outdated</option>
              <option value="additional_allergen_info">Staff shared extra allergen details</option>
              <option value="reaction_concern">Had a concern after eating</option>
              <option value="info_mismatch">Dish did not match what was listed</option>
            </select>
          </label>
          <label className="field">
            <span className="field-label">Describe what you observed *</span>
            <textarea
              required
              minLength={5}
              placeholder="Write short, clear details (no private medical records needed)..."
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
            />
          </label>
          <label className="field">
            <span className="field-label">Ingredients mentioned by staff (optional)</span>
            <input type="text" value={disclosed} onChange={(e) => setDisclosed(e.target.value)} placeholder="e.g. cashew paste, butter" />
          </label>
          <label className="field">
            <span className="field-label">Extra note (optional)</span>
            <input type="text" value={feedback} onChange={(e) => setFeedback(e.target.value)} />
          </label>
          <label style={{ display: "flex", gap: "0.45rem", alignItems: "center" }}>
            <input type="checkbox" checked={isPublic} onChange={(e) => setIsPublic(e.target.checked)} />
            Allow anonymized note on public dish page
          </label>
          <label style={{ display: "flex", gap: "0.45rem", alignItems: "center" }}>
            <input type="checkbox" checked={shareAllergens} onChange={(e) => setShareAllergens(e.target.checked)} />
            Include my relevant allergen context
          </label>
          <div className="row" style={{ gap: "0.5rem" }}>
            <button type="submit" className="primary" disabled={busy}>
              {busy ? "Sending..." : "Send Feedback to Restaurant"}
            </button>
            <Link to="/check/restaurant" className="btn">Cancel</Link>
          </div>
        </form>
      )}
    </div>
  );
}

export function ReportDetailPage() {
  const { reportId } = useParams();
  const [report, setReport] = useState<{
    id: number;
    restaurant_name: string;
    dish_name: string;
    category: string;
    status: string;
    experience_summary: string;
    disclosed_ingredients: string;
    responses: Array<{ id: number; action_type: string; response_text: string; created_at?: string | null }>;
    created_at?: string | null;
  } | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<{ items: Array<NonNullable<typeof report>> }>("/api/community/reports/mine?page_size=50")
      .then((res) => {
        const found = res.items.find((x) => x.id === Number(reportId));
        if (!found) setError("Report not found.");
        else setReport(found);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Could not load report."));
  }, [reportId]);

  if (error) return <div className="page narrow"><Alert kind="error">{error}</Alert></div>;
  if (!report) return <div className="page narrow"><Spinner /></div>;

  return (
    <div className="page narrow stack">
      <PageHeader
        title={`Restaurant Report #${report.id}`}
        subtitle={`${report.dish_name} at ${report.restaurant_name}`}
      />
      <Alert kind="success">
        Your report was sent to {report.restaurant_name}. You can check updates here anytime.
      </Alert>
      <section className="card stack-sm">
        <div className="spread">
          <span className="badge neutral">{report.category.replace(/_/g, " ")}</span>
          <span className="badge neutral">{report.status}</span>
        </div>
        <p style={{ margin: 0 }}>{report.experience_summary}</p>
        {report.disclosed_ingredients && <small className="muted">Disclosed: {report.disclosed_ingredients}</small>}
        {report.responses.length > 0 && (
          <div style={{ marginTop: "0.5rem" }}>
            <strong>Restaurant Responses</strong>
            {report.responses.map((r) => (
              <div key={r.id} style={{ paddingLeft: "0.75rem", borderLeft: "2px solid var(--ag-primary)", marginTop: "0.35rem" }}>
                <small><strong>{r.action_type}:</strong> {r.response_text}</small>
              </div>
            ))}
          </div>
        )}
      </section>
      <div className="row" style={{ gap: "0.5rem" }}>
        <Link to="/community" className="btn">Back to Community</Link>
        <Link to="/check/restaurant" className="btn">Check Another Dish</Link>
      </div>
    </div>
  );
}

export function CommunitySharePage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();

  const [sourceKind, setSourceKind] = useState(params.get("sourceKind") || "packaged");
  const [ingredientName, setIngredientName] = useState(params.get("ingredient") || "");
  const [detectedAllergen, setDetectedAllergen] = useState(params.get("allergen") || "");
  const [productName, setProductName] = useState(params.get("product") || "");
  const [brand, setBrand] = useState(params.get("brand") || "");
  const [productVariant, setProductVariant] = useState(params.get("variant") || "");
  const [dishName, setDishName] = useState(params.get("dishName") || "");
  const [evidenceSource, setEvidenceSource] = useState(params.get("evidenceSource") || "manual");
  const [labelDetails, setLabelDetails] = useState(params.get("details") || "");
  const [anonymous, setAnonymous] = useState(true);
  const [confirmedAccuracy, setConfirmedAccuracy] = useState(false);
  const [consentShare, setConsentShare] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const restaurantId = params.get("restaurantId") ? Number(params.get("restaurantId")) : null;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const created = await api<{ id: number }>("/api/community/contributions", {
        method: "POST",
        json: {
          source_kind: sourceKind,
          ingredient_name: ingredientName,
          detected_allergen: detectedAllergen,
          product_name: productName,
          brand,
          product_variant: productVariant,
          restaurant_id: restaurantId,
          dish_name: dishName,
          evidence_source: evidenceSource,
          label_details: labelDetails,
          anonymous_display: anonymous,
          user_confirmed_accuracy: confirmedAccuracy,
          consent_to_share: consentShare,
        },
      });
      navigate(`/community/share/${created.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not share finding.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="page narrow">
      <PageHeader
        title="Share This Finding With the AllergyGuard Community"
        subtitle="Help other users spot ingredients and allergens on labels or menus. Personal health info is never shared."
      />
      {error && <Alert kind="error">{error}</Alert>}
      <form onSubmit={submit} className="card stack-sm">
        <label className="field">
          <span className="field-label">Where did you check this?</span>
          <select value={sourceKind} onChange={(e) => setSourceKind(e.target.value)}>
            <option value="packaged">Packaged product</option>
            <option value="restaurant">Restaurant dish</option>
            <option value="text">Ingredient list</option>
            <option value="ingredient">Single ingredient</option>
          </select>
        </label>
        <label className="field">
          <span className="field-label">Ingredient found *</span>
          <input required minLength={2} value={ingredientName} onChange={(e) => setIngredientName(e.target.value)} placeholder="e.g. sodium caseinate" />
        </label>
        <label className="field">
          <span className="field-label">Related allergen (optional)</span>
          <input value={detectedAllergen} onChange={(e) => setDetectedAllergen(e.target.value)} placeholder="e.g. milk" />
        </label>
        <div className="grid-2">
          <label className="field">
            <span className="field-label">Brand (optional)</span>
            <input value={brand} onChange={(e) => setBrand(e.target.value)} />
          </label>
          <label className="field">
            <span className="field-label">Product / Variant (optional)</span>
            <input value={productName || productVariant} onChange={(e) => { setProductName(e.target.value); setProductVariant(e.target.value); }} />
          </label>
        </div>
        <label className="field">
          <span className="field-label">Dish name (if restaurant)</span>
          <input value={dishName} onChange={(e) => setDishName(e.target.value)} />
        </label>
        <label className="field">
          <span className="field-label">How was this read?</span>
          <select value={evidenceSource} onChange={(e) => setEvidenceSource(e.target.value)}>
            <option value="manual">Typed by me</option>
            <option value="ocr">Photo scan (OCR)</option>
            <option value="label">Package label</option>
            <option value="menu">Restaurant menu</option>
          </select>
        </label>
        <label className="field">
          <span className="field-label">Label or menu details</span>
          <textarea value={labelDetails} onChange={(e) => setLabelDetails(e.target.value)} placeholder="Copy the exact wording you saw..." />
        </label>
        <label style={{ display: "flex", gap: "0.45rem", alignItems: "center" }}>
          <input type="checkbox" checked={anonymous} onChange={(e) => setAnonymous(e.target.checked)} />
          Hide my name (show as Anonymous community member)
        </label>
        <label style={{ display: "flex", gap: "0.45rem", alignItems: "center" }}>
          <input type="checkbox" required checked={confirmedAccuracy} onChange={(e) => setConfirmedAccuracy(e.target.checked)} />
          I confirm these label/menu details are accurate to the best of my knowledge.
        </label>
        <label style={{ display: "flex", gap: "0.45rem", alignItems: "center" }}>
          <input type="checkbox" required checked={consentShare} onChange={(e) => setConsentShare(e.target.checked)} />
          I agree to share this food finding with the AllergyGuard community.
        </label>
        <div className="row" style={{ gap: "0.5rem" }}>
          <button type="submit" className="primary" disabled={busy}>
            {busy ? "Sharing..." : "Share Finding With Community"}
          </button>
          <Link to="/community" className="btn">Cancel</Link>
        </div>
      </form>
    </div>
  );
}

export function ContributionDetailPage() {
  const { contributionId } = useParams();
  const [item, setItem] = useState<CommunityContributionItem | null>(null);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  function load() {
    api<CommunityContributionItem>(`/api/community/contributions/${contributionId}`)
      .then(setItem)
      .catch((e) => setError(e instanceof Error ? e.message : "Contribution not found."));
  }

  useEffect(() => {
    load();
  }, [contributionId]);

  async function react(kind: "confirm" | "dispute" | "outdated") {
    setError("");
    setMsg("");
    try {
      const updated = await api<CommunityContributionItem>(`/api/community/contributions/${contributionId}/react`, {
        method: "POST",
        json: { kind, note: "" },
      });
      setItem(updated);
      setMsg(`Recorded: ${kind}.`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not record feedback.");
    }
  }

  if (error) return <div className="page narrow"><Alert kind="error">{error}</Alert></div>;
  if (!item) return <div className="page narrow"><Spinner /></div>;

  return (
    <div className="page narrow stack">
      <PageHeader
        title={`Community Finding #${item.id}: ${item.ingredient_name}`}
        subtitle={`Shared by ${item.display_author} · Source: ${item.evidence_source}`}
      />
      <Alert kind="info">
        Community findings help you spot possible ingredients, but they are not verified allergen proofs until reviewed and approved by AllergyGuard.
      </Alert>
      {msg && <Alert kind="success">{msg}</Alert>}
      <section className="card stack-sm">
        <div className="spread">
          <strong>{item.ingredient_name}{item.detected_allergen ? ` → ${item.detected_allergen}` : ""}</strong>
          <span className="badge neutral">{item.status}</span>
        </div>
        {item.brand && <small className="muted">Brand: {item.brand} {item.product_variant ? `(${item.product_variant})` : ""}</small>}
        {item.dish_name && <small className="muted">Dish: {item.dish_name} {item.restaurant_name ? `at ${item.restaurant_name}` : ""}</small>}
        <p style={{ margin: 0 }}>{item.label_details || "No extra label details."}</p>
        <small className="muted">Confirmations: {item.confirmation_count} · Disputes/Outdated: {item.dispute_count}</small>
        <div className="row" style={{ gap: "0.5rem", marginTop: "0.4rem" }}>
          <button type="button" className="btn btn-sm" onClick={() => react("confirm")}>Confirm I saw this too</button>
          <button type="button" className="btn btn-sm" onClick={() => react("dispute")}>Report inaccurate</button>
          <button type="button" className="btn btn-sm" onClick={() => react("outdated")}>Mark outdated</button>
        </div>
      </section>
      <Link to="/community" className="btn">Back to Community</Link>
    </div>
  );
}

export function CommunityMatches({
  ingredient = "",
  restaurantId,
  dishName = "",
}: {
  ingredient?: string;
  restaurantId?: number;
  dishName?: string;
}) {
  const [items, setItems] = useState<CommunityContributionItem[]>([]);

  useEffect(() => {
    const params = new URLSearchParams();
    if (ingredient) params.set("ingredient", ingredient);
    if (restaurantId) params.set("restaurant_id", String(restaurantId));
    if (dishName) params.set("dish_name", dishName);
    if (!params.toString()) return;
    api<{ items: CommunityContributionItem[] }>(`/api/community/contributions/match?${params.toString()}`)
      .then((d) => setItems(d.items))
      .catch(() => {});
  }, [ingredient, restaurantId, dishName]);

  if (items.length === 0) return null;

  return (
    <section className="card stack-sm">
      <h3>Community Reports and Confirmations ({items.length})</h3>
      <small className="muted">Shared by AllergyGuard users. Not official proof until Admin Approved.</small>
      <ul className="plain stack-sm">
        {items.map((c) => (
          <li key={c.id} className="card-subtle" style={{ padding: "0.65rem" }}>
            <div className="spread">
              <strong>{c.ingredient_name}{c.detected_allergen ? ` (${c.detected_allergen})` : ""}</strong>
              <span className="badge neutral">{c.status}</span>
            </div>
            <small className="muted">
              By {c.display_author} · Source: {c.evidence_source}
              {c.has_conflict ? " · Has conflicting reports" : ""}
            </small>
            <div style={{ marginTop: "0.25rem" }}>
              <Link to={`/community/share/${c.id}`}>View full finding</Link>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
