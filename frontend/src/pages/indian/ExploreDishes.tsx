import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../../api/client";
import type { IndianDishDetail, IndianDishSummary } from "../../api/types";
import { ThaliIllustration } from "../../components/Illustrations";
import { Alert, EmptyState, PageHeader, Spinner } from "../../components/ui";
import { useI18n } from "../../i18n/I18nContext";

const BREAKDOWN_LABELS: Record<string, string> = {
  base: "Base ingredients",
  gravy: "Gravy or sauce",
  spices: "Spice mixture",
  garnish: "Garnishes",
  oils: "Cooking oils & fats",
  optional: "Optional additions",
};

export function ExploreDishesPage() {
  const { t, locale } = useI18n();
  const [dishes, setDishes] = useState<IndianDishSummary[]>([]);
  const [regions, setRegions] = useState<{ region: string; dish_count: number }[]>([]);
  const [q, setQ] = useState("");
  const [region, setRegion] = useState("");
  const [allergen, setAllergen] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api<{ region: string; dish_count: number }[]>("/indian/regions").then(setRegions).catch(() => {});
  }, []);

  useEffect(() => {
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (region) params.set("region", region);
    if (allergen) params.set("allergen", allergen);
    setLoading(true);
    api<IndianDishSummary[]>(`/indian/dishes?${params}`)
      .then(setDishes)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [q, region, allergen]);

  return (
    <div className="page stack">
      <PageHeader
        title={t("exploreDishesTitle")}
        subtitle={t("exploreDishesSub")}
        action={<ThaliIllustration size={68} />}
      />

      <Alert kind="warn">{t("disclaimerTypicalRecipe")}</Alert>

      <div className="row" style={{ gap: "0.4rem", flexWrap: "wrap", margin: "0.75rem 0" }}>
        <button type="button" className={`small ${region === "" ? "primary" : "secondary"}`} onClick={() => setRegion("")}>
          All Regions
        </button>
        {regions.map((r) => (
          <button
            key={r.region}
            type="button"
            className={`small ${region === r.region ? "primary" : "secondary"}`}
            onClick={() => setRegion(region === r.region ? "" : r.region)}
          >
            {r.region} ({r.dish_count})
          </button>
        ))}
      </div>

      <div className="card">
        <div className="row" style={{ gap: "0.75rem", flexWrap: "wrap" }}>
          <div style={{ flex: "2 1 240px" }}>
            <label htmlFor="dish-search">Search dishes (English / मराठी / हिन्दी)</label>
            <input
              id="dish-search"
              type="search"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="e.g. Misal Pav, डोसा, बिरयानी, Dhokla..."
            />
          </div>
          <div style={{ flex: "1 1 180px" }}>
            <label htmlFor="dish-alg">Potential allergen</label>
            <select id="dish-alg" value={allergen} onChange={(e) => setAllergen(e.target.value)}>
              <option value="">Any</option>
              <option value="milk">Milk</option>
              <option value="wheat">Wheat</option>
              <option value="peanuts">Peanuts</option>
              <option value="tree_nuts">Tree nuts</option>
              <option value="sesame">Sesame</option>
              <option value="mustard">Mustard</option>
              <option value="fish">Fish</option>
            </select>
          </div>
        </div>
      </div>

      {error && <Alert kind="error">{error}</Alert>}
      {loading ? (
        <Spinner />
      ) : dishes.length === 0 ? (
        <EmptyState title="No dishes found" description="Try selecting another region or clearing your search." />
      ) : (
        <div className="grid-auto">
          {dishes.map((d) => (
            <Link key={d.slug} to={`/explore/dishes/${d.slug}`} className="card card-link">
              <div className="row between" style={{ alignItems: "flex-start" }}>
                <h3>{locale === "mr" && d.name_mr ? d.name_mr : locale === "hi" && d.name_hi ? d.name_hi : d.name_en}</h3>
                <span className="pill">{d.region}</span>
              </div>
              <p className="muted" style={{ fontSize: "0.88rem", margin: "0.2rem 0 0.5rem" }}>
                {d.name_en} · {d.name_mr} · {d.name_hi}
              </p>
              <p style={{ fontSize: "0.93rem" }}>{d.description_en}</p>
              <div className="row" style={{ gap: "0.35rem", flexWrap: "wrap" }}>
                {d.potential_allergens.map((pa, idx) => (
                  <span key={idx} className={`pill ${pa.certainty === "confirmed" ? "danger" : "warn"}`}>
                    {pa.allergen_code} ({pa.certainty})
                  </span>
                ))}
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

export function DishDetailPage() {
  const { slug } = useParams();
  const { locale, t } = useI18n();
  const [dish, setDish] = useState<IndianDishDetail | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!slug) return;
    api<IndianDishDetail>(`/indian/dishes/${slug}`)
      .then(setDish)
      .catch((e) => setError(e.message));
  }, [slug]);

  if (error) return <div className="page"><Alert kind="error">{error}</Alert></div>;
  if (!dish) return <div className="page"><Spinner /></div>;

  const desc = locale === "mr" && dish.description_mr ? dish.description_mr : locale === "hi" && dish.description_hi ? dish.description_hi : dish.description_en;

  return (
    <div className="page stack">
      <div className="row between" style={{ marginBottom: "0.75rem" }}>
        <Link to="/explore/dishes">← Back to Dish Explorer</Link>
        <div className="row" style={{ gap: "0.5rem" }}>
          <Link to={`/tools/questions?dish=${dish.slug}`} className="btn primary small">
            Generate Restaurant Questions
          </Link>
          <Link to="/check/restaurant" className="btn secondary small">
            Check Restaurant Menu
          </Link>
        </div>
      </div>

      <PageHeader
        title={dish.name_en}
        subtitle={`${dish.name_mr} · ${dish.name_hi} · ${dish.region}`}
        action={<span className="pill warn">{dish.verification_status}</span>}
      />

      <Alert kind="warn">{t("disclaimerTypicalRecipe")}</Alert>

      <div className="card">
        <h2>About this dish</h2>
        <p>{desc}</p>
        {dish.variations.length > 0 && (
          <p><strong>Common variations:</strong> {dish.variations.join(", ")}</p>
        )}
      </div>

      <div className="card">
        <h2>Typical Ingredient Breakdown</h2>
        <div className="grid-auto">
          {Object.entries(dish.ingredients_breakdown).map(([part, list]) =>
            list && list.length > 0 ? (
              <div key={part} style={{ padding: "0.75rem", background: "var(--ag-surface-subtle)", borderRadius: "var(--ag-radius-sm)" }}>
                <h3>{BREAKDOWN_LABELS[part] ?? part}</h3>
                <ul>
                  {list.map((item, i) => <li key={i}>{item}</li>)}
                </ul>
              </div>
            ) : null,
          )}
        </div>
      </div>

      <div className="card">
        <h2>Potential & Hidden Allergen Sources</h2>
        {dish.potential_allergens.length === 0 ? (
          <p>No typical major allergen noted, but cross-contact or regional recipe variations may still introduce allergens.</p>
        ) : (
          <ul>
            {dish.potential_allergens.map((pa, i) => (
              <li key={i} style={{ marginBottom: "0.45rem" }}>
                <span className={`pill ${pa.certainty === "confirmed" ? "danger" : "warn"}`}>
                  {pa.allergen_code} ({pa.certainty})
                </span>{" "}
                {pa.source_part && <small className="muted">[{pa.source_part}] </small>}
                <span>{pa.note}</span>
              </li>
            ))}
          </ul>
        )}
        {dish.hidden_allergen_notes.length > 0 && (
          <div style={{ marginTop: "0.75rem" }}>
            {dish.hidden_allergen_notes.map((n, i) => <Alert key={i} kind="info">{n}</Alert>)}
          </div>
        )}
      </div>

      {dish.preparation_questions.length > 0 && (
        <div className="card">
          <h2>Questions to Ask the Kitchen</h2>
          <ul>
            {dish.preparation_questions.map((q, i) => <li key={i}>{q}</li>)}
          </ul>
        </div>
      )}
    </div>
  );
}
