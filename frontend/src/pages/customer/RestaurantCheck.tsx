import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../../api/client";
import type { PublicMenuItem, PublicRestaurant, RestaurantAnalysis } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { SearchIcon } from "../../components/Icons";
import { PhotoPicker } from "../../components/PhotoPicker";
import { ResultView, StepsList } from "../../components/ResultView";
import { Alert, ErrorAlert, Field, Spinner } from "../../components/ui";
import { translateAllergenName, useI18n, type Locale } from "../../i18n/I18nContext";
import { CommunityMatches } from "../community/CommunityWorkflows";

type Mode = "registered" | "unregistered";
type Coords = { latitude: number; longitude: number };
type FavRest = { id: number; name: string };

const FAV_KEY = "allergyguard.favRestaurants";
function readFavs(): FavRest[] {
  try {
    const raw = localStorage.getItem(FAV_KEY);
    return raw ? (JSON.parse(raw) as FavRest[]) : [];
  } catch {
    return [];
  }
}

const SERVER_CARD_COPY: Record<Locale, { title: string; ask: string; note: string }> = {
  en: {
    title: "Food Allergy Card (for server / kitchen)",
    ask: "I have food allergies to the items below. Please check all ingredients, cooking oils, and shared utensils/fryers before preparing my meal:",
    note: "Note: Showing this card helps communication, but does not guarantee allergen-free preparation.",
  },
  mr: {
    title: "अन्न ॲलर्जी कार्ड (कर्मचाऱ्यांना दाखवण्यासाठी)",
    ask: "मला खालील पदार्थांची ॲलर्जी आहे. कृपया माझे जेवण बनवण्यापूर्वी सर्व घटक, तेल आणि भांडी/तळण्याचे तेल तपासा:",
    note: "टीप: हे कार्ड केवळ संवादासाठी आहे; ॲलर्जी-मुक्त तयारीची खात्री कर्मचाऱ्यांकडून घ्या.",
  },
  hi: {
    title: "खाद्य एलर्जी कार्ड (स्टाफ को दिखाने के लिए)",
    ask: "मुझे नीचे दिए गए पदार्थों से एलर्जी है। कृपया मेरा भोजन बनाने से पहले सभी सामग्री, तेल और साझा बर्तन/फ्रायर जांच लें:",
    note: "नोट: यह कार्ड केवल बातचीत में मदद के लिए है; सुरक्षित तैयारी की पुष्टि स्टाफ से करें।",
  },
};

export function RestaurantCheckPage() {
  const { user } = useAuth();
  const { t, locale } = useI18n();
  const [searchParams] = useSearchParams();
  const [cardLang, setCardLang] = useState<Locale>(locale);
  const [showCard, setShowCard] = useState(false);
  const [favs, setFavs] = useState<FavRest[]>(readFavs);
  const [mode, setMode] = useState<Mode>("registered");
  const [query, setQuery] = useState("");
  const [coords, setCoords] = useState<Coords | null>(null);
  const [radiusKm, setRadiusKm] = useState(25);
  const [locating, setLocating] = useState(false);
  const [restaurants, setRestaurants] = useState<PublicRestaurant[]>([]);
  const [restaurant, setRestaurant] = useState<PublicRestaurant | null>(null);
  const [branchId, setBranchId] = useState<number | null>(null);
  const [menu, setMenu] = useState<PublicMenuItem[]>([]);
  const [menuItemId, setMenuItemId] = useState<number | null>(null);
  const [dishName, setDishName] = useState(() => searchParams.get("dish") || "");
  const [photos, setPhotos] = useState<File[]>([]);
  const [unreg, setUnreg] = useState({ restaurant_name: "", location: "" });
  const [knownIngredients, setKnownIngredients] = useState("");
  const [staffNotes, setStaffNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [data, setData] = useState<RestaurantAnalysis | null>(null);

  useEffect(() => {
    if (mode !== "registered" || restaurant) return;
    const timer = setTimeout(() => {
      if (coords) {
        api<PublicRestaurant[]>("/public/restaurants/search", {
          method: "POST",
          json: { q: query, latitude: coords.latitude, longitude: coords.longitude, radius_km: radiusKm },
        })
          .then(setRestaurants)
          .catch(setError);
      } else {
        api<PublicRestaurant[]>(`/public/restaurants?q=${encodeURIComponent(query)}`)
          .then(setRestaurants)
          .catch(setError);
      }
    }, 250);
    return () => clearTimeout(timer);
  }, [query, coords, radiusKm, mode, restaurant]);

  useEffect(() => {
    setMenu([]);
    setMenuItemId(null);
    if (restaurant && branchId) {
      api<PublicMenuItem[]>(`/public/restaurants/${restaurant.id}/branches/${branchId}/menu`)
        .then(setMenu)
        .catch(setError);
    }
  }, [restaurant, branchId]);

  const useMyLocation = () => {
    if (!navigator.geolocation) {
      setError(new Error(t("locationUnsupportedError")));
      return;
    }
    setLocating(true);
    setError(null);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCoords({ latitude: pos.coords.latitude, longitude: pos.coords.longitude });
        setLocating(false);
      },
      () => {
        setLocating(false);
        setError(new Error(t("locationDeniedError")));
      },
      { enableHighAccuracy: false, timeout: 8000 },
    );
  };

  const chooseRestaurant = (r: PublicRestaurant) => {
    setRestaurant(r);
    setBranchId(r.branches.length === 1 ? r.branches[0].id : null);
    setData(null);
  };

  const run = async (overrideMenuItem?: number) => {
    const fd = new FormData();
    if (mode === "registered") {
      if (!restaurant || !branchId) {
        setError(new Error(t("chooseRestaurantBranchErr")));
        return;
      }
      fd.append("restaurant_id", String(restaurant.id));
      fd.append("branch_id", String(branchId));
      const item = overrideMenuItem ?? menuItemId;
      if (item) fd.append("menu_item_id", String(item));
    } else {
      fd.append("restaurant_name", unreg.restaurant_name.trim());
      fd.append("location", unreg.location.trim());
    }
    if (!overrideMenuItem && !menuItemId && !dishName.trim() && !photos.length) {
      setError(new Error(t("chooseDishErr")));
      return;
    }
    fd.append("dish_name", dishName.trim());
    if (knownIngredients.trim()) fd.append("known_ingredients", knownIngredients.trim());
    if (staffNotes.trim()) fd.append("staff_notes", staffNotes.trim());
    if (!overrideMenuItem) photos.forEach((p) => fd.append("images", p));
    setBusy(true);
    setError(null);
    setData(null);
    try {
      setData(await api<RestaurantAnalysis>("/analyze/restaurant", { method: "POST", body: fd }));
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    run();
  };

  const branch = restaurant?.branches.find((b) => b.id === branchId);
  const profileAllergies = [
    ...(user?.allergy_profile?.allergens.map((a) => translateAllergenName(a.code, t, a.name)) ?? []),
    ...(user?.allergy_profile?.custom_allergies ?? []),
  ];

  const toggleFav = (r: PublicRestaurant) => {
    const exists = favs.some((f) => f.id === r.id);
    const next = exists ? favs.filter((f) => f.id !== r.id) : [{ id: r.id, name: r.name }, ...favs].slice(0, 6);
    setFavs(next);
    try {
      localStorage.setItem(FAV_KEY, JSON.stringify(next));
    } catch {
      // Ignore storage unavailable
    }
  };

  return (
    <div className="page narrow stack">
      <div className="spread" style={{ alignItems: "flex-start", gap: "0.75rem", flexWrap: "wrap" }}>
        <div>
          <h1>{t("restaurantTitle")}</h1>
          <p className="muted" style={{ margin: 0 }}>
            Check dishes against your allergies before ordering.
          </p>
        </div>
        {profileAllergies.length > 0 && (
          <button type="button" className="small" onClick={() => setShowCard((s) => !s)} aria-expanded={showCard}>
            {showCard ? t("hideAllergyCard") : t("showAllergyCard")}
          </button>
        )}
      </div>

      {/* Active Customer Allergens Strip (RF-05) */}
      <section className="card-subtle spread" style={{ padding: "0.65rem 0.9rem", gap: "0.6rem", flexWrap: "wrap" }} aria-label="Active allergy profile">
        <div className="chips" style={{ alignItems: "center" }}>
          <strong style={{ fontSize: "0.88rem" }}>{t("checkingForLabel")}</strong>
          {profileAllergies.length > 0 ? (
            profileAllergies.map((name) => (
              <span key={name} className="chip primary" style={{ fontSize: "0.82rem" }}>{name}</span>
            ))
          ) : (
            <span className="muted" style={{ fontSize: "0.88rem" }}>{t("noAllergiesSet")}</span>
          )}
        </div>
        <Link to="/profile" style={{ fontSize: "0.86rem", fontWeight: 600 }}>
          {t("editAllergiesBtn")}
        </Link>
      </section>

      {/* Inline Server Communication Card */}
      {profileAllergies.length > 0 && showCard && (
        <section className="card stack-sm" aria-label="Server allergy card">
          <div className="spread">
            <strong>{SERVER_CARD_COPY[cardLang].title}</strong>
            <div className="chips">
              {(["en", "mr", "hi"] as const).map((l) => (
                <button key={l} type="button" className={`small${cardLang === l ? " primary" : ""}`} onClick={() => setCardLang(l)}>
                  {l === "en" ? "EN" : l === "mr" ? "मराठी" : "हिन्दी"}
                </button>
              ))}
            </div>
          </div>
          <p style={{ margin: 0 }}>{SERVER_CARD_COPY[cardLang].ask}</p>
          <div className="chips">
            {profileAllergies.map((name) => (
              <span key={name} className="badge o-PRESENT">{name}</span>
            ))}
          </div>
          <small className="muted">{SERVER_CARD_COPY[cardLang].note}</small>
        </section>
      )}

      <div>
        <div className="tabs" role="tablist">
          <button
            type="button"
            role="tab"
            aria-selected={mode === "registered"}
            onClick={() => {
              setMode("registered");
              setData(null);
            }}
          >
            {t("tabFindRestaurant")}
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === "unregistered"}
            onClick={() => {
              setMode("unregistered");
              setData(null);
            }}
          >
            {t("checkAnyDish")}
          </button>
        </div>

        <form className="card" onSubmit={submit}>
          {mode === "registered" ? (
            restaurant ? (
              <>
                <div className="spread" style={{ marginBottom: "1rem", paddingBottom: "0.75rem", borderBottom: "1px solid var(--ag-border)" }}>
                  <div>
                    <strong style={{ fontSize: "1.08rem" }}>{restaurant.name}</strong>
                    {restaurant.cuisine && <span className="muted"> · {restaurant.cuisine}</span>}
                  </div>
                  <button
                    type="button"
                    className="small"
                    onClick={() => {
                      setRestaurant(null);
                      setData(null);
                    }}
                  >
                    {t("change")}
                  </button>
                </div>
                {restaurant.branches.length > 1 && (
                  <Field label={t("branchLabel")} required>
                    <select required value={branchId ?? ""} onChange={(e) => setBranchId(Number(e.target.value) || null)}>
                      <option value="">{t("chooseBranch")}</option>
                      {restaurant.branches.map((b) => (
                        <option key={b.id} value={b.id}>
                          {b.name}
                          {b.city ? ` — ${b.city}` : ""}
                          {b.distance_km != null ? ` (${b.distance_km} km)` : ""}
                        </option>
                      ))}
                    </select>
                  </Field>
                )}
                {branch && menu.length > 0 && (
                  <Field label={t("dishFromMenuLabel")} hint={t("dishFromMenuHint")}>
                    <select value={menuItemId ?? ""} onChange={(e) => setMenuItemId(Number(e.target.value) || null)}>
                      <option value="">{t("notSureNotListed")}</option>
                      {menu.map((m) => (
                        <option key={m.id} value={m.id}>
                          {m.category ? `${m.category}: ` : ""}
                          {m.name}
                        </option>
                      ))}
                    </select>
                  </Field>
                )}
              </>
            ) : (
              <>
                <Field label={t("searchRestaurantsLabel")}>
                  <div style={{ position: "relative" }}>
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
                      placeholder={t("searchRestaurantsPlaceholder")}
                      style={{ paddingLeft: "2.25rem" }}
                    />
                  </div>
                </Field>
                <div className="location-bar">
                  {!coords ? (
                    <button type="button" className="small" onClick={useMyLocation} disabled={locating}>
                      {locating ? t("locatingBtn") : t("useMyLocationBtn")}
                    </button>
                  ) : (
                    <>
                      <span className="badge ok">Location active ({radiusKm} km)</span>
                      <select
                        aria-label={t("radiusLabel")}
                        value={radiusKm}
                        onChange={(e) => setRadiusKm(Number(e.target.value))}
                        style={{ width: "auto", minHeight: 38 }}
                      >
                        {[5, 10, 25, 50].map((km) => (
                          <option key={km} value={km}>{km} km</option>
                        ))}
                      </select>
                      <button type="button" className="small" onClick={() => setCoords(null)}>
                        {t("clearLocationBtn")}
                      </button>
                    </>
                  )}
                  <small className="muted" style={{ flexBasis: "100%" }}>
                    Privacy: Location is used in memory only to rank nearby restaurants and is never stored or logged.
                  </small>
                </div>
                {favs.length > 0 && (
                  <div className="chips" style={{ marginBottom: "0.75rem" }}>
                    <small className="muted" style={{ alignSelf: "center" }}>Pinned:</small>
                    {favs.map((f) => {
                      const match = restaurants.find((r) => r.id === f.id);
                      return match ? (
                        <button key={f.id} type="button" className="small" onClick={() => chooseRestaurant(match)}>
                          ★ {f.name}
                        </button>
                      ) : null;
                    })}
                  </div>
                )}
                <ul className="plain">
                  {restaurants.map((r) => {
                    const isFav = favs.some((f) => f.id === r.id);
                    return (
                      <li key={r.id} className="spread">
                        <span>
                          <strong>{r.name}</strong>
                          <small className="muted">
                            {" "}
                            {r.cuisine} · {r.branches.map((b) => `${b.city || b.name}${b.distance_km != null ? ` (${b.distance_km} km)` : ""}`).join(", ")}
                          </small>
                        </span>
                        <div className="row" style={{ gap: "0.35rem" }}>
                          <button
                            type="button"
                            className="small"
                            aria-label={isFav ? `Unpin ${r.name}` : `Pin ${r.name}`}
                            aria-pressed={isFav}
                            onClick={() => toggleFav(r)}
                          >
                            {isFav ? "★" : "☆"}
                          </button>
                          <button type="button" className="small" onClick={() => chooseRestaurant(r)}>
                            {t("viewMenu")}
                          </button>
                        </div>
                      </li>
                    );
                  })}
                  {restaurants.length === 0 && (
                    <li className="muted">
                      {t("noRestaurantsFound")}{" "}
                      <button type="button" className="link" onClick={() => setMode("unregistered")}>
                        {t("checkAnyDish")}
                      </button>
                    </li>
                  )}
                </ul>
              </>
            )
          ) : (
            <>
              <Alert kind="info">{t("unlistedInfoAlert")}</Alert>
            </>
          )}

          {(mode === "unregistered" || (restaurant && branchId && !menuItemId)) && (
            <>
              <Field label={t("dishNameLabel")} required={mode === "unregistered" && photos.length === 0}>
                <input
                  value={dishName}
                  onChange={(e) => setDishName(e.target.value)}
                  placeholder={t("dishNamePlaceholder")}
                  required={mode === "unregistered" && photos.length === 0}
                />
              </Field>
              {mode === "unregistered" && (
                <details style={{ marginBottom: "0.75rem" }}>
                  <summary style={{ cursor: "pointer", fontWeight: 600, fontSize: "0.92rem" }}>
                    Optional: Restaurant name, location, menu description &amp; staff notes
                  </summary>
                  <div className="stack-sm" style={{ marginTop: "0.65rem" }}>
                    <div className="grid-2">
                      <Field label="Restaurant name (optional)">
                        <input
                          value={unreg.restaurant_name}
                          onChange={(e) => setUnreg({ ...unreg, restaurant_name: e.target.value })}
                          placeholder="e.g. Spice Garden"
                        />
                      </Field>
                      <Field label={t("locationOptionalLabel")}>
                        <input value={unreg.location} onChange={(e) => setUnreg({ ...unreg, location: e.target.value })} />
                      </Field>
                    </div>
                    <Field label="Menu description or known ingredients (optional)">
                      <textarea
                        rows={2}
                        value={knownIngredients}
                        onChange={(e) => setKnownIngredients(e.target.value)}
                        placeholder="e.g. Cashew gravy, cream, butter, paneer"
                      />
                    </Field>
                    <Field label="Staff-provided allergen / cross-contact info (optional)">
                      <input
                        value={staffNotes}
                        onChange={(e) => setStaffNotes(e.target.value)}
                        placeholder="e.g. Uses shared fryer or nut-based paste"
                      />
                    </Field>
                  </div>
                </details>
              )}
              <Field label={t("dishPhotoLabel")}>
                <PhotoPicker files={photos} onChange={setPhotos} />
              </Field>
            </>
          )}

          {(mode === "unregistered" || restaurant) && (
            <button className="primary block" disabled={busy}>
              {busy ? t("checkingDishBtn") : t("checkDishBtn")}
            </button>
          )}
        </form>
      </div>

      {busy && <Spinner label={t("checkingRestaurantBusy")} />}
      <ErrorAlert error={error} />

      {data && (
        <div className="stack">
          {data.dish && (
            <div className="card">
              <div className="spread">
                <div>
                  <strong>{data.dish.name}</strong>
                  <span className="muted">
                    {" "}
                    · {data.restaurant.name}
                    {data.restaurant.branch_name && ` (${data.restaurant.branch_name})`}
                  </span>
                  <div>
                    <small className="muted">
                      v{data.dish.recipe_version} ·{" "}
                      {data.dish.verification_status === "verified"
                        ? t("verifiedByRestaurant")
                        : t("notVerifiedByRestaurant")}
                    </small>
                  </div>
                </div>
                <span className={`badge ${data.dish.confident ? "ok" : "o-UNKNOWN"}`}>
                  {data.dish.confident ? t("dishConfirmed") : t("dishNotConfirmed")}
                </span>
              </div>
            </div>
          )}

          {data.candidates.length > 0 && (data.needs_confirmation || !data.dish || !data.dish.confident) && (
            <Alert kind="warn" title={t("candidatesTitle")}>
              {t("candidatesDesc")}
              <div className="row" style={{ marginTop: "0.55rem" }}>
                {data.candidates.map((c) => (
                  <button
                    key={c.menu_item_id}
                    type="button"
                    className="small"
                    onClick={() => {
                      setMenuItemId(c.menu_item_id);
                      run(c.menu_item_id);
                    }}
                  >
                    {c.name}
                  </button>
                ))}
              </div>
            </Alert>
          )}

          <ResultView
            result={data.result}
            kind="restaurant"
            hideCommunityShare={Boolean(data.can_submit_feedback && data.dish)}
          />

          <CommunityMatches
            restaurantId={restaurant?.id}
            dishName={data.dish?.name || dishName}
          />

          {data.questions_for_staff.length > 0 && (() => {
            const dishLabel = data.dish?.name || dishName || "this dish";
            const bakedRe = /\b(croissant|bread|brioche|baguette|bun|roll|cake|pastry|muffin|biscuit|cookie|tart|pie|naan|roti|paratha|kulcha|pasta|noodle)\b/i;
            const coreIngRe = /\b(butter|milk|cream|wheat|flour|ghee|egg|eggs)\b/i;
            const presentStruct: string[] = [];
            const presentMod: string[] = [];
            const ccList: string[] = [];
            const unkList: string[] = [];
            for (const a of data.result.your_allergens) {
              const nm = translateAllergenName(a.code, t, a.name);
              if (a.outcome === "PRESENT") {
                const isStruct = bakedRe.test(dishLabel) && a.evidence.some((e) => coreIngRe.test(e.ingredient || ""));
                (isStruct ? presentStruct : presentMod).push(nm);
              } else if (a.outcome === "POSSIBLE_CROSS_CONTACT") {
                ccList.push(nm);
              } else if (a.outcome === "UNKNOWN") {
                unkList.push(nm);
              }
            }
            const locQs: string[] = [];
            if (presentStruct.length) locQs.push(t("staffQStructural", { dish: dishLabel, names: presentStruct.join(", ") }));
            if (presentMod.length) locQs.push(t("staffQModifiable", { dish: dishLabel, names: presentMod.join(", ") }));
            if (ccList.length) locQs.push(t("staffQCrossContact", { dish: dishLabel, names: ccList.join(", ") }));
            if (unkList.length) locQs.push(t("staffQUncertain", { names: unkList.join(", ") }));
            locQs.push(data.restaurant.registered ? t("staffQRegisteredConfirm") : t("staffQUnregisteredConfirm"));
            return (
              <section className="card">
                <h3>{t("askStaffTitle")}</h3>
                <ul className="plain checklist">
                  {locQs.slice(0, 5).map((q, i) => (
                    <li key={i}>{q}</li>
                  ))}
                </ul>
              </section>
            );
          })()}

          {data.public_recipe_sources.length > 0 && (
            <details>
              <summary>{t("publicRecipesSummary")}</summary>
              <ul>
                {data.public_recipe_sources.map((s) => (
                  <li key={s.url}>
                    <a href={s.url} target="_blank" rel="noreferrer">
                      {s.title}
                    </a>
                  </li>
                ))}
              </ul>
            </details>
          )}

          {data.can_submit_feedback && data.dish && (
            <section className="card-subtle" style={{ padding: "0.9rem", display: "flex", gap: "0.65rem", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between" }}>
              <div>
                <strong>{t("helpImproveDish")}</strong>
                <div className="muted" style={{ fontSize: "0.88rem" }}>
                  {t("helpImproveDishDesc")}
                </div>
              </div>
              <div className="row" style={{ gap: "0.5rem" }}>
                <Link
                  className="btn btn-sm btn-primary"
                  to={`/community/restaurant-feedback?restaurantId=${restaurant?.id ?? ""}&dishId=${data.dish.menu_item_id}&dishName=${encodeURIComponent(data.dish.name)}`}
                >
                  {t("sendRestaurantFeedback")}
                </Link>
                <Link
                  className="btn btn-sm"
                  to={`/community/share?sourceKind=restaurant&restaurantId=${restaurant?.id ?? ""}&dishName=${encodeURIComponent(data.dish.name)}&evidenceSource=menu`}
                >
                  {t("shareCommunityBtn")}
                </Link>
              </div>
            </section>
          )}

          <StepsList steps={data.steps} />
        </div>
      )}
    </div>
  );
}
