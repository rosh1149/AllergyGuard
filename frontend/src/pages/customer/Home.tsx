import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import type { AssessmentSummary } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { BotanicalSprigIcon, FileTextIcon, PackageIcon, UtensilsIcon } from "../../components/Icons";
import { Alert, OutcomeBadge } from "../../components/ui";
import { useI18n } from "../../i18n/I18nContext";

export function HomePage() {
  const { user } = useAuth();
  const { t, formatDate } = useI18n();
  const profile = user?.allergy_profile;
  const names = [...(profile?.allergens.map((a) => a.name) ?? []), ...(profile?.custom_allergies ?? [])];
  const [recent, setRecent] = useState<AssessmentSummary[] | null>(null);
  const [searchQ, setSearchQ] = useState("");
  const [searchRes, setSearchRes] = useState<{
    ingredients: { slug: string; name_en: string; category: string }[];
    dishes: { slug: string; name_en: string; region: string }[];
    awareness: { allergen_code: string; name_en: string }[];
    learning: { slug: string; title_en: string }[];
  } | null>(null);

  useEffect(() => {
    const q = searchQ.trim();
    if (!q) {
      setSearchRes(null);
      return;
    }
    const id = setTimeout(() => {
      api<NonNullable<typeof searchRes>>(`/indian/search?q=${encodeURIComponent(q)}`).then(setSearchRes).catch(() => {});
    }, 220);
    return () => clearTimeout(id);
  }, [searchQ]);

  useEffect(() => {
    api<AssessmentSummary[]>("/me/assessments?limit=4")
      .then(setRecent)
      .catch(() => setRecent([]));
  }, []);

  return (
    <div className="page stack">
      {/* Editorial Hero */}
      <section className="hero-banner" aria-labelledby="home-hero-title">
        <div className="hero-copy">
          <span className="hero-eyebrow">
            {t("homeEyebrow", { name: user?.full_name.split(" ")[0] ?? "" })}
          </span>
          <h1 id="home-hero-title">{t("homeHeroTitle")}</h1>
          <p className="lead" style={{ marginBottom: "1.25rem" }}>
            {t("homeHeroDesc")}
          </p>
          <div className="row">
            <Link to="/check/packaged" className="btn primary">
              <PackageIcon size={18} />
              <span>{t("checkPackagedBtn")}</span>
            </Link>
            <Link to="/check/restaurant" className="btn">
              <UtensilsIcon size={18} />
              <span>{t("checkRestaurantBtn")}</span>
            </Link>
          </div>
          <div className="chips" style={{ marginTop: "0.9rem" }}>
            <Link to="/explore/ingredients" className="chip">{t("exploreIngredientsTitle")}</Link>
            <Link to="/tools/hidden-detector" className="chip">{t("hiddenDetectorTitle")}</Link>
            <Link to="/passport" className="chip">{t("navPassport")}</Link>
          </div>
          <p style={{ marginTop: "0.75rem", marginBottom: 0, fontSize: "0.94rem" }}>
            {t("haveTextPrompt")}{" "}
            <Link to="/check/text">{t("typeOrPasteLink")}</Link>.
          </p>
        </div>
        <div className="hero-media">
          <img
            src="/images/hero-ingredients.jpg"
            alt="Fresh whole ingredients including oats, almonds, herbs, tomatoes, and lemon arranged on a light wooden table"
          />
        </div>
      </section>

      {/* Active Allergy Profile */}
      <section className="card" aria-label={t("yourAllergiesHeading")}>
        <div className="spread">
          <div>
            <strong style={{ display: "block", marginBottom: "0.4rem" }}>{t("checkingForTitle")}</strong>
            {names.length > 0 ? (
              <div className="chips">
                {names.map((n) => (
                  <span key={n} className="chip primary">
                    {n}
                  </span>
                ))}
              </div>
            ) : (
              <span className="muted">{t("noAllergiesSet")}</span>
            )}
          </div>
          <Link to="/profile" className="btn small">
            {t("editAllergiesBtn")}
          </Link>
        </div>
      </section>

      {/* Primary Check Workflows */}
      <section aria-label={t("howItWorksTitle")}>
        <div className="grid-3">
          <Link to="/check/packaged" className="choice">
            <div className="choice-icon" aria-hidden="true">
              <PackageIcon size={24} />
            </div>
            <h2>{t("cardPackagedTitle")}</h2>
            <p>{t("cardPackagedDesc")}</p>
          </Link>
          <Link to="/check/restaurant" className="choice">
            <div className="choice-icon motif-saffron" aria-hidden="true">
              <UtensilsIcon size={24} />
            </div>
            <h2>{t("cardRestaurantTitle")}</h2>
            <p>{t("cardRestaurantDesc")}</p>
          </Link>
          <Link to="/check/text" className="choice">
            <div className="choice-icon motif-olive" aria-hidden="true">
              <FileTextIcon size={24} />
            </div>
            <h2>{t("cardTextTitle")}</h2>
            <p>{t("cardTextDesc")}</p>
          </Link>
        </div>
      </section>

      {/* Recent Checks (real backend data only) */}
      {recent && recent.length > 0 && (
        <section className="card" aria-labelledby="recent-checks-heading">
          <div className="spread" style={{ marginBottom: "0.75rem" }}>
            <h2 id="recent-checks-heading" style={{ margin: 0 }}>{t("recentChecksTitle")}</h2>
            <Link to="/history" className="btn small">{t("viewAllHistory")}</Link>
          </div>
          <ul className="plain">
            {recent.map((a) => (
              <li key={a.id} className="spread">
                <div>
                  <Link to={`/history/${a.id}`}>
                    <strong>{a.label || a.kind}</strong>
                  </Link>
                  <div>
                    <small className="muted">{formatDate(a.created_at)}</small>
                  </div>
                </div>
                <OutcomeBadge outcome={a.overall_outcome} />
              </li>
            ))}
          </ul>
        </section>
      )}

      <div className="botanical-divider" aria-hidden="true">
        <BotanicalSprigIcon size={18} />
      </div>

      {/* How It Works */}
      <section aria-labelledby="how-it-works-heading">
        <div className="spread" style={{ marginBottom: "0.85rem" }}>
          <h2 id="how-it-works-heading" style={{ margin: 0 }}>{t("howItWorksTitle")}</h2>
          <Link to="/guide" className="btn small">{t("learnLabelGuideLink")}</Link>
        </div>
        <div className="steps-strip">
          <div className="step-tile">
            <div className="step-num">1</div>
            <h3>{t("step1Title")}</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.92rem" }}>{t("step1Desc")}</p>
          </div>
          <div className="step-tile">
            <div className="step-num">2</div>
            <h3>{t("step2Title")}</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.92rem" }}>{t("step2Desc")}</p>
          </div>
          <div className="step-tile">
            <div className="step-num">3</div>
            <h3>{t("step3Title")}</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.92rem" }}>{t("step3Desc")}</p>
          </div>
          <div className="step-tile">
            <div className="step-num">4</div>
            <h3>{t("step4Title")}</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.92rem" }}>{t("step4Desc")}</p>
          </div>
        </div>
      </section>

      <Alert kind="info" title={t("safetyNoteTitle")}>
        {t("safetyNoteBody")}
      </Alert>

      {/* Unified Discovery & Indian Food Intelligence */}
      <section className="card" aria-labelledby="indian-tools-heading">
        <h2 id="indian-tools-heading">{t("navExplore")} &amp; {t("navTools")}</h2>
        <label htmlFor="unified-search" className="sr-only">{t("unifiedSearchPlaceholder")}</label>
        <input
          id="unified-search"
          type="search"
          value={searchQ}
          onChange={(e) => setSearchQ(e.target.value)}
          placeholder={t("unifiedSearchPlaceholder")}
          style={{ marginBottom: "0.75rem" }}
        />
        {searchRes && (
          <div style={{ padding: "0.75rem", background: "var(--ag-surface-subtle)", borderRadius: "var(--ag-radius-sm)", marginBottom: "0.9rem" }}>
            <div className="row" style={{ gap: "0.5rem", flexWrap: "wrap" }}>
              {searchRes.ingredients.map((i) => (
                <Link key={i.slug} to={`/explore/ingredients/${i.slug}`} className="btn small">Ingredient: {i.name_en}</Link>
              ))}
              {searchRes.dishes.map((d) => (
                <Link key={d.slug} to={`/explore/dishes/${d.slug}`} className="btn small">Dish: {d.name_en} ({d.region})</Link>
              ))}
              {searchRes.awareness.map((a) => (
                <Link key={a.allergen_code} to="/awareness" className="btn small">Allergen: {a.name_en}</Link>
              ))}
              {searchRes.learning.map((l) => (
                <Link key={l.slug} to="/learn" className="btn small">Lesson: {l.title_en}</Link>
              ))}
            </div>
          </div>
        )}
        <div className="grid-3">
          <Link to="/explore/ingredients" className="choice"><h3>{t("exploreIngredientsTitle")}</h3><p>{t("exploreIngredientsSub")}</p></Link>
          <Link to="/explore/dishes" className="choice"><h3>{t("exploreDishesTitle")}</h3><p>{t("exploreDishesSub")}</p></Link>
          <Link to="/tools/hidden-detector" className="choice"><h3>{t("navHiddenDetector")}</h3><p>{t("hiddenDetectorSub")}</p></Link>
          <Link to="/tools/questions" className="choice"><h3>{t("navQuestions")}</h3><p>{t("questionAssistantSub")}</p></Link>
          <Link to="/tools/compare" className="choice"><h3>{t("navCompare")}</h3><p>{t("compareSub")}</p></Link>
          <Link to="/passport" className="choice"><h3>{t("navPassport")}</h3><p>{t("passportSub")}</p></Link>
          <Link to="/learn" className="choice"><h3>{t("navLearn")}</h3><p>{t("learnSub")}</p></Link>
          <Link to="/awareness" className="choice"><h3>{t("navAwareness")}</h3><p>{t("awarenessSub")}</p></Link>
          <Link to="/corrections" className="choice"><h3>{t("navCorrections")}</h3><p>{t("correctionsSub")}</p></Link>
        </div>
      </section>
    </div>
  );
}
