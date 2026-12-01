import { useMemo, useState } from "react";
import { SearchIcon } from "./Icons";
import { useAllergens } from "./useAllergens";

export interface AllergySelection {
  allergen_codes: string[];
  custom_allergies: string[];
}

export function AllergenPicker({
  value,
  onChange,
}: {
  value: AllergySelection;
  onChange: (v: AllergySelection) => void;
}) {
  const { allergens } = useAllergens();
  const [custom, setCustom] = useState("");
  const [filter, setFilter] = useState("");

  const filtered = useMemo(() => {
    const q = filter.trim().toLowerCase();
    if (!q) return allergens;
    return allergens.filter(
      (a) => a.name.toLowerCase().includes(q) || a.description.toLowerCase().includes(q),
    );
  }, [allergens, filter]);

  const toggle = (code: string) =>
    onChange({
      ...value,
      allergen_codes: value.allergen_codes.includes(code)
        ? value.allergen_codes.filter((c) => c !== code)
        : [...value.allergen_codes, code],
    });

  const addCustom = () => {
    const term = custom.trim().toLowerCase();
    if (term && !value.custom_allergies.includes(term)) {
      onChange({ ...value, custom_allergies: [...value.custom_allergies, term] });
    }
    setCustom("");
  };

  const totalSelected = value.allergen_codes.length + value.custom_allergies.length;

  return (
    <div className="stack-sm">
      <div className="spread" style={{ gap: "0.75rem" }}>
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
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Filter common allergens…"
            aria-label="Filter common allergens"
            style={{ paddingLeft: "2.25rem" }}
          />
        </div>
        {totalSelected > 0 && (
          <div className="row" style={{ gap: "0.5rem" }}>
            <span className="chip primary">{totalSelected} selected</span>
            <button
              type="button"
              className="small"
              onClick={() => onChange({ allergen_codes: [], custom_allergies: [] })}
            >
              Clear all
            </button>
          </div>
        )}
      </div>

      <div className="checkgrid" role="group" aria-label="Common allergens">
        {filtered.map((a) => (
          <label key={a.code} className="check" title={a.description}>
            <input
              type="checkbox"
              checked={value.allergen_codes.includes(a.code)}
              onChange={() => toggle(a.code)}
            />
            <span>{a.name}</span>
          </label>
        ))}
      </div>

      {filtered.length === 0 && (
        <p className="muted" style={{ fontSize: "0.92rem" }}>
          No common allergen matches “{filter}”. You can add it below as a custom allergy.
        </p>
      )}

      <div style={{ marginTop: "0.75rem", paddingTop: "0.75rem", borderTop: "1px solid var(--ag-border)" }}>
        <label htmlFor="ag-custom-allergy" style={{ display: "block", fontWeight: 600, fontSize: "0.94rem" }}>
          Other allergies or ingredients to avoid
        </label>
        <small className="muted" style={{ display: "block", marginBottom: "0.45rem" }}>
          Add specific foods not listed above (for example: kiwi, chickpea, or mustard).
        </small>
        <div className="row">
          <input
            id="ag-custom-allergy"
            value={custom}
            placeholder="e.g. kiwi"
            onChange={(e) => setCustom(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                addCustom();
              }
            }}
            style={{ flex: 1, minWidth: 180 }}
          />
          <button type="button" onClick={addCustom}>
            Add
          </button>
        </div>
        {value.custom_allergies.length > 0 && (
          <div className="chips" style={{ marginTop: "0.6rem" }}>
            {value.custom_allergies.map((t) => (
              <span className="chip primary" key={t}>
                <span>{t}</span>
                <button
                  type="button"
                  aria-label={`Remove ${t}`}
                  onClick={() =>
                    onChange({ ...value, custom_allergies: value.custom_allergies.filter((x) => x !== t) })
                  }
                >
                  ×
                </button>
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
