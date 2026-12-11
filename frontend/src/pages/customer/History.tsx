import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../../api/client";
import type { AssessmentDetail, AssessmentSummary } from "../../api/types";
import { ArrowLeftIcon, ClockIcon, SearchIcon } from "../../components/Icons";
import { ResultView } from "../../components/ResultView";
import { Alert, ConfirmDialog, EmptyState, ErrorAlert, OutcomeBadge, Spinner } from "../../components/ui";
import { formatAllergenName, useAllergens } from "../../components/useAllergens";
import { useI18n } from "../../i18n/I18nContext";

const RECHECK: Record<string, string> = {
  packaged: "/check/packaged",
  restaurant: "/check/restaurant",
  text: "/check/text",
};

function recheckUrl(a: { kind: string; barcode?: string | null; label?: string | null }): string {
  const base = RECHECK[a.kind] ?? "/check/packaged";
  const params = new URLSearchParams();
  if (a.kind === "packaged") {
    if (a.barcode) params.set("barcode", a.barcode);
    if (a.label) params.set("product", a.label);
  } else if (a.kind === "restaurant" && a.label) {
    params.set("dish", a.label.split(" at ")[0].trim());
  } else if (a.kind === "text" && a.label) {
    params.set("product", a.label);
  }
  const q = params.toString();
  return q ? `${base}?${q}` : base;
}

function Outdated({ reasons }: { reasons: string[] }) {
  const { t } = useI18n();
  return (
    <Alert kind="warn" title={t("outdatedTitle")}>
      <ul style={{ margin: "0.25rem 0 0", paddingLeft: "1.1rem" }}>
        {reasons.map((r) => (
          <li key={r}>{r}</li>
        ))}
      </ul>
    </Alert>
  );
}

export function HistoryPage() {
  const { t, formatDate } = useI18n();
  const { byCode } = useAllergens();
  const [items, setItems] = useState<AssessmentSummary[] | null>(null);
  const [insights, setInsights] = useState<{
    total_checks: number;
    unknown_checks: number;
    by_outcome?: Record<string, number>;
    by_kind?: Record<string, number>;
    frequent_allergens: { code: string; count: number }[];
    repeated_products: { label: string; scans: number }[];
  } | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [query, setQuery] = useState("");
  const [kindFilter, setKindFilter] = useState<string>("all");

  const kindLabel = (k: string) =>
    k === "packaged" ? t("cardPackagedTitle") : k === "restaurant" ? t("cardRestaurantTitle") : t("cardTextTitle");

  useEffect(() => {
    api<AssessmentSummary[]>("/me/assessments?limit=100").then(setItems).catch(setError);
    api<NonNullable<typeof insights>>("/indian/history-insights").then(setInsights).catch(() => {});
  }, []);

  const filtered = useMemo(() => {
    if (!items) return [];
    const q = query.trim().toLowerCase();
    return items.filter((a) => {
      if (kindFilter !== "all" && a.kind !== kindFilter) return false;
      if (q && !(a.label || kindLabel(a.kind)).toLowerCase().includes(q)) return false;
      return true;
    });
  }, [items, query, kindFilter]);

  return (
    <div className="page narrow stack">
      <div>
        <h1>{t("historyTitle")}</h1>
        <p className="muted" style={{ margin: 0 }}>{t("historySubtitle")}</p>
      </div>

      <ErrorAlert error={error} />
      {insights && insights.total_checks > 0 && (
        <section className="insights-strip" aria-label="Scan history insights">
          <div className="insight-cell">
            <span className="insight-val">{insights.total_checks}</span>
            <span className="insight-lbl">Total checks</span>
          </div>
          <div className="insight-cell">
            <span className="insight-val">{insights.unknown_checks}</span>
            <span className="insight-lbl">Unknown / incomplete</span>
          </div>
          {insights.frequent_allergens.length > 0 && (
            <div className="insight-cell">
              <span className="insight-val" style={{ fontSize: "1rem" }}>
                {insights.frequent_allergens.slice(0, 3).map((f) => `${formatAllergenName(f.code, byCode)} (${f.count})`).join(", ")}
              </span>
              <span className="insight-lbl">Frequent detections</span>
            </div>
          )}
          {insights.repeated_products.length > 0 && (
            <div className="insight-cell">
              <span className="insight-val" style={{ fontSize: "1rem" }}>
                {insights.repeated_products.slice(0, 2).map((r) => `${r.label} (${r.scans}×)`).join(", ")}
              </span>
              <span className="insight-lbl">Repeated scans</span>
            </div>
          )}
        </section>
      )}

      {insights && insights.total_checks > 0 && (insights.by_outcome || insights.frequent_allergens.length > 0) && (
        <section className="card stack-sm" aria-label={t("insightsTitle")}>
          <div className="grid-2">
            {insights.by_outcome && Object.keys(insights.by_outcome).length > 0 && (
              <div className="stack-sm">
                <strong style={{ fontSize: "0.95rem" }}>{t("guideOutcomesTitle")}</strong>
                <div className="viz-list">
                  {(["PRESENT", "POSSIBLE_CROSS_CONTACT", "UNKNOWN", "NOT_LISTED_IN_VERIFIED_RECORDS"] as const).map((o) => {
                    const count = insights.by_outcome?.[o] ?? 0;
                    if (count === 0) return null;
                    const pct = Math.round((count / insights.total_checks) * 100);
                    return (
                      <div key={o} className="viz-row">
                        <span style={{ fontWeight: 600 }}>{t(`outcome_${o}`)}</span>
                        <div className="viz-track" role="img" aria-label={`${t(`outcome_${o}`)}: ${count} (${pct}%)`}>
                          <div className={`viz-fill o-${o}`} style={{ width: `${pct}%` }} />
                        </div>
                        <small className="muted">{count} ({pct}%)</small>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
            {insights.frequent_allergens.length > 0 && (
              <div className="stack-sm">
                <strong style={{ fontSize: "0.95rem" }}>Frequent detections</strong>
                <div className="viz-list">
                  {(() => {
                    const max = Math.max(...insights.frequent_allergens.map((x) => x.count), 1);
                    return insights.frequent_allergens.slice(0, 5).map((f) => {
                      const label = formatAllergenName(f.code, byCode);
                      return (
                        <div key={f.code} className="viz-row">
                          <span style={{ fontWeight: 600 }}>{label}</span>
                          <div className="viz-track" role="img" aria-label={`${label}: ${f.count}`}>
                            <div className="viz-fill o-PRESENT" style={{ width: `${Math.round((f.count / max) * 100)}%` }} />
                          </div>
                          <small className="muted">{f.count}×</small>
                        </div>
                      );
                    });
                  })()}
                </div>
              </div>
            )}
          </div>
        </section>
      )}
      {!items && !error && <Spinner />}

      {items && items.length === 0 && (
        <EmptyState
          icon={<ClockIcon size={26} />}
          title={t("historyEmptyTitle")}
          description={t("historyEmptyDesc")}
          action={
            <Link to="/check/packaged" className="btn primary">
              {t("checkPackagedBtn")}
            </Link>
          }
        />
      )}

      {items && items.length > 0 && (
        <>
          <div className="history-toolbar">
            <div className="history-search-wrap">
              <span
                aria-hidden="true"
                style={{
                  position: "absolute",
                  left: 12,
                  top: "50%",
                  transform: "translateY(-50%)",
                  color: "var(--ag-text-muted)",
                  pointerEvents: "none",
                  display: "inline-flex",
                }}
              >
                <SearchIcon size={16} />
              </span>
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={t("searchHistoryPlaceholder")}
                aria-label={t("searchHistoryPlaceholder")}
              />
            </div>
            <select
              className="history-filter-select"
              aria-label={t("allCheckTypes")}
              value={kindFilter}
              onChange={(e) => setKindFilter(e.target.value)}
            >
              <option value="all">{t("allCheckTypes")}</option>
              <option value="packaged">{t("cardPackagedTitle")}</option>
              <option value="restaurant">{t("cardRestaurantTitle")}</option>
              <option value="text">{t("cardTextTitle")}</option>
            </select>
          </div>

          {filtered.length === 0 ? (
            <EmptyState
              icon={<SearchIcon size={24} />}
              title={t("noMatchingChecksTitle")}
              description={t("noMatchingChecksDesc")}
              action={
                <button
                  type="button"
                  onClick={() => {
                    setQuery("");
                    setKindFilter("all");
                  }}
                >
                  {t("clearFilters")}
                </button>
              }
            />
          ) : (
            <ul className="history-list">
              {filtered.map((a) => (
                <li key={a.id} className="history-card">
                  <div className="history-card-main">
                    <Link to={`/history/${a.id}`} className="history-card-title">
                      {a.label || kindLabel(a.kind)}
                    </Link>
                    <div className="history-card-meta">
                      <span className="history-kind-tag">{kindLabel(a.kind)}</span>
                      <span>{formatDate(a.created_at)}</span>
                    </div>
                  </div>
                  <div className="history-card-badges">
                    {a.outdated && (
                      <span className="badge o-POSSIBLE_CROSS_CONTACT" title={a.outdated_reasons.join(" ")}>
                        {t("mayBeOutdated")}
                      </span>
                    )}
                    <OutcomeBadge outcome={a.overall_outcome} />
                  </div>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </div>
  );
}

export function HistoryDetailPage() {
  const { id } = useParams();
  const nav = useNavigate();
  const { t, formatDate } = useI18n();
  const [a, setA] = useState<AssessmentDetail | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const kindLabel = (k: string) =>
    k === "packaged" ? t("cardPackagedTitle") : k === "restaurant" ? t("cardRestaurantTitle") : t("cardTextTitle");

  useEffect(() => {
    api<AssessmentDetail>(`/me/assessments/${id}`).then(setA).catch(setError);
  }, [id]);

  const remove = async () => {
    setConfirmDelete(false);
    try {
      await api(`/me/assessments/${id}`, { method: "DELETE" });
      nav("/history");
    } catch (err) {
      setError(err);
    }
  };

  if (error) {
    return (
      <div className="page narrow">
        <ErrorAlert error={error} />
      </div>
    );
  }
  if (!a) {
    return (
      <div className="page narrow">
        <Spinner />
      </div>
    );
  }

  return (
    <div className="page narrow stack">
      <div className="spread">
        <div>
          <Link to="/history" className="back-link">
            <ArrowLeftIcon size={16} /> {t("navHistory")}
          </Link>
          <h1>{a.label || kindLabel(a.kind)}</h1>
          <p className="muted" style={{ margin: 0 }}>
            {kindLabel(a.kind)} · {formatDate(a.created_at)} · v{a.knowledge_version}
          </p>
        </div>
        <div className="row">
          <Link to={recheckUrl(a)} className="btn small primary">
            {t("checkAgainBtn")}
          </Link>
          <button type="button" className="small danger" onClick={() => setConfirmDelete(true)}>
            {t("delete")}
          </button>
        </div>
      </div>

      {a.outdated && <Outdated reasons={a.outdated_reasons} />}
      <ResultView result={a.result} saved={false} />

      <ConfirmDialog
        open={confirmDelete}
        title={t("deleteCheckDialogTitle")}
        message={t("deleteCheckDialogMsg")}
        confirmLabel={t("deleteCheckConfirmBtn")}
        danger
        onConfirm={remove}
        onCancel={() => setConfirmDelete(false)}
      />
    </div>
  );
}
