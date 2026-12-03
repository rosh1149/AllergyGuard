import { useState } from "react";
import { api } from "../../api/client";
import type { CrossContactKind, CrossContactLevel, CrossContactRecord, CrossContactStatus, RecipeInput, RecipeVersion } from "../../api/types";

export const CC_KINDS: Record<CrossContactKind, string> = {
  shared_equipment: "Shared equipment",
  shared_fryer: "Shared fryer or oil",
  preparation_area: "Shared preparation area",
  utensils: "Shared utensils",
  storage: "Storage",
  manufacturing_facility: "Supplier's facility",
  supplier: "Supplier information",
  other: "Other",
};
export const CC_STATUS: Record<CrossContactStatus, string> = {
  verified: "Checked by staff",
  reported: "Reported, not checked",
  unknown: "Unknown",
};
import { useAllergens } from "../../components/useAllergens";
import { ErrorAlert, Field } from "../../components/ui";
import { useDash } from "./context";

export function emptyRecipe(): RecipeInput {
  return { ingredients: [{ name: "", notes: "", allergen_codes: [] }], dish_allergen_codes: [], cross_contacts: [], cross_contact_reviewed: false, change_note: "", mark_verified: false };
}

export function recipeFromVersion(v: RecipeVersion | null): RecipeInput {
  if (!v) return emptyRecipe();
  return {
    ingredients: v.ingredients.map((i) => ({ name: i.name, notes: i.notes, allergen_codes: [...i.allergen_codes] })),
    dish_allergen_codes: [...v.dish_allergen_codes],
    cross_contacts: v.cross_contacts.map((c) => ({ ...c, kind: c.kind ?? "other", status: c.status ?? "verified", ingredient: c.ingredient ?? "" })),
    cross_contact_reviewed: Boolean(v.cross_contact_reviewed),
    change_note: "",
    mark_verified: false,
  };
}

/** Ready a recipe for saving. Untouched blank rows are dropped; a cross-contact row that has details
 * but no allergen is an error, never silently discarded (it would vanish from the dish). */
export function cleanRecipe(r: RecipeInput): RecipeInput {
  const missing = r.cross_contacts
    .map((c, i) => ({ c, n: i + 1 }))
    .filter(({ c }) => !c.allergen_code && (c.description.trim() || c.ingredient || c.kind !== "other"));
  if (missing.length) {
    const rows = missing.map(({ n, c }) => `row ${n}${c.description.trim() ? ` ("${c.description.trim()}")` : ""}`).join(", ");
    throw new Error(`Choose the allergen for cross-contact ${rows}, or remove ${missing.length > 1 ? "those rows" : "that row"}. Nothing was saved.`);
  }
  return {
    ...r,
    ingredients: r.ingredients.filter((i) => i.name.trim()).map((i) => ({ ...i, name: i.name.trim() })),
    cross_contacts: r.cross_contacts.filter((c) => c.allergen_code),
  };
}

function CodeToggles({ value, onChange, label }: { value: string[]; onChange: (v: string[]) => void; label: string }) {
  const { allergens } = useAllergens();
  return (
    <div className="code-select" role="group" aria-label={label}>
      {allergens.map((a) => {
        const on = value.includes(a.code);
        return (
          <button key={a.code} type="button" aria-pressed={on} onClick={() => onChange(on ? value.filter((c) => c !== a.code) : [...value, a.code])}>
            {a.name.replace("Cereals containing gluten", "Gluten").replace("Sulphur dioxide and sulphites", "Sulphites")}
          </button>
        );
      })}
    </div>
  );
}

export function RecipeEditor({
  value,
  onChange,
  canVerify,
  showNote = true,
}: {
  value: RecipeInput;
  onChange: (r: RecipeInput) => void;
  canVerify: boolean;
  showNote?: boolean;
}) {
  const { rid } = useDash();
  const { allergens } = useAllergens();
  const [checking, setChecking] = useState(false);
  const [checkMsg, setCheckMsg] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [pasteText, setPasteText] = useState("");
  const [aiBusy, setAiBusy] = useState(false);
  const [aiSuggestions, setAiSuggestions] = useState<
    { original: string; standardized_name: string; candidate_allergens: string[]; is_compound: boolean; note: string }[]
  >([]);
  const [aiSource, setAiSource] = useState("");

  const runAiAssist = async () => {
    if (!pasteText.trim()) return;
    setAiBusy(true);
    setError(null);
    try {
      const res = await api<{
        source: string;
        items: { original: string; standardized_name: string; candidate_allergens: string[]; is_compound: boolean; note: string }[];
      }>(`/restaurants/${rid}/menu/ai-assist`, {
        method: "POST",
        json: { raw_text: pasteText },
      });
      setAiSuggestions(res.items);
      setAiSource(res.source);
    } catch (e) {
      setError(e);
    } finally {
      setAiBusy(false);
    }
  };

  const acceptAiItem = (item: { standardized_name: string; candidate_allergens: string[]; note: string }) => {
    const existing = value.ingredients.filter((i) => i.name.trim());
    onChange({
      ...value,
      ingredients: [
        ...existing,
        { name: item.standardized_name, notes: item.note, allergen_codes: item.candidate_allergens },
      ],
    });
    setAiSuggestions((prev) => prev.filter((x) => x.standardized_name !== item.standardized_name));
  };

  const setCC = (i: number, patch: Partial<CrossContactRecord>) =>
    onChange({ ...value, cross_contacts: value.cross_contacts.map((x, j) => (j === i ? { ...x, ...patch } : x)) });
  const setIng = (i: number, patch: Partial<RecipeInput["ingredients"][number]>) =>
    onChange({ ...value, ingredients: value.ingredients.map((x, j) => (j === i ? { ...x, ...patch } : x)) });

  const suggest = async () => {
    const names = value.ingredients.map((i) => i.name.trim()).filter(Boolean);
    if (!names.length) return;
    setChecking(true);
    setError(null);
    try {
      const res = await api<{ name: string; allergen_codes: string[] }[]>(`/restaurants/${rid}/ingredients/check`, { method: "POST", json: { names } });
      const byName = Object.fromEntries(res.map((r) => [r.name, r.allergen_codes]));
      let added = 0;
      onChange({
        ...value,
        ingredients: value.ingredients.map((i) => {
          const extra = (byName[i.name.trim()] ?? []).filter((c) => !i.allergen_codes.includes(c));
          added += extra.length;
          return { ...i, allergen_codes: [...i.allergen_codes, ...extra] };
        }),
      });
      setCheckMsg(added ? `Added ${added} suggested allergen mark${added > 1 ? "s" : ""}. Please review them.` : "No additional allergens suggested.");
    } catch (err) {
      setError(err);
    } finally {
      setChecking(false);
    }
  };

  return (
    <div>
      <ErrorAlert error={error} />
      <div className="spread">
        <h3 style={{ margin: 0 }}>Ingredients</h3>
        <button type="button" className="small" onClick={suggest} disabled={checking}>
          {checking ? "Checking…" : "Suggest allergens from names"}
        </button>
      </div>
      {checkMsg && <small className="muted">{checkMsg}</small>}
      <p className="muted" style={{ fontSize: "0.88rem", margin: "0.3rem 0 0.5rem" }}>
        Mark every allergen each ingredient contains. Include sauces, marinades, oils and garnishes.
      </p>
      {value.ingredients.map((ing, i) => (
        <div className="ing-row" key={i}>
          <div>
            <input aria-label={`Ingredient ${i + 1} name`} placeholder="Ingredient" value={ing.name} onChange={(e) => setIng(i, { name: e.target.value })} />
            <input aria-label={`Ingredient ${i + 1} notes`} placeholder="Notes (optional)" value={ing.notes} onChange={(e) => setIng(i, { notes: e.target.value })} style={{ marginTop: "0.3rem", fontSize: "0.88rem" }} />
          </div>
          <CodeToggles label={`Allergens in ${ing.name || `ingredient ${i + 1}`}`} value={ing.allergen_codes} onChange={(c) => setIng(i, { allergen_codes: c })} />
          <button type="button" className="small danger" aria-label={`Remove ingredient ${i + 1}`} onClick={() => onChange({ ...value, ingredients: value.ingredients.filter((_, j) => j !== i) })}>
            Remove
          </button>
        </div>
      ))}
      <button type="button" className="small" style={{ marginTop: "0.5rem" }} onClick={() => onChange({ ...value, ingredients: [...value.ingredients, { name: "", notes: "", allergen_codes: [] }] })}>
        + Add ingredient
      </button>

      <h3 style={{ marginTop: "1.2rem" }}>Other allergens in the dish</h3>
      <p className="muted" style={{ fontSize: "0.88rem" }}>For allergens not tied to a listed ingredient (e.g. from a shared sauce base).</p>
      <CodeToggles label="Dish-level allergens" value={value.dish_allergen_codes} onChange={(c) => onChange({ ...value, dish_allergen_codes: c })} />

      <h3 style={{ marginTop: "1.2rem" }}>Cross-contact</h3>
      <p className="muted" style={{ fontSize: "0.88rem" }}>Where could an allergen get onto this dish? Record the cause and whether staff have checked it.</p>
      {value.cross_contacts.map((c, i) => (
        <div className="cc-row" key={i}>
          <select aria-label="Cross-contact allergen" value={c.allergen_code} onChange={(e) => setCC(i, { allergen_code: e.target.value })}
            aria-invalid={!c.allergen_code && Boolean(c.description.trim() || c.ingredient || c.kind !== "other")}
            className={!c.allergen_code && (c.description.trim() || c.ingredient || c.kind !== "other") ? "invalid" : undefined}>
            <option value="">Allergen…</option>
            {allergens.map((a) => <option key={a.code} value={a.code}>{a.name}</option>)}
          </select>
          <select aria-label="Cross-contact cause" value={c.kind} onChange={(e) => setCC(i, { kind: e.target.value as CrossContactKind })}>
            {Object.entries(CC_KINDS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
          </select>
          <select aria-label="Cross-contact level" value={c.level} onChange={(e) => setCC(i, { level: e.target.value as CrossContactLevel })}>
            <option value="possible">Possible</option>
            <option value="known">Known</option>
          </select>
          <select aria-label="Cross-contact status" value={c.status} onChange={(e) => setCC(i, { status: e.target.value as CrossContactStatus })}>
            {Object.entries(CC_STATUS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
          </select>
          <select aria-label="Cross-contact ingredient" value={c.ingredient ?? ""} onChange={(e) => setCC(i, { ingredient: e.target.value })}>
            <option value="">Whole dish</option>
            {value.ingredients.filter((x) => x.name.trim()).map((x) => <option key={x.name} value={x.name.trim()}>{x.name.trim()}</option>)}
          </select>
          <input aria-label="Cross-contact description" placeholder="Details, e.g. fryer also used for satay" value={c.description}
            onChange={(e) => setCC(i, { description: e.target.value })} />
          <button type="button" className="small danger" onClick={() => onChange({ ...value, cross_contacts: value.cross_contacts.filter((_, j) => j !== i) })}>Remove</button>
        </div>
      ))}
      <button type="button" className="small" onClick={() => onChange({ ...value, cross_contacts: [...value.cross_contacts, { allergen_code: "", level: "possible", description: "", kind: "other", status: "verified", ingredient: "" }] })}>
        + Add cross-contact
      </button>
      <label className="check" style={{ marginTop: "0.6rem" }}>
        <input type="checkbox" checked={value.cross_contact_reviewed} onChange={(e) => onChange({ ...value, cross_contact_reviewed: e.target.checked })} />
        Cross-contact has been reviewed for this dish (no records then means none was found)
      </label>

      {showNote && (
        <div style={{ marginTop: "1.2rem" }}>
          <Field label="What changed?">
            <input value={value.change_note} onChange={(e) => onChange({ ...value, change_note: e.target.value })} placeholder="e.g. New supplier for the curry paste" />
          </Field>
        </div>
      )}
      {showNote && (
        <Field label="Takes effect" hint="Leave empty to apply now. A scheduled change applies from that moment; checks before then use the current recipe.">
          <input type="datetime-local" value={value.effective_from ? value.effective_from.slice(0, 16) : ""}
            onChange={(e) => onChange({ ...value, effective_from: e.target.value ? new Date(e.target.value).toISOString() : null })} />
        </Field>
      )}
      {canVerify && (
        <label className="check" style={{ marginTop: "0.5rem" }}>
          <input type="checkbox" checked={value.mark_verified} onChange={(e) => onChange({ ...value, mark_verified: e.target.checked })} />
          I confirm these records are accurate (mark as verified)
        </label>
      )}

      <section className="card-subtle" style={{ marginTop: "1rem", padding: "0.85rem" }}>
        <strong>AI Recipe Assistant (Suggestions only)</strong>
        <p className="muted" style={{ margin: "0.25rem 0 0.5rem", fontSize: "0.86rem" }}>
          Paste raw recipe text to get suggested ingredient names and allergens. Nothing is saved until you accept and save.
        </p>
        <div className="row" style={{ gap: "0.5rem" }}>
          <input
            value={pasteText}
            onChange={(e) => setPasteText(e.target.value)}
            placeholder="e.g. Flour, butter, milk, choc chips, soy lecithin, almond powder"
            style={{ flex: 1 }}
          />
          <button type="button" className="small" onClick={runAiAssist} disabled={aiBusy || !pasteText.trim()}>
            {aiBusy ? "Checking..." : "Get AI Suggestions"}
          </button>
        </div>
        {aiSuggestions.length > 0 && (
          <div className="stack-sm" style={{ marginTop: "0.6rem" }}>
            <small className="muted">Source: {aiSource === "openrouter" ? "OpenRouter AI (unverified)" : "Built-in engine"}</small>
            {aiSuggestions.map((it, idx) => (
              <div key={idx} className="spread" style={{ gap: "0.5rem", padding: "0.4rem 0", borderBottom: "1px solid var(--ag-border)" }}>
                <div>
                  <strong>{it.standardized_name}</strong>
                  {it.candidate_allergens.length > 0 && <small className="muted"> · {it.candidate_allergens.join(", ")}</small>}
                </div>
                <div className="row" style={{ gap: "0.35rem" }}>
                  <button type="button" className="small primary" onClick={() => acceptAiItem(it)}>Accept</button>
                  <button type="button" className="small" onClick={() => setAiSuggestions((p) => p.filter((_, j) => j !== idx))}>Reject</button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
