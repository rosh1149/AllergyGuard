import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../../api/client";
import type { IndianIngredientDetail, IndianIngredientSummary } from "../../api/types";
import { EmptyPlateIllustration, SpiceBowlIllustration } from "../../components/Illustrations";
import { Alert, EmptyState, PageHeader, Spinner } from "../../components/ui";
import { useI18n } from "../../i18n/I18nContext";

const CATEGORIES = [
  { id: "", label: "All categories" },
  { id: "flours_grains", label: "Flours & Grains" },
  { id: "spices_masalas", label: "Spices & Masalas" },
  { id: "dairy_fats", label: "Dairy & Fats" },
  { id: "seeds_nuts", label: "Seeds & Nuts" },
  { id: "legumes_proteins", label: "Legumes & Proteins" },
  { id: "condiments_chutneys", label: "Chutneys & Condiments" },
  { id: "sweeteners", label: "Sweeteners" },
];

export function ExploreIngredientsPage() {
  const { t, locale } = useI18n();
  const [items, setItems] = useState<IndianIngredientSummary[]>([]);
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("");
  const [allergen, setAllergen] = useState("");
  const [letter, setLetter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (category) params.set("category", category);
    if (allergen) params.set("allergen", allergen);
    if (letter) params.set("letter", letter);
    setLoading(true);
    api<IndianIngredientSummary[]>(`/indian/ingredients?${params}`)
      .then(setItems)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [q, category, allergen, letter]);

  return (
    <div className="page stack">
      <PageHeader
        title={t("exploreIngredientsTitle")}
        subtitle={t("exploreIngredientsSub")}
        action={<SpiceBowlIllustration size={68} />}
      />

      <div className="card">
        <div className="row" style={{ gap: "0.75rem", flexWrap: "wrap" }}>
          <div style={{ flex: "2 1 240px" }}>
            <label htmlFor="ing-search">Search (English / मराठी / हिन्दी / Alias)</label>
            <input
              id="ing-search"
              type="search"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="e.g. Besan, हिंग, काजू, casein..."
            />
          </div>
          <div style={{ flex: "1 1 180px" }}>
            <label htmlFor="ing-cat">Category</label>
            <select id="ing-cat" value={category} onChange={(e) => setCategory(e.target.value)}>
              {CATEGORIES.map((c) => (
                <option key={c.id} value={c.id}>{c.label}</option>
              ))}
            </select>
          </div>
          <div style={{ flex: "1 1 160px" }}>
            <label htmlFor="ing-alg">Allergen link</label>
            <select id="ing-alg" value={allergen} onChange={(e) => setAllergen(e.target.value)}>
              <option value="">Any allergen</option>
              <option value="milk">Milk</option>
              <option value="wheat">Wheat</option>
              <option value="gluten">Gluten</option>
              <option value="peanuts">Peanuts</option>
              <option value="tree_nuts">Tree nuts</option>
              <option value="sesame">Sesame</option>
              <option value="mustard">Mustard</option>
              <option value="soy">Soy</option>
            </select>
          </div>
        </div>
        <div className="row" style={{ gap: "0.25rem", flexWrap: "wrap", marginTop: "0.75rem" }}>
          <button type="button" className={`small ${letter === "" ? "primary" : "secondary"}`} onClick={() => setLetter("")}>All</button>
          {"ABCGHJKMPST".split("").map((ch) => (
            <button
              key={ch}
              type="button"
              className={`small ${letter === ch ? "primary" : "secondary"}`}
              onClick={() => setLetter(letter === ch ? "" : ch)}
            >
              {ch}
            </button>
          ))}
        </div>
      </div>

      {error && <Alert kind="error">{error}</Alert>}
      {loading ? (
        <Spinner />
      ) : items.length === 0 ? (
        <EmptyState
          icon={<EmptyPlateIllustration size={72} />}
          title="No matching ingredients"
          description="Try clearing a filter or searching in English, Marathi, or Hindi."
        />
      ) : (
        <div className="grid-auto">
          {items.map((ing) => (
            <Link key={ing.slug} to={`/explore/ingredients/${ing.slug}`} className="card card-link">
              <div className="row between" style={{ alignItems: "flex-start" }}>
                <h3>{locale === "mr" && ing.name_mr ? ing.name_mr : locale === "hi" && ing.name_hi ? ing.name_hi : ing.name_en}</h3>
                <span className={`pill ${ing.verification_status === "verified" ? "info" : "warn"}`}>
                  {ing.verification_status === "verified" ? "Verified" : "Needs review"}
                </span>
              </div>
              <p className="muted" style={{ fontSize: "0.9rem", margin: "0.25rem 0 0.5rem" }}>
                {ing.name_en} · {ing.name_mr} · {ing.name_hi}
              </p>
              <div className="row" style={{ gap: "0.35rem", flexWrap: "wrap" }}>
                {ing.allergen_links.length === 0 ? (
                  <span className="pill">No direct major allergen link</span>
                ) : (
                  ing.allergen_links.map((l, idx) => (
                    <span key={idx} className={`pill ${l.certainty === "confirmed" ? "danger" : "warn"}`}>
                      {l.allergen_code} ({l.certainty})
                    </span>
                  ))
                )}
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

export function IngredientDetailPage() {
  const { slug } = useParams();
  const { locale } = useI18n();
  const [ing, setIng] = useState<IndianIngredientDetail | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!slug) return;
    api<IndianIngredientDetail>(`/indian/ingredients/${slug}`)
      .then(setIng)
      .catch((e) => setError(e.message));
  }, [slug]);

  if (error) return <div className="page"><Alert kind="error">{error}</Alert></div>;
  if (!ing) return <div className="page"><Spinner /></div>;

  const desc = locale === "mr" && ing.description_mr ? ing.description_mr : locale === "hi" && ing.description_hi ? ing.description_hi : ing.description_en;

  return (
    <div className="page stack">
      <div className="row between" style={{ marginBottom: "0.75rem" }}>
        <Link to="/explore/ingredients">← Back to Ingredient Dictionary</Link>
        <Link to={`/corrections?target_type=ingredient&target_slug=${ing.slug}`} className="btn secondary small">
          Suggest correction
        </Link>
      </div>
      <PageHeader
        title={ing.name_en}
        subtitle={`${ing.name_mr} · ${ing.name_hi}${ing.scientific_name ? ` · ${ing.scientific_name}` : ""}`}
        action={
          <span className={`pill ${ing.verification_status === "verified" ? "info" : "warn"}`}>
            {ing.verification_status}
          </span>
        }
      />

      <div className="card">
        <h2>Overview</h2>
        <p>{desc}</p>
        {ing.alternate_names.length > 0 && (
          <p><strong>Alternate names:</strong> {ing.alternate_names.join(", ")}</p>
        )}
        {ing.hidden_label_names.length > 0 && (
          <p><strong>Hidden label names:</strong> {ing.hidden_label_names.join(", ")}</p>
        )}
        {ing.culinary_uses.length > 0 && (
          <p><strong>Common Indian uses:</strong> {ing.culinary_uses.join(", ")}</p>
        )}
        {ing.regional_usage.length > 0 && (
          <p><strong>Regions:</strong> {ing.regional_usage.join(", ")}</p>
        )}
      </div>

      <div className="card">
        <h2>Allergen Relationships</h2>
        {ing.allergen_links.length === 0 ? (
          <p>No direct major allergen link in our reference. Always check commercial packaging for added carriers or shared equipment.</p>
        ) : (
          <ul>
            {ing.allergen_links.map((l, i) => (
              <li key={i} style={{ marginBottom: "0.5rem" }}>
                <span className={`pill ${l.certainty === "confirmed" ? "danger" : "warn"}`}>
                  {l.allergen_code} — {l.certainty}
                </span>{" "}
                <span>{l.note}</span>
              </li>
            ))}
          </ul>
        )}
        {ing.cross_contact_notes && (
          <Alert kind="warn"><strong>Cross-contact note:</strong> {ing.cross_contact_notes}</Alert>
        )}
      </div>

      {ing.related_dishes.length > 0 && (
        <div className="card">
          <h2>Dishes Commonly Using This Ingredient</h2>
          <div className="row" style={{ gap: "0.5rem", flexWrap: "wrap" }}>
            {ing.related_dishes.map((d) => (
              <Link key={d.slug} to={`/explore/dishes/${d.slug}`} className="btn secondary small">
                {d.name_en} ({d.region})
              </Link>
            ))}
          </div>
        </div>
      )}

      <div className="card">
        <h3>Sources & Verification</h3>
        <ul>
          {ing.sources.map((s, i) => <li key={i}><small className="muted">{s}</small></li>)}
        </ul>
      </div>
    </div>
  );
}
