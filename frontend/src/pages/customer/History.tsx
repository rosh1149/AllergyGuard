import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../../api/client";
import type { AssessmentDetail, AssessmentSummary } from "../../api/types";
import { ArrowLeftIcon, ClockIcon, SearchIcon } from "../../components/Icons";
import { ResultView } from "../../components/ResultView";
import { Alert, ConfirmDialog, EmptyState, ErrorAlert, formatDate, OutcomeBadge, Spinner } from "../../components/ui";

const KIND: Record<string, string> = {
  packaged: "Packaged food",
  restaurant: "Restaurant dish",
  text: "Typed ingredient list",
};

const RECHECK: Record<string, string> = {
  packaged: "/check/packaged",
  restaurant: "/check/restaurant",
  text: "/check/text",
};

function Outdated({ reasons }: { reasons: string[] }) {
  return (
    <Alert kind="warn" title="This result may be out of date.">
      <ul style={{ margin: "0.25rem 0 0", paddingLeft: "1.1rem" }}>
        {reasons.map((r) => (
          <li key={r}>{r}</li>
        ))}
      </ul>
    </Alert>
  );
}

export function HistoryPage() {
  const [items, setItems] = useState<AssessmentSummary[] | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [query, setQuery] = useState("");
  const [kindFilter, setKindFilter] = useState<string>("all");

  useEffect(() => {
    api<AssessmentSummary[]>("/me/assessments?limit=100").then(setItems).catch(setError);
  }, []);

  const filtered = useMemo(() => {
    if (!items) return [];
    const q = query.trim().toLowerCase();
    return items.filter((a) => {
      if (kindFilter !== "all" && a.kind !== kindFilter) return false;
      if (q && !(a.label || KIND[a.kind]).toLowerCase().includes(q)) return false;
      return true;
    });
  }, [items, query, kindFilter]);

  return (
    <div className="page narrow stack">
      <div>
        <h1>Your past checks</h1>
        <p className="muted" style={{ margin: 0 }}>
          Each check is saved with the evidence it used (never your photos). We flag a check when the recipe, product record, or allergen knowledge has changed since.
        </p>
      </div>

      <ErrorAlert error={error} />
      {!items && !error && <Spinner />}

      {items && items.length === 0 && (
        <EmptyState
          icon={<ClockIcon size={26} />}
          title="No past checks yet"
          description="When you check a packaged food, restaurant dish, or ingredient list, it will appear here so you can review the evidence anytime."
          action={
            <Link to="/check/packaged" className="btn primary">
              Check packaged food
            </Link>
          }
        />
      )}

      {items && items.length > 0 && (
        <>
          <div className="row">
            <div style={{ position: "relative", flex: 1, minWidth: 200 }}>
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
                placeholder="Search past checks…"
                aria-label="Search past checks"
                style={{ paddingLeft: "2.25rem" }}
              />
            </div>
            <select
              aria-label="Filter by check type"
              value={kindFilter}
              onChange={(e) => setKindFilter(e.target.value)}
              style={{ width: "auto", minWidth: 170 }}
            >
              <option value="all">All check types</option>
              <option value="packaged">Packaged food</option>
              <option value="restaurant">Restaurant dish</option>
              <option value="text">Typed ingredient list</option>
            </select>
          </div>

          {filtered.length === 0 ? (
            <EmptyState
              icon={<SearchIcon size={24} />}
              title="No matching checks"
              description="Try clearing your search or choosing a different check type."
              action={
                <button
                  type="button"
                  onClick={() => {
                    setQuery("");
                    setKindFilter("all");
                  }}
                >
                  Clear filters
                </button>
              }
            />
          ) : (
            <ul className="plain card">
              {filtered.map((a) => (
                <li key={a.id}>
                  <div className="spread">
                    <div>
                      <Link to={`/history/${a.id}`}>
                        <strong>{a.label || KIND[a.kind]}</strong>
                      </Link>
                      <div>
                        <small className="muted">
                          {KIND[a.kind]} · {formatDate(a.created_at)}
                        </small>
                      </div>
                    </div>
                    <span className="row" style={{ gap: "0.4rem" }}>
                      {a.outdated && (
                        <span className="badge o-POSSIBLE_CROSS_CONTACT" title={a.outdated_reasons.join(" ")}>
                          May be outdated
                        </span>
                      )}
                      <OutcomeBadge outcome={a.overall_outcome} />
                    </span>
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
  const [a, setA] = useState<AssessmentDetail | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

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
            <ArrowLeftIcon size={16} /> Past checks
          </Link>
          <h1>{a.label || KIND[a.kind]}</h1>
          <p className="muted" style={{ margin: 0 }}>
            {KIND[a.kind]} · checked {formatDate(a.created_at)} · knowledge base v{a.knowledge_version}
          </p>
        </div>
        <div className="row">
          <Link to={RECHECK[a.kind]} className="btn small primary">
            Check again
          </Link>
          <button type="button" className="small danger" onClick={() => setConfirmDelete(true)}>
            Delete
          </button>
        </div>
      </div>

      {a.outdated && <Outdated reasons={a.outdated_reasons} />}
      <ResultView result={a.result} saved={false} />

      <ConfirmDialog
        open={confirmDelete}
        title="Delete this saved check?"
        message="This removes the check from your history. It cannot be undone."
        confirmLabel="Delete check"
        danger
        onConfirm={remove}
        onCancel={() => setConfirmDelete(false)}
      />
    </div>
  );
}
