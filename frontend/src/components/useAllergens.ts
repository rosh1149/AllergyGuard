import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { Allergen } from "../api/types";

let cache: Promise<Allergen[]> | null = null;

/** The 14 standard allergens (cached for the session). */
export function useAllergens(): { allergens: Allergen[]; byCode: Record<string, Allergen> } {
  const [allergens, setAllergens] = useState<Allergen[]>([]);
  useEffect(() => {
    cache ??= api<Allergen[]>("/allergens").catch((e) => {
      cache = null;
      throw e;
    });
    let alive = true;
    cache.then((a) => alive && setAllergens(a)).catch(() => {});
    return () => {
      alive = false;
    };
  }, []);
  const byCode = Object.fromEntries(allergens.map((a) => [a.code, a]));
  return { allergens, byCode };
}

const KNOWN_LABELS: Record<string, string> = {
  milk: "Milk",
  eggs: "Eggs",
  fish: "Fish",
  crustaceans: "Crustaceans",
  tree_nuts: "Tree Nuts",
  peanuts: "Peanuts",
  wheat: "Wheat",
  gluten: "Gluten",
  soybeans: "Soybeans",
  sesame_seeds: "Sesame",
  celery: "Celery",
  mustard: "Mustard",
  lupin: "Lupin",
  molluscs: "Molluscs",
  sulphites: "Sulphites",
};

/** Format an allergen code (e.g. "tree_nuts" or "custom:mango") into a readable label. */
export function formatAllergenName(codeOrName: string, byCode?: Record<string, Allergen>): string {
  const raw = (codeOrName || "").trim();
  if (!raw) return "";
  if (raw.startsWith("custom:")) {
    const tail = raw.slice("custom:".length).trim();
    return tail.replace(/\b\w/g, (c) => c.toUpperCase());
  }
  const hit = byCode?.[raw];
  if (hit?.name) return hit.name;
  if (KNOWN_LABELS[raw]) return KNOWN_LABELS[raw];
  return raw.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}
