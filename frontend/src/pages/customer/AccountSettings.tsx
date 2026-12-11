import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { api, setToken } from "../../api/client";
import type { User } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { Alert, ErrorAlert, Field, Spinner } from "../../components/ui";
import { useI18n } from "../../i18n/I18nContext";

interface NotificationPrefs {
  in_app_enabled: boolean;
  menu_updates_enabled: boolean;
  report_updates_enabled: boolean;
  moderation_alerts_enabled: boolean;
  followed_only: boolean;
}

export function AccountSettingsPage() {
  const { user, refresh, logout } = useAuth();
  const { t } = useI18n();

  // Change password state
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [pwBusy, setPwBusy] = useState(false);
  const [pwError, setPwError] = useState<unknown>(null);
  const [pwSuccess, setPwSuccess] = useState(false);

  // Notification preferences state
  const [prefs, setPrefs] = useState<NotificationPrefs | null>(null);
  const [prefsError, setPrefsError] = useState<unknown>(null);
  const [prefsSaved, setPrefsSaved] = useState(false);

  // Export & delete state
  const [deletePassword, setDeletePassword] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [deleteBusy, setDeleteBusy] = useState(false);
  const [dataError, setDataError] = useState<unknown>(null);

  useEffect(() => {
    api<NotificationPrefs>("/community/notifications/preferences")
      .then(setPrefs)
      .catch(setPrefsError);
  }, []);

  const handlePasswordChange = async (e: FormEvent) => {
    e.preventDefault();
    setPwError(null);
    setPwSuccess(false);
    if (newPassword !== confirmPassword) {
      setPwError(new Error("New password and confirmation do not match."));
      return;
    }
    setPwBusy(true);
    try {
      const res = await api<{ access_token: string; user: User }>("/auth/change-password", {
        method: "POST",
        json: { current_password: currentPassword, new_password: newPassword },
      });
      setToken(res.access_token);
      await refresh();
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setPwSuccess(true);
    } catch (err) {
      setPwError(err);
    } finally {
      setPwBusy(false);
    }
  };

  const togglePref = async (key: keyof NotificationPrefs, val: boolean) => {
    if (!prefs) return;
    setPrefsError(null);
    setPrefsSaved(false);
    const next = { ...prefs, [key]: val };
    setPrefs(next);
    try {
      await api("/community/notifications/preferences", { method: "PUT", json: next });
      setPrefsSaved(true);
    } catch (err) {
      setPrefsError(err);
    }
  };

  const downloadData = async () => {
    setDataError(null);
    try {
      const data = await api<unknown>("/me/export");
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = "allergyguard-my-data.json";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setDataError(err);
    }
  };

  const deleteAccount = async (e: FormEvent) => {
    e.preventDefault();
    setDeleteBusy(true);
    setDataError(null);
    try {
      await api("/me", { method: "DELETE", json: { password: deletePassword } });
      logout();
    } catch (err) {
      setDataError(err);
      setDeleteBusy(false);
    }
  };

  return (
    <div className="page narrow stack">
      <div>
        <h1>{t("accountSettingsTitle")}</h1>
        <p className="muted" style={{ margin: 0 }}>
          {t("accountSettingsSubtitle")}
        </p>
      </div>

      {/* Account Summary */}
      <section className="card stack-sm">
        <div className="spread" style={{ flexWrap: "wrap", gap: "0.5rem" }}>
          <div>
            <h2 style={{ marginBottom: "0.25rem" }}>{t("accountSectionTitle")}</h2>
            <p className="muted" style={{ margin: 0 }}>
              {t("signedInAs")} <strong>{user?.full_name}</strong> ({user?.email}) · Role: {user?.role}
            </p>
          </div>
          <Link to="/profile" className="btn small">
            {t("editAllergiesBtn")}
          </Link>
        </div>
      </section>

      {/* Change Password & Session Security */}
      <section className="card stack-sm">
        <h2>{t("passwordSecurityTitle")}</h2>
        <p className="muted" style={{ margin: 0 }}>
          {t("passwordSecurityDesc")}
        </p>
        <ErrorAlert error={pwError} />
        {pwSuccess && (
          <Alert kind="success">
            {t("passwordUpdatedMsg")}
          </Alert>
        )}
        <form onSubmit={handlePasswordChange} className="stack-sm">
          <Field label={t("currentPassword")} required>
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              autoComplete="current-password"
            />
          </Field>
          <div className="grid-2">
            <Field label={t("newPassword")} required>
              <input
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                autoComplete="new-password"
              />
            </Field>
            <Field label={t("confirmNewPassword")} required>
              <input
                type="password"
                required
                minLength={8}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                autoComplete="new-password"
              />
            </Field>
          </div>
          <button className="primary" disabled={pwBusy || !currentPassword || newPassword.length < 8}>
            {pwBusy ? t("saving") : t("updatePasswordBtn")}
          </button>
        </form>
      </section>

      {/* Notification Preferences */}
      <section className="card stack-sm">
        <h2>{t("notifPrefsTitle")}</h2>
        <ErrorAlert error={prefsError} />
        {prefsSaved && <Alert kind="success">Notification preferences saved.</Alert>}
        {!prefs ? (
          <Spinner label="Loading preferences..." />
        ) : (
          <div className="stack-sm" style={{ fontSize: "0.94rem" }}>
            <label style={{ display: "flex", gap: "0.55rem", alignItems: "center" }}>
              <input
                type="checkbox"
                checked={prefs.in_app_enabled}
                onChange={(e) => togglePref("in_app_enabled", e.target.checked)}
              />
              Enable in-app notifications
            </label>
            <label style={{ display: "flex", gap: "0.55rem", alignItems: "center" }}>
              <input
                type="checkbox"
                checked={prefs.menu_updates_enabled}
                onChange={(e) => togglePref("menu_updates_enabled", e.target.checked)}
              />
              Menu &amp; recipe updates from followed restaurants
            </label>
            <label style={{ display: "flex", gap: "0.55rem", alignItems: "center" }}>
              <input
                type="checkbox"
                checked={prefs.report_updates_enabled}
                onChange={(e) => togglePref("report_updates_enabled", e.target.checked)}
              />
              Updates on your reports, feedback, and corrections
            </label>
            <label style={{ display: "flex", gap: "0.55rem", alignItems: "center" }}>
              <input
                type="checkbox"
                checked={prefs.moderation_alerts_enabled}
                onChange={(e) => togglePref("moderation_alerts_enabled", e.target.checked)}
              />
              Community verification &amp; safety alerts
            </label>
            <label style={{ display: "flex", gap: "0.55rem", alignItems: "center" }}>
              <input
                type="checkbox"
                checked={prefs.followed_only}
                onChange={(e) => togglePref("followed_only", e.target.checked)}
              />
              Only notify for restaurants and dishes I follow
            </label>
          </div>
        )}
      </section>

      {/* Privacy Notices */}
      <section className="card stack-sm">
        <h2>{t("privacyNoticesTitle")}</h2>
        <ul className="plain" style={{ display: "grid", gap: "0.45rem", margin: 0, fontSize: "0.92rem" }}>
          <li>
            <strong>Food photos:</strong> Uploaded package and dish photos are processed in memory and are not stored permanently in your assessment history.
          </li>
          <li>
            <strong>Location:</strong> Browser geolocation is used in memory only to rank nearby restaurants and is not stored or logged.
          </li>
          <li>
            <strong>External lookups &amp; AI:</strong> Barcodes and product names may query Open Food Facts or self-hosted search. Unclear labels may use configured AI services without sending your name, email, or personal identity.
          </li>
          <li>
            <strong>Community &amp; Allergy Passport:</strong> Private assessments stay private unless you explicitly share a community contribution or enable consent for an Allergy Passport share link.
          </li>
        </ul>
      </section>

      {/* Personal Data Export & Deletion */}
      <section className="card stack-sm">
        <h2>{t("yourDataTitle")}</h2>
        <p className="muted" style={{ margin: 0 }}>{t("yourDataDesc")}</p>
        <ErrorAlert error={dataError} />
        <div className="row">
          <button type="button" onClick={downloadData}>
            {t("downloadDataBtn")}
          </button>
          <button type="button" className="danger" onClick={() => setDeleting(!deleting)}>
            {deleting ? t("cancelDeletionBtn") : t("deleteAccountBtn")}
          </button>
        </div>
        {deleting && (
          <form onSubmit={deleteAccount} style={{ marginTop: "0.75rem", paddingTop: "0.75rem", borderTop: "1px solid var(--ag-border)" }}>
            <p>{t("deleteAccountWarning")}</p>
            <Field label={t("confirmPasswordLabel")} required>
              <input
                type="password"
                required
                value={deletePassword}
                onChange={(e) => setDeletePassword(e.target.value)}
                autoComplete="current-password"
              />
            </Field>
            <button className="danger" disabled={deleteBusy || !deletePassword}>
              {deleteBusy ? t("loading") : t("permanentlyDeleteBtn")}
            </button>
          </form>
        )}
      </section>
    </div>
  );
}
