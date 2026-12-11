import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { useSync } from "../api/sync";
import { useI18n } from "../i18n/I18nContext";

interface Prefs {
  in_app_enabled: boolean;
  menu_updates_enabled: boolean;
  report_updates_enabled: boolean;
  moderation_alerts_enabled: boolean;
  followed_only: boolean;
}

export function NotificationBell() {
  const { unreadCount, notifications, markRead, markAllRead, wsStatus } = useSync();
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const [showPrefs, setShowPrefs] = useState(false);
  const [prefs, setPrefs] = useState<Prefs | null>(null);
  const ref = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();

  useEffect(() => {
    if (!open) return;
    const onDoc = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onDoc);
    return () => document.removeEventListener("mousedown", onDoc);
  }, [open]);

  async function togglePrefs() {
    if (!showPrefs && !prefs) {
      try {
        const p = await api<Prefs>("/community/notifications/preferences");
        setPrefs(p);
      } catch {
        // Ignore
      }
    }
    setShowPrefs((s) => !s);
  }

  async function savePref(key: keyof Prefs, val: boolean) {
    if (!prefs) return;
    const next = { ...prefs, [key]: val };
    setPrefs(next);
    await api("/community/notifications/preferences", { method: "PUT", json: next });
  }

  return (
    <div className="user-menu-wrap" ref={ref} style={{ position: "relative" }}>
      <button
        type="button"
        className="user-pill"
        aria-label={`Notifications (${unreadCount} unread)`}
        onClick={() => setOpen((o) => !o)}
        style={{ gap: "0.35rem" }}
      >
        <span aria-hidden="true">🔔</span>
        {unreadCount > 0 && (
          <span className="badge o-PRESENT" style={{ fontSize: "0.75rem", padding: "0.1rem 0.4rem" }}>
            {unreadCount}
          </span>
        )}
        <span
          title={`Real-time sync: ${wsStatus}`}
          style={{
            width: 8,
            height: 8,
            borderRadius: "50%",
            background: wsStatus === "connected" ? "#15803d" : wsStatus === "reconnecting" ? "#b45309" : "#9ca3af",
            display: "inline-block",
          }}
        />
      </button>

      {open && (
        <div
          className="user-dropdown"
          style={{ width: "min(340px, calc(100vw - 1.5rem))", maxHeight: "75vh", overflowY: "auto", padding: "0.75rem", right: 0 }}
        >
          <div className="spread" style={{ marginBottom: "0.5rem" }}>
            <strong>{t("notificationsTitle")}</strong>
            <div style={{ display: "flex", gap: "0.4rem" }}>
              <button type="button" className="btn btn-sm" onClick={togglePrefs}>
                {showPrefs ? "List" : "Prefs"}
              </button>
              {unreadCount > 0 && (
                <button type="button" className="btn btn-sm" onClick={() => markAllRead()}>
                  {t("markAllRead")}
                </button>
              )}
            </div>
          </div>

          {showPrefs && prefs ? (
            <div style={{ display: "grid", gap: "0.4rem", fontSize: "0.875rem" }}>
              <label style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                <input
                  type="checkbox"
                  checked={prefs.in_app_enabled}
                  onChange={(e) => savePref("in_app_enabled", e.target.checked)}
                />
                In-app notifications
              </label>
              <label style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                <input
                  type="checkbox"
                  checked={prefs.menu_updates_enabled}
                  onChange={(e) => savePref("menu_updates_enabled", e.target.checked)}
                />
                Followed dish &amp; menu updates
              </label>
              <label style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                <input
                  type="checkbox"
                  checked={prefs.report_updates_enabled}
                  onChange={(e) => savePref("report_updates_enabled", e.target.checked)}
                />
                Report &amp; response updates
              </label>
              <label style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                <input
                  type="checkbox"
                  checked={prefs.moderation_alerts_enabled}
                  onChange={(e) => savePref("moderation_alerts_enabled", e.target.checked)}
                />
                Moderation alerts
              </label>
            </div>
          ) : notifications.length === 0 ? (
            <p className="muted" style={{ margin: "0.5rem 0" }}>No notifications yet.</p>
          ) : (
            <ul className="plain" style={{ display: "grid", gap: "0.5rem" }}>
              {notifications.map((n) => (
                <li
                  key={n.id}
                  style={{
                    padding: "0.5rem",
                    borderRadius: "8px",
                    background: n.is_read ? "transparent" : "rgba(15, 118, 110, 0.08)",
                    cursor: "pointer",
                  }}
                  onClick={async () => {
                    if (!n.is_read) await markRead(n.id);
                    setOpen(false);
                    if (n.link_url) navigate(n.link_url);
                  }}
                >
                  <div style={{ fontWeight: n.is_read ? 500 : 700, fontSize: "0.875rem" }}>{n.title}</div>
                  <div className="muted" style={{ fontSize: "0.8rem" }}>{n.message}</div>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
