import { useCallback, useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { api } from "../../api/client";
import type { Dashboard } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { ErrorAlert, Spinner } from "../../components/ui";
import { useI18n } from "../../i18n/I18nContext";
import { DashboardContext } from "./context";

export function DashboardLayout() {
  const { user } = useAuth();
  const { t } = useI18n();
  const rid = user?.memberships[0]?.restaurant_id;
  const [dash, setDash] = useState<Dashboard | null>(null);
  const [error, setError] = useState<unknown>(null);

  const reload = useCallback(() => {
    if (rid) api<Dashboard>(`/restaurants/${rid}`).then(setDash).catch(setError);
  }, [rid]);
  useEffect(reload, [reload]);

  if (!rid) {
    return <div className="page"><div className="alert info">Your account isn't a member of any restaurant yet. Ask the restaurant owner to add you to their team.</div></div>;
  }
  if (error) return <div className="page"><ErrorAlert error={error} /></div>;
  if (!dash) return <div className="page"><Spinner /></div>;

  const canEdit = dash.your_role !== "staff";
  const isOwner = dash.your_role === "owner";
  return (
    <DashboardContext.Provider value={{ rid, dash, reload, canEdit, isOwner }}>
      <div className="dash">
        <nav className="sidebar" aria-label="Dashboard">
          <div className="rname">{dash.restaurant.name}</div>
          <NavLink to="/dashboard" end>{t("dashOverview")}</NavLink>
          <NavLink to="/dashboard/menu">{t("dashMenu")}</NavLink>
          <NavLink to="/dashboard/feedback">
            {t("dashFeedback")} {dash.pending_feedback > 0 && <span className="badge o-POSSIBLE_CROSS_CONTACT">{dash.pending_feedback}</span>}
          </NavLink>
          <NavLink to="/dashboard/review">{t("dashReview")}</NavLink>
          <NavLink to="/dashboard/branches">{t("dashBranches")}</NavLink>
          <NavLink to="/dashboard/team">{t("dashTeam")}</NavLink>
          <NavLink to="/dashboard/settings">{t("dashSettings")}</NavLink>
          {canEdit && <NavLink to="/dashboard/audit">{t("dashAudit")}</NavLink>}
        </nav>
        <div className="dash-content">
          <Outlet />
        </div>
      </div>
    </DashboardContext.Provider>
  );
}
