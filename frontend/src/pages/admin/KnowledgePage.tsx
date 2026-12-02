import { FormEvent, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "../../api/client";
import { useAuth } from "../../auth/AuthContext";
import { useAllergens } from "../../components/useAllergens";
import { ErrorAlert, Field, formatDate, Spinner } from "../../components/ui";

// Knowledge-base maintenance: one administrator proposes a change, a different administrator
// approves or rejects it. Approval re-runs the graph rules and the regression cases; a change that
// breaks them is not published (the server answers 409 and the proposal records why).

type Kind = "concept" | "alias" | "relation" | "allergen_term" | "regulatory_entry" | "foodon_mapping" | "retire_relation";
type Status = "pending" | "approved" | "rejected";

interface Proposal {
  id: number;
  kind: Kind;
  payload: Record<string, unknown>;
  reason: string;
  source: string;
  status: Status;
  proposed_by_id: number | null;
  decided_by_id: number | null;
  decided_at: string | null;
  decision_note: string;
  resulting_version: number | null;
  created_at: string;
}

interface Change {
  id: number;
  version: number;
  action: string;
  entity_type: string;
  details: { reason?: string; note?: string };
  proposal_id: number | null;
  created_at: string;
}

interface Summary {
  version: number;
  concepts: number;
  aliases: number;
  relations: number;
  pending_proposals: number;
  open_unresolved: number;
}

interface ConceptLite { slug: string; name: string }

const KINDS: Record<Kind, string> = {
  alias: "Another name for an existing ingredient",
  concept: "New ingredient concept",
  relation: "Relation between concepts (e.g. ghee derived from milk)",
  allergen_term: "Allergen synonym or look-alike exclusion",
  regulatory_entry: "Entry in a regional allergen list",
  foodon_mapping: "Set or correct a FoodOn identifier",
  retire_relation: "Retire an existing relation",
};

const CONCEPT_TYPES = ["ingredient", "food_source", "derivative", "protein", "allergen_substance", "additive", "prepared_food", "general_term"];
const RELATIONS = ["derived_from", "is_a", "contains_component", "contains_protein", "is_source_of", "is_regulated_as"];
const ALLERGEN_RELATIONS = new Set(["is_regulated_as"]);

const EMPTY: Record<string, string> = {
  slug: "", name: "", concept_type: "ingredient", aliases: "", foodon_id: "", description: "",
  concept: "", alias: "", subject: "", relation: "derived_from", object: "", allergen: "", certainty: "definite",
  term: "", term_kind: "synonym", jurisdiction: "", label_name: "", evidence: "", relation_id: "",
};

function payloadFor(kind: Kind, f: Record<string, string>): Record<string, unknown> {
  switch (kind) {
    case "concept":
      return {
        slug: f.slug.trim(), name: f.name.trim(), concept_type: f.concept_type, description: f.description.trim(),
        aliases: f.aliases.split(",").map((a) => a.trim()).filter(Boolean),
        ...(f.foodon_id.trim() ? { foodon_id: f.foodon_id.trim() } : {}),
      };
    case "alias":
      return { concept: f.concept.trim(), alias: f.alias.trim() };
    case "relation":
      return ALLERGEN_RELATIONS.has(f.relation)
        ? { subject: f.subject.trim(), relation: f.relation, allergen: f.allergen, certainty: f.certainty }
        : { subject: f.subject.trim(), relation: f.relation, object: f.object.trim(), certainty: f.certainty };
    case "allergen_term":
      return { allergen: f.allergen, term: f.term.trim(), kind: f.term_kind };
    case "regulatory_entry":
      return { allergen: f.allergen, jurisdiction: f.jurisdiction, label_name: f.label_name.trim() };
    case "foodon_mapping":
      return { concept: f.concept.trim(), foodon_id: f.foodon_id.trim() || null, evidence: f.evidence.trim() };
    case "retire_relation":
      return { relation_id: Number(f.relation_id) };
  }
}

/** One readable line for a proposal's payload. */
function describe(p: Proposal): string {
  const d = p.payload as Record<string, string | string[] | null>;
  switch (p.kind) {
    case "concept":
      return `New ${String(d.concept_type ?? "ingredient").replace(/_/g, " ")} "${d.name}" (${d.slug})` +
        (Array.isArray(d.aliases) && d.aliases.length ? `, also called ${d.aliases.join(", ")}` : "");
    case "alias":
      return `"${d.alias}" is another name for ${d.concept}`;
    case "relation":
      return `${d.subject} ${String(d.relation).replace(/_/g, " ")} ${d.object ?? `allergen ${d.allergen}`} (${d.certainty ?? "definite"})`;
    case "allergen_term": {
      const allergenLabel = d.allergen ?? d.allergen_code ?? "unknown allergen";
      return d.kind === "exclusion" ? `"${d.term}" is NOT ${allergenLabel} (look-alike)` : `"${d.term}" means ${allergenLabel}`;
    }
    case "regulatory_entry":
      return `${d.jurisdiction} list: ${d.allergen} labelled "${d.label_name}"`;
    case "foodon_mapping":
      return d.foodon_id ? `${d.concept} → ${d.foodon_id}` : `Remove the FoodOn id of ${d.concept}`;
    case "retire_relation":
      return `Retire relation #${d.relation_id}`;
  }
}

export function KnowledgePage() {
  const { user } = useAuth();
  const { allergens } = useAllergens();
  const [params] = useSearchParams();
  const [summary, setSummary] = useState<Summary | null>(null);
  const [concepts, setConcepts] = useState<ConceptLite[]>([]);
  const [jurisdictions, setJurisdictions] = useState<string[]>([]);
  const [proposals, setProposals] = useState<Proposal[] | null>(null);
  const [changes, setChanges] = useState<Change[]>([]);
  const [tab, setTab] = useState<Status>("pending");
  const [kind, setKind] = useState<Kind>("alias");
  const [form, setForm] = useState<Record<string, string>>({ ...EMPTY, alias: params.get("text") ?? "" });
  const [reason, setReason] = useState(params.get("text") ? `Seen in checks as unidentified text: "${params.get("text")}"` : "");
  const [source, setSource] = useState("");
  const [notes, setNotes] = useState<Record<number, string>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [done, setDone] = useState("");

  const load = () => {
    api<Summary>("/knowledge/summary").then(setSummary).catch(setError);
    api<Proposal[]>("/knowledge/proposals").then(setProposals).catch(setError);
    api<Change[]>("/knowledge/changes?limit=30").then(setChanges).catch(setError);
  };
  useEffect(() => {
    load();
    api<ConceptLite[]>("/knowledge/concepts?limit=500").then(setConcepts).catch(setError);
    api<{ jurisdiction: string }[]>("/knowledge/regulatory").then((ls) => {
      const js = ls.map((l) => l.jurisdiction);
      setJurisdictions(js);
      setForm((f) => ({ ...f, jurisdiction: f.jurisdiction || js[0] || "" }));
    }).catch(setError);
  }, []);
  useEffect(() => {
    if (allergens.length) setForm((f) => ({ ...f, allergen: f.allergen || allergens[0].code }));
  }, [allergens]);

  const set = (k: string) => (e: { target: { value: string } }) => setForm({ ...form, [k]: e.target.value });

  const propose = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true); setError(null); setDone("");
    try {
      const p = await api<Proposal>("/knowledge/proposals", { method: "POST", json: { kind, payload: payloadFor(kind, form), reason, source } });
      setDone(`Proposal #${p.id} sent. A different administrator must approve it before it takes effect.`);
      setForm({ ...EMPTY, allergen: form.allergen, jurisdiction: form.jurisdiction });
      setReason(""); setSource(""); setTab("pending");
      load();
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  const decide = async (p: Proposal, approve: boolean) => {
    setBusy(true); setError(null); setDone("");
    try {
      const r = await api<Proposal>(`/knowledge/proposals/${p.id}/decision`, { method: "POST", json: { approve, note: notes[p.id] ?? "" } });
      setDone(approve ? `Approved: knowledge base is now version ${r.resulting_version}.` : `Proposal #${p.id} rejected.`);
      load();
    } catch (err) {
      setError(err);
      load();
    } finally {
      setBusy(false);
    }
  };

  const conceptInput = (k: string, label: string) => (
    <Field label={label} hint="Concept id, e.g. milk_powder (pick from the list as you type).">
      <input required list="concept-slugs" value={form[k]} onChange={set(k)} />
    </Field>
  );
  const allergenSelect = (
    <Field label="Allergen">
      <select aria-label="Allergen" value={form.allergen} onChange={set("allergen")}>
        {allergens.map((a) => <option key={a.code} value={a.code}>{a.name}</option>)}
      </select>
    </Field>
  );

  const shown = proposals?.filter((p) => p.status === tab) ?? [];

  return (
    <div>
      <h1>Knowledge base</h1>
      <p className="muted">
        Ingredient names, relations and allergen lists the engine reasons with. Changes are proposed here and take effect
        only when a <strong>different</strong> administrator approves them; approval re-checks the graph rules and the
        regression cases, and a change that breaks them is not published.
      </p>
      {summary && (
        <div className="grid-4" style={{ marginBottom: "1rem" }}>
          <div className="stat"><div className="n">v{summary.version}</div><div className="muted">Current version</div></div>
          <div className="stat"><div className="n">{summary.concepts}</div><div className="muted">Concepts</div></div>
          <div className="stat"><div className="n">{summary.aliases}</div><div className="muted">Names</div></div>
          <div className="stat"><div className="n">{summary.relations}</div><div className="muted">Relations</div></div>
          <div className="stat"><div className="n">{summary.pending_proposals}</div><div className="muted">Waiting for review</div></div>
        </div>
      )}
      <ErrorAlert error={error} />
      {done && <div className="alert success" role="status">{done}</div>}

      <section className="card">
        <h2>Proposals</h2>
        <div className="tabs" role="tablist">
          {(["pending", "approved", "rejected"] as Status[]).map((t) => (
            <button key={t} role="tab" aria-selected={tab === t} onClick={() => setTab(t)}>
              {t === "pending" ? "Waiting for review" : t[0].toUpperCase() + t.slice(1)}
              {proposals && ` (${proposals.filter((p) => p.status === t).length})`}
            </button>
          ))}
        </div>
        {!proposals && !error && <Spinner />}
        {proposals && shown.length === 0 && <p className="muted">Nothing here.</p>}
        {shown.map((p) => {
          const mine = p.proposed_by_id === user?.id;
          return (
            <div key={p.id} className="card proposal" aria-label={`Proposal ${p.id}`}>
              <div className="row" style={{ justifyContent: "space-between", gap: "0.6rem", flexWrap: "wrap" }}>
                <strong>#{p.id} · {describe(p)}</strong>
                <small className="muted">{KINDS[p.kind]} · {formatDate(p.created_at)} · {mine ? "proposed by you" : `proposed by admin #${p.proposed_by_id}`}</small>
              </div>
              {p.reason && <p style={{ margin: "0.4rem 0 0" }}>Why: {p.reason}</p>}
              {p.source && <p className="muted" style={{ margin: "0.2rem 0 0" }}>Source: {p.source}</p>}
              {p.decision_note && <p className="muted" style={{ margin: "0.2rem 0 0" }}>Decision note: {p.decision_note}</p>}
              {p.status === "approved" && <p className="muted" style={{ margin: "0.2rem 0 0" }}>Published in version {p.resulting_version} · {formatDate(p.decided_at)}</p>}
              {p.status === "pending" && (
                mine ? (
                  <p className="muted" style={{ marginTop: "0.5rem" }}>Waiting for a different administrator to review it.</p>
                ) : (
                  <div className="row" style={{ gap: "0.5rem", marginTop: "0.6rem", flexWrap: "wrap" }}>
                    <input aria-label={`Note for proposal ${p.id}`} placeholder="Note (optional)" value={notes[p.id] ?? ""}
                      onChange={(e) => setNotes({ ...notes, [p.id]: e.target.value })} style={{ flex: 1, minWidth: "12rem" }} />
                    <button className="primary" disabled={busy} onClick={() => decide(p, true)}>Approve</button>
                    <button className="danger" disabled={busy} onClick={() => decide(p, false)}>Reject</button>
                  </div>
                )
              )}
            </div>
          );
        })}
      </section>

      <form className="card" onSubmit={propose}>
        <h2>Propose a change</h2>
        <Field label="What kind of change">
          <select aria-label="Kind of change" value={kind} onChange={(e) => setKind(e.target.value as Kind)}>
            {Object.entries(KINDS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
          </select>
        </Field>
        <datalist id="concept-slugs">
          {concepts.map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}
        </datalist>

        {kind === "concept" && (
          <>
            <div className="grid-2">
              <Field label="Id" hint="a-z, 0-9 and _, e.g. lemongrass"><input required pattern="[a-z0-9_]{2,80}" value={form.slug} onChange={set("slug")} /></Field>
              <Field label="Name"><input required value={form.name} onChange={set("name")} /></Field>
            </div>
            <div className="grid-2">
              <Field label="Type">
                <select aria-label="Concept type" value={form.concept_type} onChange={set("concept_type")}>
                  {CONCEPT_TYPES.map((t) => <option key={t} value={t}>{t.replace(/_/g, " ")}</option>)}
                </select>
              </Field>
              <Field label="FoodOn id (optional)" hint="e.g. FOODON:03420180"><input value={form.foodon_id} onChange={set("foodon_id")} /></Field>
            </div>
            <Field label="Other names (optional)" hint="Comma-separated"><input value={form.aliases} onChange={set("aliases")} /></Field>
            <Field label="Description (optional)"><input value={form.description} onChange={set("description")} /></Field>
            <p className="muted">A new concept carries no allergen until a relation links it to one: propose the relation next.</p>
          </>
        )}
        {kind === "alias" && (
          <div className="grid-2">
            {conceptInput("concept", "Concept")}
            <Field label="Other name"><input required value={form.alias} onChange={set("alias")} /></Field>
          </div>
        )}
        {kind === "relation" && (
          <>
            <div className="grid-2">
              {conceptInput("subject", "Subject concept")}
              <Field label="Relation">
                <select aria-label="Relation" value={form.relation} onChange={set("relation")}>
                  {RELATIONS.map((r) => <option key={r} value={r}>{r.replace(/_/g, " ")}</option>)}
                </select>
              </Field>
            </div>
            <div className="grid-2">
              {ALLERGEN_RELATIONS.has(form.relation) ? allergenSelect : conceptInput("object", "Object concept")}
              <Field label="Certainty" hint="Possible = may contain; it can warn but never rule an allergen out.">
                <select aria-label="Certainty" value={form.certainty} onChange={set("certainty")}>
                  <option value="definite">Definite</option>
                  <option value="possible">Possible</option>
                </select>
              </Field>
            </div>
          </>
        )}
        {kind === "allergen_term" && (
          <div className="grid-2">
            {allergenSelect}
            <Field label="Term"><input required value={form.term} onChange={set("term")} /></Field>
            <Field label="Meaning">
              <select aria-label="Term meaning" value={form.term_kind} onChange={set("term_kind")}>
                <option value="synonym">Synonym: this word means the allergen</option>
                <option value="exclusion">Exclusion: looks like it but is not (e.g. eggplant)</option>
              </select>
            </Field>
          </div>
        )}
        {kind === "regulatory_entry" && (
          <div className="grid-2">
            <Field label="List">
              <select aria-label="Allergen list" value={form.jurisdiction} onChange={set("jurisdiction")}>
                {jurisdictions.map((j) => <option key={j} value={j}>{j}</option>)}
              </select>
            </Field>
            {allergenSelect}
            <Field label="Name as written in the regulation"><input required value={form.label_name} onChange={set("label_name")} /></Field>
          </div>
        )}
        {kind === "foodon_mapping" && (
          <>
            <div className="grid-2">
              {conceptInput("concept", "Concept")}
              <Field label="FoodOn id" hint="Leave empty to remove the mapping."><input value={form.foodon_id} onChange={set("foodon_id")} /></Field>
            </div>
            <Field label="Evidence" hint="The FoodOn label and release that justify it, or why the current one is wrong.">
              <input required value={form.evidence} onChange={set("evidence")} />
            </Field>
          </>
        )}
        {kind === "retire_relation" && (
          <Field label="Relation number" hint="Shown on the concept's relations and in the change log.">
            <input required inputMode="numeric" pattern="[0-9]+" value={form.relation_id} onChange={set("relation_id")} />
          </Field>
        )}

        <Field label="Why"><textarea required value={reason} onChange={(e) => setReason(e.target.value)} placeholder="What this fixes, e.g. seen unidentified in 12 checks" /></Field>
        <Field label="Source (optional)"><input value={source} onChange={(e) => setSource(e.target.value)} placeholder="Regulation, reference or label photo" /></Field>
        <button className="primary" disabled={busy}>{busy ? "Sending…" : "Send for review"}</button>
      </form>

      <section className="card">
        <h2>Recent changes</h2>
        {changes.length === 0 ? <p className="muted">No changes since the knowledge base was seeded.</p> : (
          <div className="table-wrap"><table>
            <thead><tr><th>Version</th><th>When</th><th>Change</th><th>Why</th></tr></thead>
            <tbody>
              {changes.map((c) => (
                <tr key={c.id}>
                  <td>v{c.version}</td>
                  <td><small>{formatDate(c.created_at)}</small></td>
                  <td>{c.action.replace(/[._]/g, " ")}{c.proposal_id ? ` (proposal #${c.proposal_id})` : ""}</td>
                  <td><small className="muted">{c.details?.reason ?? ""}</small></td>
                </tr>
              ))}
            </tbody>
          </table></div>
        )}
      </section>
    </div>
  );
}
