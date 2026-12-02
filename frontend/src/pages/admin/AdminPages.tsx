import { Fragment, useEffect, useState } from "react";
import { Link, NavLink, Outlet } from "react-router-dom";
import { api } from "../../api/client";
import type { AuditEntry, ManufacturerSite, Metrics, SourceAdapterInfo, TraceDetail, TraceSummary, UnresolvedIngredient } from "../../api/types";
import { RULE_LABELS, TraceView } from "../../components/ResultView";
import { ReviewQueue } from "../../components/ReviewQueue";
import { ErrorAlert, formatDate, OUTCOME_LABELS, Spinner } from "../../components/ui";
import { useI18n } from "../../i18n/I18nContext";
import type { Outcome } from "../../api/types";

export function AdminLayout() {
  const { t } = useI18n();
  return (
    <div className="dash">
      <nav className="sidebar" aria-label={t("navAdmin")}>
        <div className="rname">{t("navAdmin")}</div>
        <NavLink to="/admin" end>{t("adminMonitoring")}</NavLink>
        <NavLink to="/admin/review">{t("adminReview")}</NavLink>
        <NavLink to="/admin/knowledge">{t("adminKnowledge")}</NavLink>
        <NavLink to="/admin/indian">{t("adminIndian")}</NavLink>
        <NavLink to="/admin/unresolved">{t("adminUnresolved")}</NavLink>
        <NavLink to="/admin/sources">{t("adminSources")}</NavLink>
        <NavLink to="/admin/manufacturers">{t("adminManufacturers")}</NavLink>
        <NavLink to="/admin/traces">{t("adminTraces")}</NavLink>
        <NavLink to="/admin/audit">{t("adminAudit")}</NavLink>
      </nav>
      <div className="dash-content"><Outlet /></div>
    </div>
  );
}

const pct = (v: number | null | undefined) => (v == null ? "–" : `${Math.round(v * 1000) / 10}%`);
const KIND: Record<string, string> = { packaged: "Packaged food", restaurant: "Restaurant", text: "Typed list" };

export function MonitoringPage() {
  const [hours, setHours] = useState(24);
  const [m, setM] = useState<Metrics | null>(null);
  const [error, setError] = useState<unknown>(null);
  useEffect(() => {
    setM(null);
    api<Metrics>(`/admin/metrics?hours=${hours}`).then(setM).catch(setError);
  }, [hours]);
  if (error) return <ErrorAlert error={error} />;
  const a = m?.assessments;
  return (
    <div className="stack">
      <div className="page-header" style={{ marginBottom: 0 }}>
        <div>
          <h1>Monitoring</h1>
          <p className="muted" style={{ margin: 0 }}>Aggregated from stored checks. No customer identities or allergy profiles are shown here.</p>
        </div>
        <select aria-label="Time window" value={hours} onChange={(e) => setHours(Number(e.target.value))} style={{ width: "auto" }}>
          <option value={24}>Last 24 hours</option>
          <option value={168}>Last 7 days</option>
          <option value={720}>Last 30 days</option>
        </select>
      </div>
      {!m || !a ? <Spinner /> : (
        <>
          <div className="grid-4">
            <div className="stat"><div className="n">{a.total}</div><div className="muted">Checks</div></div>
            <div className={`stat ${a.with_failed_stage ? "attention" : ""}`}><div className="n">{pct(a.failure_rate)}</div><div className="muted">With a failed stage</div></div>
            <div className="stat"><div className="n">{pct(a.with_conflicts_share)}</div><div className="muted">With conflicting sources</div></div>
            <div className="stat"><div className="n">{pct(a.low_confidence_share)}</div><div className="muted">Low-confidence identification</div></div>
            <div className="stat"><div className="n">{pct(a.with_unresolved_share)}</div><div className="muted">With unidentified ingredients</div></div>
            <div className="stat"><div className="n">{m.unresolved_ingredients_open}</div><div className="muted">Unidentified ingredients to review</div></div>
            <div className="stat"><div className="n">{Object.values(m.review_queue_open).reduce((x, y) => x + y, 0)}</div><div className="muted">Open review items</div></div>
            <div className="stat"><div className="n">v{m.knowledge_version}</div><div className="muted">Knowledge base</div></div>
          </div>

          <div className="grid-2">
            <section className="card stack-sm">
              <h2>Overall outcomes</h2>
              <div className="viz-list">
                {Object.entries(a.overall_outcomes).map(([o, n]) => {
                  const share = a.total ? Math.round((n / a.total) * 100) : 0;
                  return (
                    <div key={o} className="viz-row">
                      <span><span className={`badge o-${o}`}>{OUTCOME_LABELS[o as Outcome] ?? o}</span></span>
                      <div className="viz-track" role="img" aria-label={`${OUTCOME_LABELS[o as Outcome] ?? o}: ${n} (${share}%)`}>
                        <div className={`viz-fill o-${o}`} style={{ width: `${share}%` }} />
                      </div>
                      <small className="muted" style={{ whiteSpace: "nowrap" }}>{n} ({pct(a.total ? n / a.total : null)})</small>
                    </div>
                  );
                })}
              </div>
              <h3 style={{ marginTop: "1rem" }}>By pathway</h3>
              <div className="table-wrap"><table><tbody>{Object.entries(a.by_kind).map(([k, n]) => <tr key={k}><td>{KIND[k] ?? k}</td><td>{n}</td></tr>)}</tbody></table></div>
            </section>
            <section className="card">
              <h2>Response time</h2>
              <div className="table-wrap"><table>
                <thead><tr><th>Pathway</th><th>Median</th><th>95th pct</th><th>Max</th></tr></thead>
                <tbody>{Object.entries(a.latency_ms).map(([k, v]) => <tr key={k}><td>{KIND[k] ?? k}</td><td>{v.p50} ms</td><td>{v.p95} ms</td><td>{v.max} ms</td></tr>)}</tbody>
              </table></div>
              <details style={{ marginTop: "0.8rem" }}>
                <summary>By stage</summary>
                <div className="table-wrap"><table>
                  <thead><tr><th>Stage</th><th>Median</th><th>95th pct</th></tr></thead>
                  <tbody>{Object.entries(a.stage_latency_ms).map(([k, v]) => <tr key={k}><td>{k.replace(/_/g, " ")}</td><td>{v.p50} ms</td><td>{v.p95} ms</td></tr>)}</tbody>
                </table></div>
              </details>
            </section>
          </div>

          <section className="card">
            <h2>Decision rules applied</h2>
            <p className="muted">How often each rule decided a customer's allergen outcome.</p>
            <div className="table-wrap"><table>
              <thead><tr><th>Rule</th><th>Meaning</th><th>Times</th></tr></thead>
              <tbody>{Object.entries(a.decision_rules).sort((x, y) => y[1] - x[1]).map(([r, n]) => <tr key={r}><td><code>{r}</code></td><td>{RULE_LABELS[r] ?? ""}</td><td>{n}</td></tr>)}</tbody>
            </table></div>
            {Object.keys(a.failed_stages).length > 0 && (
              <p style={{ marginTop: "0.6rem" }}><strong>Failed stages:</strong> {Object.entries(a.failed_stages).map(([k, n]) => `${k.replace(/_/g, " ")} (${n})`).join(", ")}</p>
            )}
          </section>

          <section className="card">
            <h2>System</h2>
            <div className="kv">
              {Object.entries(m.caches).map(([k, c]) => (
                <Fragment key={k}><span>Cache: {k.replace(/_/g, " ")}</span><span>{c.hits} hits / {c.misses} misses · hit rate {pct(c.hit_rate ?? null)}</span></Fragment>
              ))}
              <span>Background jobs</span><span>{m.background_jobs.completed} done, {m.background_jobs.failed} failed, {m.background_jobs.pending} pending ({String(m.background_jobs.mode).replace("_", " ")})</span>
              <span>Photo jobs</span><span>{m.image_jobs.running} running of {m.image_jobs.max_concurrent} · {m.image_jobs.rejected_busy} turned away (busy)</span>
              <span>Photo job time</span><span>{ms(m.image_jobs.duration_ms?.p50)} median · {ms(m.image_jobs.duration_ms?.p95)} P95 · waiting {ms(m.image_jobs.wait_ms?.p95)} P95</span>
              {m.process && (
                <>
                  <span>Server CPU</span><span>{m.process.cpu_seconds != null ? `${m.process.cpu_seconds} s` : "n/a"} (OCR {m.process.cpu_seconds_ocr_processes != null ? `${m.process.cpu_seconds_ocr_processes} s` : "n/a"}) · average {pct(m.process.cpu_average_share)} of one core · {m.process.cpu_count} cores{m.process.load_average ? ` · load ${m.process.load_average.join(" / ")}` : ""}</span>
                  <span>Server memory</span><span>{m.process.memory_rss_mb ?? "n/a"} MB now · {m.process.memory_peak_rss_mb ?? "n/a"} MB peak · {m.process.threads} threads</span>
                </>
              )}
            </div>
          </section>
        </>
      )}
    </div>
  );
}

export function AdminReviewPage() {
  return (
    <div>
      <h1>Review queue</h1>
      <ReviewQueue base="/review-queue" canDecide intro="Uncertain input kept for a person to look at: ambiguous or low-confidence product and dish matches, unreadable or possibly incomplete labels, and dishes not on a restaurant's menu. Customers were given a cautious answer meanwhile." />
    </div>
  );
}

export function UnresolvedPage() {
  const [items, setItems] = useState<UnresolvedIngredient[] | null>(null);
  const [concept, setConcept] = useState<Record<number, string>>({});
  const [error, setError] = useState<unknown>(null);
  const load = () => {
    api<UnresolvedIngredient[]>("/knowledge/unresolved?limit=200").then(setItems).catch(setError);
  };
  useEffect(load, []);
  const decide = async (id: number, status: "resolved" | "ignored") => {
    setError(null);
    try {
      await api(`/knowledge/unresolved/${id}`, { method: "POST", json: { status, concept: concept[id] || null } });
      load();
    } catch (err) {
      setError(err);
    }
  };
  return (
    <div>
      <h1>Unidentified ingredients</h1>
      <p className="muted">Ingredient text the knowledge base didn't recognise. Until it's added, checks containing it can't rule allergens out. Add the ingredient through a knowledge proposal (reviewed by a second administrator), then link it here.</p>
      <ErrorAlert error={error} />
      {!items && !error && <Spinner />}
      {items?.length === 0 && <p className="muted">Nothing to review.</p>}
      {items && items.length > 0 && (
        <div className="table-wrap card"><table>
          <thead><tr><th>Text</th><th>Why unresolved</th><th>Seen</th><th>Where</th><th>Action</th></tr></thead>
          <tbody>
            {items.map((u) => (
              <tr key={u.id}>
                <td><strong>{u.text}</strong><br /><small className="muted">last {formatDate(u.last_seen)}</small></td>
                <td>
                  <small>{(u.reasons ?? []).join("; ")}</small>
                  {u.candidates && u.candidates.length > 0 && <div><small className="muted">Not accepted: {u.candidates.join(", ")}</small></div>}
                </td>
                <td>{u.occurrences}×</td>
                <td><small>{u.source_types.join(", ").replace(/_/g, " ")}</small></td>
                <td>
                  <div className="row" style={{ gap: "0.3rem" }}>
                    <input aria-label={`Concept for ${u.text}`} placeholder="concept slug" value={concept[u.id] ?? ""} onChange={(e) => setConcept({ ...concept, [u.id]: e.target.value })} style={{ width: 140 }} />
                    <button className="small primary" disabled={!concept[u.id]} onClick={() => decide(u.id, "resolved")}>Link</button>
                    <button className="small" onClick={() => decide(u.id, "ignored")}>Not an ingredient</button>
                    <Link to={`/admin/knowledge?text=${encodeURIComponent(u.text)}`}><button className="small">Propose</button></Link>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table></div>
      )}
    </div>
  );
}

export function SourcesPage() {
  const [rows, setRows] = useState<SourceAdapterInfo[] | null>(null);
  const [error, setError] = useState<unknown>(null);
  useEffect(() => {
    api<SourceAdapterInfo[]>("/sources").then(setRows).catch(setError);
  }, []);
  return (
    <div>
      <h1>Data sources</h1>
      <p className="muted">Each source is read through its own adapter. Counts are since the server started.</p>
      <ErrorAlert error={error} />
      {!rows && !error && <Spinner />}
      {rows && (
        <div className="table-wrap card"><table>
          <thead><tr><th>Source</th><th>Calls</th><th>Failures</th><th>Avg time</th><th>Last status</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.name}>
                <td><strong>{r.name.replace(/_/g, " ")}</strong><br /><small className="muted">{r.description}</small></td>
                <td>{r.health.calls}</td>
                <td>{r.health.failures}{r.health.last_failure && <><br /><small className="muted">{r.health.last_failure}</small></>}</td>
                <td>{r.health.average_latency_ms != null ? `${r.health.average_latency_ms} ms` : "–"}</td>
                <td>{r.health.last_status ? <span className={`badge ${["unavailable", "rate_limited", "malformed"].includes(r.health.last_status) ? "o-PRESENT" : "neutral"}`}>{r.health.last_status.replace(/_/g, " ")}</span> : "–"}</td>
              </tr>
            ))}
          </tbody>
        </table></div>
      )}
    </div>
  );
}

export function AdminAuditPage() {
  const [rows, setRows] = useState<AuditEntry[] | null>(null);
  const [error, setError] = useState<unknown>(null);
  useEffect(() => {
    api<AuditEntry[]>("/admin/audit?limit=200").then(setRows).catch(setError);
  }, []);
  return (
    <div>
      <h1>Audit log</h1>
      <p className="muted">Administrator actions: knowledge proposals and decisions, review decisions and ingredient reviews.</p>
      <ErrorAlert error={error} />
      {!rows && !error && <Spinner />}
      {rows?.length === 0 && <p className="muted">No administrator actions yet.</p>}
      {rows && rows.length > 0 && (
        <div className="table-wrap card"><table>
          <thead><tr><th>When</th><th>Action</th><th>Item</th><th>Details</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td><small>{formatDate(r.created_at)}</small></td>
                <td>{r.action}</td>
                <td><small>{r.entity_type.replace(/_/g, " ")} #{r.entity_id}</small></td>
                <td><small className="muted">{Object.entries(r.details).filter(([, v]) => v !== null && v !== "").map(([k, v]) => `${k}: ${typeof v === "object" ? JSON.stringify(v) : v}`).join(" · ")}</small></td>
              </tr>
            ))}
          </tbody>
        </table></div>
      )}
    </div>
  );
}

export function ManufacturerSitesPage() {
  const [rows, setRows] = useState<ManufacturerSite[] | null>(null);
  const [form, setForm] = useState({ brand: "", domain: "", product_url_template: "", note: "" });
  const [error, setError] = useState<unknown>(null);
  const load = () => {
    api<ManufacturerSite[]>("/admin/manufacturer-sites").then(setRows).catch(setError);
  };
  useEffect(load, []);
  const add = async () => {
    setError(null);
    try {
      await api("/admin/manufacturer-sites", { method: "POST", json: form });
      setForm({ brand: "", domain: "", product_url_template: "", note: "" });
      load();
    } catch (err) {
      setError(err);
    }
  };
  const remove = async (id: number) => {
    if (!confirm("Remove this approved site? Its pages will then count only as unverified web pages.")) return;
    try {
      await api(`/admin/manufacturer-sites/${id}`, { method: "DELETE" });
      load();
    } catch (err) {
      setError(err);
    }
  };
  return (
    <div className="stack">
      <div>
        <h1>Manufacturer sites</h1>
        <p className="muted">Only pages on a domain approved here for the product's brand count as manufacturer evidence. Any other page found on the web is an unverified candidate: it can raise a warning but never confirm or rule out an allergen. Pages must also match the product (barcode, or brand, name and variant).</p>
      </div>
      <ErrorAlert error={error} />
      <section className="card">
        <h2>Approve a site</h2>
        <div className="grid-2">
          <label className="field"><span>Brand (as on the product)</span><input value={form.brand} onChange={(e) => setForm({ ...form, brand: e.target.value })} /></label>
          <label className="field"><span>Domain</span><input placeholder="acmebakery.example" value={form.domain} onChange={(e) => setForm({ ...form, domain: e.target.value })} /></label>
        </div>
        <label className="field"><span>Product page pattern (optional)</span><input placeholder="https://acmebakery.example/products/{barcode}" value={form.product_url_template} onChange={(e) => setForm({ ...form, product_url_template: e.target.value })} /></label>
        <label className="field"><span>Why this site is the manufacturer's</span><input value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} /></label>
        <button className="primary" disabled={!form.brand || !form.domain} onClick={add}>Approve site</button>
      </section>
      {!rows && !error && <Spinner />}
      {rows && rows.length > 0 && (
        <div className="table-wrap card"><table>
          <thead><tr><th>Brand</th><th>Domain</th><th>Product pages</th><th>Note</th><th></th></tr></thead>
          <tbody>{rows.map((r) => (
            <tr key={r.id}><td>{r.brand}</td><td>{r.domain}</td><td><small>{r.product_url_template || "–"}</small></td>
              <td><small className="muted">{r.note}</small></td><td><button className="small danger" onClick={() => remove(r.id)}>Remove</button></td></tr>
          ))}</tbody>
        </table></div>
      )}
    </div>
  );
}

function ms(v: number | null | undefined): string {
  return v == null ? "–" : v >= 1000 ? `${(v / 1000).toFixed(1)} s` : `${v} ms`;
}

const OUTCOME_KEYS = ["PRESENT", "POSSIBLE_CROSS_CONTACT", "UNKNOWN", "NOT_LISTED_IN_VERIFIED_RECORDS"] as const;

export function TracesPage() {
  const [kind, setKind] = useState("");
  const [sort, setSort] = useState("recent");
  const [failedOnly, setFailedOnly] = useState(false);
  const [rows, setRows] = useState<TraceSummary[] | null>(null);
  const [open, setOpen] = useState<TraceDetail | null>(null);
  const [lookupId, setLookupId] = useState("");
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    const q = new URLSearchParams({ sort, limit: "50", hours: "168" });
    if (kind) q.set("kind", kind);
    if (failedOnly) q.set("failed_only", "true");
    setRows(null);
    api<TraceSummary[]>(`/admin/assessments?${q}`).then(setRows).catch(setError);
  }, [kind, sort, failedOnly]);

  const show = (id: number | string) => {
    setError(null);
    api<TraceDetail>(`/admin/assessments/${id}`).then(setOpen).catch(setError);
  };

  return (
    <div>
      <h1>Check traces</h1>
      <p className="muted">
        Technical details of recent checks, for finding slow or failing stages. They show timing, processing stages, the
        knowledge version and the kinds of source used: never who ran the check, what was checked, or which allergens.
        Opening a trace is recorded in the audit log.
      </p>
      <ErrorAlert error={error} />
      <div className="card row" style={{ gap: "0.8rem", flexWrap: "wrap", alignItems: "end" }}>
        <label>Kind{" "}
          <select value={kind} onChange={(e) => setKind(e.target.value)}>
            <option value="">All</option><option value="packaged">Packaged food</option>
            <option value="restaurant">Restaurant dish</option><option value="text">Typed ingredients</option>
          </select>
        </label>
        <label>Order{" "}
          <select value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="recent">Most recent</option><option value="slowest">Slowest</option>
          </select>
        </label>
        <label><input type="checkbox" checked={failedOnly} onChange={(e) => setFailedOnly(e.target.checked)} /> Only with a failed stage</label>
        <form onSubmit={(e) => { e.preventDefault(); if (lookupId.trim()) show(lookupId.trim()); }} className="row" style={{ gap: "0.4rem" }}>
          <input aria-label="Check number" placeholder="Check #" value={lookupId} onChange={(e) => setLookupId(e.target.value)} style={{ width: "7rem" }} inputMode="numeric" />
          <button type="submit" className="secondary">Open</button>
        </form>
      </div>

      {open && (
        <section className="card" aria-label={`Trace ${open.id}`}>
          <div className="row" style={{ justifyContent: "space-between" }}>
            <h2>Check #{open.id} <small className="muted">· {open.kind} · {formatDate(open.created_at)}</small></h2>
            <button className="secondary" onClick={() => setOpen(null)}>Close</button>
          </div>
          <div className="kv">
            <span>Total time</span><span>{ms(open.duration_ms)}</span>
            <span>Outcomes</span><span>{OUTCOME_KEYS.filter((k) => open.outcome_counts[k]).map((k) => `${OUTCOME_LABELS[k as Outcome]}: ${open.outcome_counts[k]}`).join(" · ") || "–"}</span>
            <span>Sources</span><span>{open.source_types.map((s) => `${s.type.replace(/_/g, " ")} (${s.verification}${s.used_for_absence ? ", used for absence" : ""}${s.fresh === false ? ", outdated" : ""})`).join(" · ") || "none"}</span>
          </div>
          <TraceView trace={open.trace} duration={open.duration_ms} knowledgeVersion={open.knowledge_version} />
        </section>
      )}

      {!rows && !error && <Spinner />}
      {rows?.length === 0 && <p className="muted">No checks match.</p>}
      {rows && rows.length > 0 && (
        <div className="table-wrap card"><table>
          <thead><tr><th>#</th><th>When</th><th>Kind</th><th>Time</th><th>Stages</th><th>Failed</th><th /></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td>{r.id}</td>
                <td><small>{formatDate(r.created_at)}</small></td>
                <td>{r.kind}</td>
                <td>{ms(r.duration_ms)}</td>
                <td>{r.stages}</td>
                <td>{r.failed_stages.length ? <span className="badge o-PRESENT">{r.failed_stages.join(", ").replace(/_/g, " ")}</span> : ""}</td>
                <td><button className="secondary" onClick={() => show(r.id)}>Open</button></td>
              </tr>
            ))}
          </tbody>
        </table></div>
      )}
    </div>
  );
}

export function IndianAdminPage() {
  const [corrections, setCorrections] = useState<{ id: number; target_type: string; target_slug: string; correction_kind: string; note: string; status: string; evidence_url: string }[]>([]);
  const [slug, setSlug] = useState("");
  const [nameEn, setNameEn] = useState("");
  const [nameMr, setNameMr] = useState("");
  const [nameHi, setNameHi] = useState("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState<unknown>(null);

  function load() {
    api<typeof corrections>("/admin/indian/corrections").then(setCorrections).catch(setError);
  }
  useEffect(() => { load(); }, []);

  async function decide(id: number, status: "approved" | "rejected" | "needs_info") {
    try {
      await api(`/admin/indian/corrections/${id}/decision`, { method: "POST", json: { status, reviewer_note: `Marked ${status} by admin` } });
      load();
    } catch (e) { setError(e); }
  }

  async function addIngredient(e: React.FormEvent) {
    e.preventDefault();
    setMsg("");
    try {
      await api("/admin/indian/ingredients", {
        method: "POST",
        json: { slug, name_en: nameEn, name_mr: nameMr, name_hi: nameHi, verification_status: "verified" },
      });
      setMsg(`Saved ingredient '${slug}'.`);
      setSlug(""); setNameEn(""); setNameMr(""); setNameHi("");
    } catch (err) { setError(err); }
  }

  return (
    <div className="stack">
      <h1>Indian Knowledge &amp; Community Corrections</h1>
      <ErrorAlert error={error} />
      {msg && <div className="alert success">{msg}</div>}
      <div className="card">
        <h2>Pending &amp; Recent Community Corrections</h2>
        {corrections.length === 0 ? <p className="muted">No community corrections submitted yet.</p> : (
          <div className="table-scroll">
            <table>
              <thead><tr><th>ID</th><th>Target</th><th>Kind</th><th>Note</th><th>Status</th><th>Action</th></tr></thead>
              <tbody>
                {corrections.map((c) => (
                  <tr key={c.id}>
                    <td>{c.id}</td>
                    <td>{c.target_type}: {c.target_slug || "–"}</td>
                    <td>{c.correction_kind}</td>
                    <td>{c.note} {c.evidence_url && <small className="muted">({c.evidence_url})</small>}</td>
                    <td><span className="pill">{c.status}</span></td>
                    <td className="row" style={{ gap: "0.35rem" }}>
                      {c.status === "pending" && (
                        <>
                          <button type="button" className="small primary" onClick={() => decide(c.id, "approved")}>Approve</button>
                          <button type="button" className="small secondary" onClick={() => decide(c.id, "rejected")}>Reject</button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
      <form className="card" onSubmit={addIngredient}>
        <h2>Add / Update Indian Ingredient</h2>
        <div className="grid-2">
          <input value={slug} onChange={(e) => setSlug(e.target.value)} placeholder="slug (e.g. kokum)" required />
          <input value={nameEn} onChange={(e) => setNameEn(e.target.value)} placeholder="English name" required />
          <input value={nameMr} onChange={(e) => setNameMr(e.target.value)} placeholder="Marathi name" />
          <input value={nameHi} onChange={(e) => setNameHi(e.target.value)} placeholder="Hindi name" />
        </div>
        <button type="submit" className="primary" style={{ marginTop: "0.75rem" }}>Save Verified Entry</button>
      </form>
    </div>
  );
}
