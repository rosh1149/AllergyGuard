import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import type { AssessmentSummary } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { FileTextIcon, PackageIcon, UtensilsIcon } from "../../components/Icons";
import { Alert, formatDate, OutcomeBadge } from "../../components/ui";

export function HomePage() {
  const { user } = useAuth();
  const profile = user?.allergy_profile;
  const names = [...(profile?.allergens.map((a) => a.name) ?? []), ...(profile?.custom_allergies ?? [])];
  const [recent, setRecent] = useState<AssessmentSummary[] | null>(null);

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
          <span className="hero-eyebrow">Hi {user?.full_name.split(" ")[0]} · Personal allergen awareness</span>
          <h1 id="home-hero-title">Know what&apos;s in your food. Make more informed choices.</h1>
          <p className="lead" style={{ marginBottom: "1.25rem" }}>
            What would you like to check? Scan a packaged food label, look up a restaurant dish, or paste an ingredient list against your saved allergy profile.
          </p>
          <div className="row">
            <Link to="/check/packaged" className="btn primary">
              <PackageIcon size={18} />
              <span>Check packaged food</span>
            </Link>
            <Link to="/check/restaurant" className="btn">
              <UtensilsIcon size={18} />
              <span>Check restaurant food</span>
            </Link>
          </div>
          <p style={{ marginTop: "0.9rem", marginBottom: 0, fontSize: "0.94rem" }}>
            Have the ingredient list as text?{" "}
            <Link to="/check/text">Type or paste it instead</Link>.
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
      <section className="card" aria-label="Your saved allergies">
        <div className="spread">
          <div>
            <strong style={{ display: "block", marginBottom: "0.4rem" }}>Checking every food against your allergies:</strong>
            {names.length > 0 ? (
              <div className="chips">
                {names.map((n) => (
                  <span key={n} className="chip primary">
                    {n}
                  </span>
                ))}
              </div>
            ) : (
              <span className="muted">No allergies configured yet.</span>
            )}
          </div>
          <Link to="/profile" className="btn small">
            Edit allergies
          </Link>
        </div>
      </section>

      {/* Primary Check Workflows */}
      <section aria-label="Choose how to check food">
        <div className="grid-3">
          <Link to="/check/packaged" className="choice">
            <div className="choice-icon" aria-hidden="true">
              <PackageIcon size={24} />
            </div>
            <h2>Packaged food</h2>
            <p>Photograph the product and its ingredient label, or enter the barcode.</p>
          </Link>
          <Link to="/check/restaurant" className="choice">
            <div className="choice-icon" aria-hidden="true">
              <UtensilsIcon size={24} />
            </div>
            <h2>Restaurant food</h2>
            <p>Choose a restaurant and branch, then select a dish or enter its name.</p>
          </Link>
          <Link to="/check/text" className="choice">
            <div className="choice-icon" aria-hidden="true">
              <FileTextIcon size={24} />
            </div>
            <h2>Ingredient list</h2>
            <p>Type or paste a printed ingredient list and any “may contain” advice.</p>
          </Link>
        </div>
      </section>

      {/* Recent Checks (real backend data only) */}
      {recent && recent.length > 0 && (
        <section className="card" aria-labelledby="recent-checks-heading">
          <div className="spread" style={{ marginBottom: "0.75rem" }}>
            <h2 id="recent-checks-heading" style={{ margin: 0 }}>Recent checks</h2>
            <Link to="/history" className="btn small">View all history</Link>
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

      {/* How It Works */}
      <section aria-labelledby="how-it-works-heading">
        <h2 id="how-it-works-heading" style={{ marginBottom: "0.85rem" }}>How AllergyGuard works</h2>
        <div className="steps-strip">
          <div className="step-tile">
            <div className="step-num">1</div>
            <h3>Set your allergies</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.92rem" }}>
              Choose common allergens or add specific ingredients you need to avoid.
            </p>
          </div>
          <div className="step-tile">
            <div className="step-num">2</div>
            <h3>Share what you&apos;re eating</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.92rem" }}>
              Upload label photos, enter a barcode, or select a restaurant menu item.
            </p>
          </div>
          <div className="step-tile">
            <div className="step-num">3</div>
            <h3>Review transparent evidence</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.92rem" }}>
              See every ingredient link, source freshness, and any conflicting records.
            </p>
          </div>
          <div className="step-tile">
            <div className="step-num">4</div>
            <h3>Verify before eating</h3>
            <p className="muted" style={{ margin: 0, fontSize: "0.92rem" }}>
              Unknown never means safe. Always confirm with the package or restaurant staff.
            </p>
          </div>
        </div>
      </section>

      <Alert kind="info" title="Safety note">
        AllergyGuard compares available labels, restaurant records, and ingredient databases against your profile. It is an awareness tool—never a substitute for reading the physical label or speaking with restaurant staff, especially for children or severe allergies.
      </Alert>
    </div>
  );
}
