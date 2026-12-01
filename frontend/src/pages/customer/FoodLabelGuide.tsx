import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import type { Outcome } from "../../api/types";
import { ArrowLeftIcon } from "../../components/Icons";
import { ErrorAlert, OutcomeBadge, Spinner } from "../../components/ui";
import { useI18n } from "../../i18n/I18nContext";

interface DecisionMatrix {
  outcome_rules: Record<string, string>;
  absence_conditions: string[];
  thresholds: Record<string, number>;
  never: string;
}

const OUTCOMES: Outcome[] = [
  "PRESENT",
  "POSSIBLE_CROSS_CONTACT",
  "UNKNOWN",
  "NOT_LISTED_IN_VERIFIED_RECORDS",
];

export function FoodLabelGuidePage() {
  const { t } = useI18n();
  const [matrix, setMatrix] = useState<DecisionMatrix | null>(null);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    api<DecisionMatrix>("/knowledge/decision-matrix").then(setMatrix).catch(setError);
  }, []);

  return (
    <div className="page narrow stack">
      <div>
        <Link to="/" className="back-link">
          <ArrowLeftIcon size={16} /> {t("backToHome")}
        </Link>
        <h1>{t("guideTitle")}</h1>
        <p className="muted" style={{ margin: 0 }}>{t("guideSubtitle")}</p>
      </div>

      <section className="card stack-sm">
        <h2>{t("guideOutcomesTitle")}</h2>
        <div className="stack-sm">
          {OUTCOMES.map((o) => (
            <div key={o} className={`allergen-card o-${o}`}>
              <div className="spread" style={{ marginBottom: "0.35rem" }}>
                <strong>{t(`verdictHeadline_${o}`)}</strong>
                <OutcomeBadge outcome={o} />
              </div>
              <p className="muted" style={{ margin: 0, fontSize: "0.94rem" }}>
                {t(`verdictSubline_${o}`)}
              </p>
            </div>
          ))}
        </div>
      </section>

      <div className="grid-2">
        <section className="card">
          <h3>{t("guideMayContainTitle")}</h3>
          <p className="muted" style={{ margin: 0 }}>{t("guideMayContainBody")}</p>
        </section>
        <section className="card">
          <h3>{t("guideUnknownTitle")}</h3>
          <p className="muted" style={{ margin: 0 }}>{t("guideUnknownBody")}</p>
        </section>
      </div>

      <section className="card stack-sm">
        <h2>{t("guideRulesTitle")}</h2>
        <ErrorAlert error={error} />
        {!matrix && !error && <Spinner />}
        {matrix && (
          <>
            <p className="muted" style={{ margin: 0 }}>{matrix.never}</p>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Rule</th>
                    <th>Policy</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(matrix.outcome_rules).map(([code, desc]) => (
                    <tr key={code}>
                      <td><code>{code}</code></td>
                      <td>{desc}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </section>
    </div>
  );
}
