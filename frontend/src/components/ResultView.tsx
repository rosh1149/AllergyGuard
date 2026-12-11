import { useState } from "react";
import { Link } from "react-router-dom";
import type { AllergenAssessment, AnalysisResult, EvidenceRef, Outcome, SourceSummary, StageRecord, Step } from "../api/types";
import { translateAllergenName, useI18n } from "../i18n/I18nContext";
import type { TranslationKey } from "../i18n/en";
import { OutcomeIcon } from "./Icons";
import { Alert, Disclosure, OutcomeBadge } from "./ui";

export const BASIS_LABELS: Record<string, string> = {
  direct_ingredient: "Listed ingredient",
  derived_ingredient: "Made from an allergen source",
  declared_by_source: "Declared by the source",
  cross_contact: "Cross-contact",
  possible_source: "Ingredient source not stated",
  unverified_source: "Unverified source only",
  free_from_claim: "Free-from claim (cannot be verified)",
  not_found_in_verified_records: "Checked against verified records",
  insufficient_evidence: "Not enough reliable information",
};

export const RULE_LABELS: Record<string, string> = {
  "R1.present_ingredient": "An ingredient in a trusted source indicates this allergen.",
  "R1.present_declared": "A trusted source declares this allergen.",
  "R2.cross_contact_declared": "A trusted source reports cross-contact.",
  "R2.cross_contact_candidate": "An unverified or uncertain source reports cross-contact.",
  "R3.unverified_candidate": "Only an unverified or possibly mismatched source suggests it.",
  "R3.possible_source": "An ingredient may come from this allergen; its source isn't stated.",
  "R4.free_from_claim": "Free-from claims can't be verified, so they never rule an allergen out.",
  "R5.not_listed_verified": "Complete, current, verified sources were checked and don't list it.",
  "R6.absence_not_supported": "No sign of it, but the information isn't good enough to rule it out.",
  "B.no_eligible_source": "No source was complete, verified, current, identified and fully readable.",
  "B.list_mismatch": "The ingredient lists from different sources disagree.",
};

const VERIFICATION: Record<string, string> = {
  label: "Package label",
  verified: "Verified by restaurant staff",
  unverified: "Not yet verified by staff",
  community: "Community database",
  public: "Public web recipe",
  customer: "Customer report (unverified)",
};

const COMPLETENESS: Record<string, string> = {
  complete: "Complete",
  partial: "Partial",
  unavailable: "No ingredient list",
  conflicting: "Conflicts with another source",
};

const METHODS: Record<string, string> = {
  spelling: "spelling fixed",
  ocr_correction: "photo text fixed",
  fuzzy: "close name match",
  semantic: "similar meaning (please check)",
  qualified: "source shown on label",
};

function dateOnly(iso?: string | null) {
  return iso ? new Date(iso).toLocaleDateString(undefined, { dateStyle: "medium" }) : "";
}

function EvidenceLine({ e }: { e: EvidenceRef }) {
  const what = e.ingredient || e.detail || e.matched_term;
  return (
    <li>
      <span>{what && <strong>{what}</strong>}</span>
      {e.matched_as && (
        <small>
          {" "}
          read as “{e.matched_as}”
          {e.match_method && METHODS[e.match_method] ? ` (${METHODS[e.match_method]})` : ""}
        </small>
      )}
      {e.relationship_path && (
        <div>
          <small className="muted">
            Link: {e.relationship_path}
            {e.allergen_category && ` → ${e.allergen_category}`}
            {e.foodon_id && ` (${e.foodon_id})`}
          </small>
        </div>
      )}
      <div>
        <small className="muted">
          {e.source_reference || e.source_name}
          {e.source_verification && ` · ${VERIFICATION[e.source_verification] ?? e.source_verification}`}
          {e.source_as_of && ` · as of ${dateOnly(e.source_as_of)}`}
          {e.match_confidence != null && e.match_confidence < 1 && ` · confidence ${Math.round(e.match_confidence * 100)}%`}
          {e.needs_confirmation && " · please check on the label"}
        </small>
      </div>
    </li>
  );
}

const CROSS_CONTACT: Record<string, string> = {
  reported: "Cross-contact: reported (see above).",
  none_reported: "Cross-contact: records say it was checked and none was found.",
  not_assessed: "Cross-contact: not stated by any source. That is not evidence of no cross-contact.",
};

function AllergenCard({ a }: { a: AllergenAssessment }) {
  const { t } = useI18n();
  const rules = a.rules ?? [];
  return (
    <article className={`allergen-card o-${a.outcome}`}>
      <div className="spread">
        <strong>
          {translateAllergenName(a.code, t, a.name)}
          {a.is_custom && <small className="muted"> {t("customAllergyTag")}</small>}
        </strong>
        <OutcomeBadge outcome={a.outcome} />
      </div>
      <ul>
        {a.reasons.map((r, i) => (
          <li key={i}>{r}</li>
        ))}
      </ul>
      {a.cross_contact && a.cross_contact !== "reported" && (
        <small className="muted" style={{ display: "block", marginTop: "0.4rem" }}>
          {CROSS_CONTACT[a.cross_contact]}
        </small>
      )}
      {(a.evidence.length > 0 || rules.length > 0) && (
        <details className="inner">
          <summary>{t("whyEvidenceSummary")}</summary>
          {a.basis && a.basis.length > 0 && (
            <div className="chips" style={{ marginBottom: "0.5rem" }}>
              {[...new Set(a.basis)].map((b) => (
                <span key={b} className="chip">
                  {BASIS_LABELS[b] ?? b}
                </span>
              ))}
            </div>
          )}
          {a.evidence.length > 0 && (
            <ul className="plain evidence">
              {a.evidence.map((e, i) => (
                <EvidenceLine key={i} e={e} />
              ))}
            </ul>
          )}
          {rules.length > 0 && (
            <div style={{ marginTop: "0.5rem" }}>
              <small className="muted">Decision rule{rules.length > 1 ? "s" : ""}:</small>
              <ul className="rules">
                {rules.map((r) => (
                  <li key={r}>
                    <code>{r}</code> {RULE_LABELS[r] ?? ""}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {a.regulated_in && a.regulated_in.length > 0 && (
            <small className="muted" style={{ display: "block", marginTop: "0.4rem" }}>
              Allergen labelling rules list this in: {a.regulated_in.join(", ")}
            </small>
          )}
        </details>
      )}
    </article>
  );
}

function SourceItem({ s }: { s: SourceSummary }) {
  return (
    <li>
      <div className="spread">
        <strong>{s.name}</strong>
        <span className="row" style={{ gap: "0.35rem" }}>
          <span className="badge neutral">{s.type_label}</span>
          {s.completeness && s.completeness !== "complete" && (
            <span className="badge o-UNKNOWN">{COMPLETENESS[s.completeness]}</span>
          )}
          {s.fresh === false && <span className="badge o-POSSIBLE_CROSS_CONTACT">Out of date</span>}
        </span>
      </div>
      <small className="muted">
        {[
          s.reference,
          s.verification && (VERIFICATION[s.verification] ?? s.verification),
          s.as_of && `as of ${dateOnly(s.as_of)}${s.age_days != null ? ` (${s.age_days} days ago)` : ""}`,
        ]
          .filter(Boolean)
          .join(" · ")}
      </small>
      {s.url && (
        <div style={{ marginTop: "0.25rem" }}>
          <a href={s.url} target="_blank" rel="noreferrer">
            View source
          </a>
        </div>
      )}
      {s.ingredients.length > 0 && (
        <p style={{ margin: "0.35rem 0" }}>
          <small>Ingredients: {s.ingredients.join(", ")}</small>
        </p>
      )}
      {s.unresolved_items && s.unresolved_items.length > 0 && (
        <p style={{ margin: "0.2rem 0" }}>
          <small>Not identified: {s.unresolved_items.join(", ")}</small>
        </p>
      )}
      {s.used_for_absence ? (
        <small className="ok-text">Used to check which allergens are not listed.</small>
      ) : s.not_used_for_absence_reason ? (
        <small className="muted">Not used to rule allergens out: {s.not_used_for_absence_reason}</small>
      ) : null}
    </li>
  );
}

const STAGE_NAMES: Record<string, string> = {
  barcode: "Barcode",
  ocr: "Label reading (OCR)",
  image_recognition: "Product recognition",
  product_lookup: "Product lookup",
  dish_recognition: "Dish recognition",
  dish_match: "Menu match",
  restaurant_records: "Restaurant records",
  public_recipes: "Public recipes",
  normalization: "Ingredient normalization",
  concept_mapping: "Concept mapping",
  fusion: "Evidence fusion",
  decision: "Decision",
  explanation: "Explanation",
  analysis: "Analysis",
};

export function TraceView({
  trace,
  duration,
  knowledgeVersion,
}: {
  trace: StageRecord[];
  duration?: number | null;
  knowledgeVersion?: number;
}) {
  const { t } = useI18n();
  return (
    <Disclosure
      title={t("technicalDetailsSummary")}
      subtitle="Optional pipeline stages, processing times, and knowledge-base version."
      meta={duration != null ? `${duration} ms` : undefined}
      defaultOpen={false}
    >
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Stage</th>
              <th>Status</th>
              <th>Time</th>
              <th>Counts</th>
            </tr>
          </thead>
          <tbody>
            {trace.map((t, i) => (
              <tr key={i}>
                <td>{STAGE_NAMES[t.name] ?? t.name.replace(/_/g, " ")}</td>
                <td>
                  <span className={`badge ${t.status === "done" ? "ok" : t.status === "failed" ? "o-PRESENT" : "neutral"}`}>
                    {t.status}
                  </span>
                </td>
                <td style={{ whiteSpace: "nowrap" }}>{t.duration_ms != null ? `${t.duration_ms} ms` : ""}</td>
                <td>
                  <small className="muted">
                    {Object.entries(t.counts ?? {})
                      .map(([k, v]) => `${k.replace(/_/g, " ")}: ${v}`)
                      .join(" · ")}
                  </small>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {knowledgeVersion != null && (
        <small className="muted" style={{ display: "block", marginTop: "0.5rem" }}>
          Allergen knowledge base version {knowledgeVersion}. These details contain no personal information.
        </small>
      )}
    </Disclosure>
  );
}

// ---- the short answer: one line per allergy the customer listed ----

const SEVERITY: Outcome[] = ["PRESENT", "POSSIBLE_CROSS_CONTACT", "UNKNOWN", "NOT_LISTED_IN_VERIFIED_RECORDS"];

function shorten(t: string, n = 80): string {
  const x = t.replace(/\s+/g, " ").trim();
  return x.length > n ? x.slice(0, n - 1).trimEnd() + "…" : x;
}

type TFn = (key: TranslationKey, vars?: Record<string, string | number>) => string;

/** What was found and where, in a few words. Never says an allergen is absent, only "not found in the records". */
export function glanceText(a: AllergenAssessment, t?: TFn): string {
  const names = (kinds: string[]) => [...new Set(a.evidence.filter((e) => kinds.includes(e.kind)).map((e) => e.ingredient).filter(Boolean))];
  const list = (xs: string[]) => (xs.length > 3 ? `${xs.slice(0, 3).join(", ")} (+${xs.length - 3})` : xs.join(", "));
  switch (a.outcome) {
    case "PRESENT": {
      const ing = names(["presence"]);
      if (ing.length) return t ? t("glanceIn", { list: list(ing) }) : `in ${list(ing)}`;
      return t ? t("outcome_PRESENT") : (a.evidence.some((e) => e.kind === "declared") ? "declared as an allergen by the source" : "found in the ingredients");
    }
    case "POSSIBLE_CROSS_CONTACT": {
      const d = [...new Set(a.evidence.filter((e) => e.kind === "cross_contact" || e.kind === "candidate_cross_contact").map((e) => e.detail).filter(Boolean))];
      const detail = d.length ? shorten(d.slice(0, 2).join("; ")) : "";
      if (t) return detail ? t("glanceCrossContact", { list: detail }) : t("outcome_POSSIBLE_CROSS_CONTACT");
      return detail ? `possible cross-contact: ${detail}` : "possible cross-contact";
    }
    case "UNKNOWN": {
      const ing = names(["possible_source", "candidate"]);
      if (t) return ing.length ? t("glanceNotEnoughWithIng", { list: list(ing) }) : t("glanceNotEnough");
      return ing.length ? `not enough information: ${list(ing)} may contain it` : "not enough reliable information to say";
    }
    default:
      return t ? t("outcome_NOT_LISTED_IN_VERIFIED_RECORDS") : "not in the verified records (this does not prove it is absent)";
  }
}

function AtAGlance({ items }: { items: AllergenAssessment[] }) {
  const { t } = useI18n();
  const sorted = [...items].sort((a, b) => SEVERITY.indexOf(a.outcome) - SEVERITY.indexOf(b.outcome));
  const nonGrouped = sorted.filter((a) => a.outcome !== "UNKNOWN");
  const unknowns = sorted.filter((a) => a.outcome === "UNKNOWN");

  // Group UNKNOWN allergens that share the exact same primary reason to avoid repeating identical warnings.
  const groups = new Map<string, AllergenAssessment[]>();
  for (const a of unknowns) {
    const key = `${glanceText(a, t)}||${a.reasons[0] ?? ""}`;
    const list = groups.get(key) ?? [];
    list.push(a);
    groups.set(key, list);
  }

  return (
    <section aria-label={t("yourAllergiesSection")}>
      <ul className="glance-list">
        {nonGrouped.map((a) => (
          <li key={a.code} className={`glance-row o-${a.outcome}`}>
            <span className="glance-name">
              {translateAllergenName(a.code, t, a.name)}
              {a.is_custom && <small> {t("customAllergyTag")}</small>}
            </span>
            <span className="glance-label">{t(`outcome_${a.outcome}`)}</span>
            <span className="glance-what">{glanceText(a, t)}</span>
          </li>
        ))}
        {[...groups.values()].map((group) => {
          const first = group[0];
          const names = group.map((g) => translateAllergenName(g.code, t, g.name));
          const label =
            names.length === 1
              ? names[0]
              : names.length <= 3
                ? names.join(", ")
                : `${names.slice(0, 3).join(", ")} (+${names.length - 3})`;
          return (
            <li key={group.map((g) => g.code).join("-")} className="glance-row o-UNKNOWN">
              <span className="glance-name">{label}</span>
              <span className="glance-label">{t("outcome_UNKNOWN")}</span>
              <span className="glance-what">{glanceText(first, t)}</span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

const DETAILS_KEY = "allergyguard.resultDetails";
function readDetailsPref(): boolean {
  try {
    return localStorage.getItem(DETAILS_KEY) === "1";
  } catch {
    return false;
  }
}

function nextStepText(o: Outcome, kind: "packaged" | "restaurant" | "text", t: TFn): string {
  const prefix = kind === "packaged" ? "nextStepPackaged" : kind === "restaurant" ? "nextStepRestaurant" : "nextStepText";
  return t(`${prefix}_${o}` as TranslationKey);
}

export function ResultView({
  result,
  saved = true,
  kind = "text",
  hideCommunityShare = false,
}: {
  result: AnalysisResult;
  saved?: boolean;
  kind?: "packaged" | "restaurant" | "text";
  hideCommunityShare?: boolean;
}) {
  const { t, formatDate } = useI18n();
  const o = result.overall_outcome;
  const [details, setDetails] = useState(readDetailsPref);
  const toggle = () => {
    const next = !details;
    setDetails(next);
    try {
      localStorage.setItem(DETAILS_KEY, next ? "1" : "0");
    } catch {
      // Storage unavailable: the choice lasts until the page is closed.
    }
  };
  return (
    <div className="stack" aria-live="polite">
      {/* Layer 1: Quick Answer */}
      <div className={`verdict o-${o}`}>
        <div className="verdict-header">
          <div className="verdict-icon" aria-hidden="true">
            <OutcomeIcon outcome={o} size={24} />
          </div>
          <div style={{ flex: 1, minWidth: 0 }}>
            <span className="verdict-kicker">{t(`outcome_${o}`)}</span>
            <h2>{t(`verdictHeadline_${o}`)}</h2>
            <p>{t(`verdictSubline_${o}`)}</p>
          </div>
        </div>
        {(result.identity_label || (saved && result.assessment_id)) && (
          <div className="verdict-meta">
            {result.identity_label && <span>{t("checkedLabel")} <strong>{result.identity_label}</strong></span>}
            {saved && result.assessment_id && (
              <span>
                {t("savedToHistory")} <Link to={`/history/${result.assessment_id}`}>{t("yourHistoryLink")}</Link>
                {result.evaluated_at && ` · ${formatDate(result.evaluated_at)}`}
              </span>
            )}
          </div>
        )}
        <div className="verdict-meta" style={{ justifyContent: "space-between", alignItems: "center" }}>
          <span style={{ fontWeight: 600 }}>{nextStepText(o, kind, t)}</span>
          <Link to="/guide" style={{ fontSize: "0.86rem", fontWeight: 600 }}>{t("navGuide")}</Link>
        </div>
      </div>

      {/* Layer 2: Your Allergies */}
      <section className="stack-sm">
        <h3 style={{ marginBottom: "0.4rem" }}>{t("yourAllergiesSection")}</h3>
        <AtAGlance items={result.your_allergens} />
        <div>
          <button type="button" className="small" aria-expanded={details} aria-controls="result-details" onClick={toggle}>
            {details ? t("hide") : t("whyEvidenceSummary")}
          </button>
        </div>
        {details && (
          <section id="result-details" aria-label={t("yourAllergiesSection")}>
            <div className="allergen-list">
              {result.your_allergens.map((a) => (
                <AllergenCard key={a.code} a={a} />
              ))}
            </div>
          </section>
        )}
      </section>

      {/* Layer 3: Other Allergens */}
      {result.other_allergens.length > 0 && (
        <section className="card">
          <h3>{t("otherAllergensSection")}</h3>
          <div className="chips" style={{ marginTop: "0.5rem" }}>
            {result.other_allergens.map((a) => (
              <span key={a.code} className={`badge o-${a.outcome}`}>
                <OutcomeIcon outcome={a.outcome} size={13} />
                <span>
                  {translateAllergenName(a.code, t, a.name)}: {t(`outcome_${a.outcome}`)}
                </span>
              </span>
            ))}
          </div>
        </section>
      )}

      {/* Layer 4: Conflicting Information & Limitations */}
      {result.conflicts.length > 0 && (
        <Alert kind="warn" title={t("conflictingInfoTitle")}>
          <ul style={{ margin: "0.25rem 0 0", paddingLeft: "1.1rem" }}>
            {result.conflicts.map((c, i) => (
              <li key={c.id || i}>
                {c.description}
                {c.status === "unresolved" && <strong> Unresolved.</strong>}
                {c.resolution && (
                  <div>
                    <small>{t("howHandled")} {c.resolution}</small>
                  </div>
                )}
              </li>
            ))}
          </ul>
        </Alert>
      )}

      {result.limitations.length > 0 && (() => {
        const uniqueLimits = [...new Set(result.limitations)];
        return (
          <section className="card">
            <h3>{t("limitationsTitle")}</h3>
            <ul style={{ margin: "0.25rem 0 0", paddingLeft: "1.15rem" }}>
              {uniqueLimits.map((l, i) => (
                <li key={i}>{l}</li>
              ))}
            </ul>
          </section>
        );
      })()}

      {/* Level 1: Everyday User Explanation */}
      <Disclosure
        title={t("explanationSummary")}
        subtitle={t(`verdictSubline_${o}`)}
        meta={result.explanation_source === "llm" ? t("explanationAiNote") : undefined}
        defaultOpen={true}
      >
        {result.explanation_source === "llm" ? (
          <div className="explanation">{result.explanation}</div>
        ) : (
          <div className="explanation stack-sm">
            <p style={{ margin: 0, fontWeight: 600 }}>{t(`verdictHeadline_${o}`)}</p>
            {result.identity_label && (
              <p style={{ margin: 0 }}>
                <strong>{t("expChecked")}:</strong> {result.identity_label}
              </p>
            )}
            {result.your_allergens.length > 0 && (
              <div>
                <strong>{t("expYourAllergens")}:</strong>
                <ul style={{ margin: "0.25rem 0 0", paddingLeft: "1.2rem" }}>
                  {result.your_allergens.map((a) => (
                    <li key={a.code}>
                      <strong>{translateAllergenName(a.code, t, a.name)}:</strong> {t(`outcome_${a.outcome}`)} — {glanceText(a, t)}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {result.other_allergens.length > 0 && (
              <p style={{ margin: 0 }}>
                <strong>{t("expOtherAllergens")}:</strong>{" "}
                {result.other_allergens.map((a) => `${translateAllergenName(a.code, t, a.name)} (${t(`outcome_${a.outcome}`)})`).join(", ")}
              </p>
            )}
            {result.conflicts.length > 0 && (
              <div>
                <strong>{t("expConflicts")}:</strong>
                <ul style={{ margin: "0.25rem 0 0", paddingLeft: "1.2rem" }}>
                  {result.conflicts.map((c, idx) => (
                    <li key={idx}>{c.description}</li>
                  ))}
                </ul>
              </div>
            )}
            <p className="muted" style={{ margin: 0, fontSize: "0.9rem" }}>
              {t("expFooterConfirm")}
            </p>
          </div>
        )}
        {result.explanation_grounding && result.explanation_grounding.mode && (
          <div style={{ marginTop: "0.5rem" }}>
            <small className="muted">
              {result.explanation_grounding.mode === "openrouter_rag" ? t("groundingOpenRouter") : t("groundingTemplate")}
              {typeof result.explanation_grounding.evidence_items === "number" && ` · ${result.explanation_grounding.evidence_items}`}
              {typeof result.explanation_grounding.foodon_concepts === "number" && result.explanation_grounding.foodon_concepts > 0 && ` · ${result.explanation_grounding.foodon_concepts} FoodOn`}
            </small>
          </div>
        )}
      </Disclosure>

      {/* Level 2: Advanced Technical & Evidence Details */}
      <div className="advanced-section-divider">
        <span>Advanced technical &amp; source details</span>
      </div>

      {result.extracted_entities && result.extracted_entities.length > 0 && (() => {
        const usable = result.extracted_entities
          .map((ent) => ({
            ...ent,
            displayName: ent.text?.trim() || ent.normalized?.trim() || ent.concept_slug?.replace(/_/g, " ") || "",
          }))
          .filter((ent) => ent.displayName.length > 0);
        return (
          <Disclosure
            title="Detected ingredients"
            subtitle="View identified ingredient entities from the label or dish."
            meta={`${usable.length} detected`}
            defaultOpen={false}
          >
            {usable.length === 0 ? (
              <p className="muted" style={{ margin: 0 }}>No usable ingredient entity names were recorded for this check.</p>
            ) : (
              <ul className="plain">
                {usable.map((ent, idx) => (
                  <li key={`${ent.start}-${ent.end}-${idx}`} className="spread" style={{ gap: "0.5rem", padding: "0.35rem 0" }}>
                    <span>
                      <strong>{ent.displayName}</strong>
                      {ent.allergen_hint && <small className="muted"> → {ent.allergen_hint}</small>}
                      {ent.foodon_id && <small className="muted"> ({ent.foodon_id})</small>}
                    </span>
                    <span className="badge neutral">
                      {ent.label}
                      {ent.label === "AMBIGUOUS"
                        ? " · source unstated"
                        : ent.method === "kb_lexicon" && ent.confidence >= 0.95
                          ? " · exact match"
                          : ent.confidence < 0.95
                            ? ` · ${Math.round(ent.confidence * 100)}%`
                            : ""}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </Disclosure>
        );
      })()}

      {result.sources.length > 0 && (
        <Disclosure
          title={t("sourcesSummary")}
          subtitle={t("sourcesSubtitle")}
          meta={result.sources.length === 1 ? t("sourceCountOne") : t("sourceCountMany", { count: result.sources.length })}
          defaultOpen={false}
        >
          <ul className="plain">
            {result.sources.map((s) => (
              <SourceItem key={s.id} s={s} />
            ))}
          </ul>
        </Disclosure>
      )}

      {/* Layer 6: Technical Processing Details */}
      {result.trace && result.trace.length > 0 && (
        <TraceView trace={result.trace} duration={result.duration_ms} knowledgeVersion={result.knowledge_version} />
      )}

      {saved && !hideCommunityShare && result.assessment_id != null && (
        <div style={{ marginTop: "0.6rem" }}>
          <Link
            className="btn btn-sm"
            to={`/community/share?sourceKind=${kind === "restaurant" ? "restaurant" : "packaged"}&ingredient=${encodeURIComponent(result.your_allergens.find((a) => a.outcome === "PRESENT")?.evidence?.[0]?.ingredient || result.identity_label || "")}&allergen=${encodeURIComponent(result.your_allergens.find((a) => a.outcome === "PRESENT")?.name || "")}&product=${encodeURIComponent(result.identity_label || "")}`}
          >
            {t("shareCommunityBtn")}
          </Link>
        </div>
      )}

      <p className="disclaimer">{t("verdictSubline_" + o as TranslationKey)}</p>
    </div>
  );
}

export function StepsList({ steps }: { steps: Step[] }) {
  const { t } = useI18n();
  const validSteps = steps.filter((s) => s && s.name && s.name.trim());
  if (validSteps.length === 0) return null;
  const stepLabel = (name: string) => {
    const key = `stepName_${name}` as TranslationKey;
    const translated = t(key);
    return translated === key ? name.replace(/_/g, " ") : translated;
  };
  const statusLabel = (st: string) => {
    const key = `stepStatus_${st}` as TranslationKey;
    const translated = t(key);
    return translated === key ? st : translated;
  };
  return (
    <details>
      <summary>{t("howCheckedSummary")}</summary>
      <ul className="plain" style={{ listStyle: "none", padding: 0, margin: "0.5rem 0 0" }}>
        {validSteps.map((s, i) => (
          <li key={i} className="spread">
            <span>
              <strong>{stepLabel(s.name)}</strong>
              {s.detail && <small className="muted"> — {s.detail}</small>}
            </span>
            <span className={`badge ${s.status === "done" ? "ok" : s.status === "failed" ? "o-PRESENT" : "neutral"}`}>
              {statusLabel(s.status)}
            </span>
          </li>
        ))}
      </ul>
    </details>
  );
}
