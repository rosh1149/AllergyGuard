import { useEffect, useState } from "react";

export interface IngredientImageMeta {
  id: number | null;
  normalized_name: string;
  display_name: string;
  image_url: string;
  fallback_url: string;
  fallback_category: string;
  provider: string;
  license_name: string;
  attribution: string;
  is_fallback: boolean;
}

const memCache = new Map<string, IngredientImageMeta>();
const inflight = new Map<string, Promise<IngredientImageMeta | null>>();

async function fetchImageMeta(name: string): Promise<IngredientImageMeta | null> {
  const key = name.trim().toLowerCase();
  if (!key) return null;
  const cached = memCache.get(key);
  if (cached && !cached.is_fallback) return cached;

  const existing = inflight.get(key);
  if (existing) return existing;

  const p = fetch(`/api/ingredient-images/lookup?name=${encodeURIComponent(key)}`)
    .then(async (r) => {
      if (!r.ok) return null;
      const data = (await r.json()) as IngredientImageMeta;
      memCache.set(key, data);
      return data;
    })
    .catch(() => null)
    .finally(() => {
      inflight.delete(key);
    });
  inflight.set(key, p);
  return p;
}

const SIZES = {
  sm: 24,
  md: 36,
  lg: 64,
};

export function IngredientImage({
  name,
  imageUrl,
  fallbackCategory = "custom",
  size = "sm",
  showAttribution = false,
}: {
  name: string;
  imageUrl?: string;
  fallbackCategory?: string;
  size?: "sm" | "md" | "lg";
  showAttribution?: boolean;
}) {
  const key = name.trim().toLowerCase();
  const [meta, setMeta] = useState<IngredientImageMeta | null>(() => memCache.get(key) ?? null);
  const [errored, setErrored] = useState(false);

  useEffect(() => {
    setErrored(false);
    if (!key || imageUrl) return;
    let active = true;
    let retryTimer: number | undefined;

    fetchImageMeta(key).then((m) => {
      if (!active || !m) return;
      setMeta(m);
      if (m.is_fallback) {
        retryTimer = window.setTimeout(() => {
          memCache.delete(key);
          fetchImageMeta(key).then((updated) => {
            if (active && updated) setMeta(updated);
          });
        }, 3500);
      }
    });

    return () => {
      active = false;
      if (retryTimer) window.clearTimeout(retryTimer);
    };
  }, [key, imageUrl]);

  const px = SIZES[size];
  const fallbackSrc = `/api/ingredient-images/fallback/${encodeURIComponent(meta?.fallback_category || fallbackCategory)}?label=${encodeURIComponent(name)}`;
  const src = errored ? fallbackSrc : imageUrl || meta?.image_url || fallbackSrc;

  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
      <img
        src={src}
        alt={`${name} ingredient illustration`}
        title={meta?.attribution || `${name} illustration`}
        width={px}
        height={px}
        loading="lazy"
        onError={() => setErrored(true)}
        style={{
          width: px,
          height: px,
          borderRadius: size === "sm" ? 6 : 10,
          objectFit: "cover",
          flexShrink: 0,
          background: "#f8fafc",
        }}
      />
      {showAttribution && meta && !meta.is_fallback && meta.license_name && (
        <small className="muted" style={{ fontSize: "0.75rem" }}>
          {meta.provider} · {meta.license_name}
        </small>
      )}
    </span>
  );
}
