import { useCallback, useState } from "react";

export interface Coords {
  latitude: number;
  longitude: number;
  accuracy: number | null; // metres
}

export type LocationStatus = "idle" | "asking" | "ok" | "denied" | "unavailable" | "error";

/** The device's position, asked for only when the user presses a button.
 * It is kept in memory for this page only: never saved to the browser or the server by this hook. */
export function useDeviceLocation() {
  const [status, setStatus] = useState<LocationStatus>("idle");
  const [coords, setCoords] = useState<Coords | null>(null);

  const request = useCallback((): Promise<Coords | null> => {
    if (typeof navigator === "undefined" || !navigator.geolocation) {
      setStatus("unavailable");
      return Promise.resolve(null);
    }
    setStatus("asking");
    return new Promise((resolve) => {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          const c = { latitude: pos.coords.latitude, longitude: pos.coords.longitude, accuracy: Number.isFinite(pos.coords.accuracy) ? pos.coords.accuracy : null };
          setCoords(c);
          setStatus("ok");
          resolve(c);
        },
        (err) => {
          setCoords(null);
          setStatus(err.code === err.PERMISSION_DENIED ? "denied" : err.code === err.POSITION_UNAVAILABLE ? "unavailable" : "error");
          resolve(null);
        },
        { enableHighAccuracy: false, timeout: 12000, maximumAge: 60000 },
      );
    });
  }, []);

  const clear = useCallback(() => {
    setCoords(null);
    setStatus("idle");
  }, []);

  return { status, coords, request, clear };
}

export const LOCATION_MESSAGES: Record<Exclude<LocationStatus, "idle" | "asking" | "ok">, string> = {
  denied: "Location is turned off for this site, so results are not sorted by distance. You can search by name instead, or allow location in your browser's site settings.",
  unavailable: "Your device could not work out its location. You can search by name instead.",
  error: "Finding your location took too long. Try again, or search by name.",
};

export function formatKm(km: number | null | undefined): string {
  if (km == null) return "";
  if (km < 1) return `${Math.max(10, Math.round((km * 1000) / 10) * 10)} m away`;
  return `${km < 10 ? km.toFixed(1) : Math.round(km)} km away`;
}
