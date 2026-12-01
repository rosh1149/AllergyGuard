import { NavLink, Navigate, Outlet, Route, Routes } from "react-router-dom";
import type { UserRole } from "./api/types";
import { useAuth } from "./auth/AuthContext";
import { BrandShieldIcon } from "./components/Icons";
import { Spinner } from "./components/ui";
import { LoginPage, RestaurantSignupPage, SignupPage } from "./pages/Auth";
import {
  AdminAuditPage,
  AdminLayout,
  AdminReviewPage,
  ManufacturerSitesPage,
  MonitoringPage,
  SourcesPage,
  TracesPage,
  UnresolvedPage,
} from "./pages/admin/AdminPages";
import { KnowledgePage } from "./pages/admin/KnowledgePage";
import { HistoryDetailPage, HistoryPage } from "./pages/customer/History";
import { HomePage } from "./pages/customer/Home";
import { PackagedCheckPage } from "./pages/customer/PackagedCheck";
import { MyFeedbackPage, ProfilePage } from "./pages/customer/Profile";
import { RestaurantCheckPage } from "./pages/customer/RestaurantCheck";
import { TextCheckPage } from "./pages/customer/TextCheck";
import { AuditPage, BranchesPage, SettingsPage, TeamPage } from "./pages/dashboard/Admin";
import { DashboardLayout } from "./pages/dashboard/DashboardLayout";
import { FeedbackPage } from "./pages/dashboard/Feedback";
import { MenuItemPage, MenuPage, NewMenuItemPage } from "./pages/dashboard/Menu";
import { OverviewPage } from "./pages/dashboard/Overview";
import { ReviewPage } from "./pages/dashboard/Review";

export function homeFor(role: UserRole | undefined): string {
  return role === "customer" ? "/" : role === "admin" ? "/admin" : "/dashboard";
}

function TopBar() {
  const { user, logout } = useAuth();
  const isCustomer = user?.role === "customer";
  const initial = (user?.full_name?.trim()[0] ?? "A").toUpperCase();

  return (
    <header className="topbar">
      <div className="topbar-inner">
        <NavLink to={homeFor(user?.role)} className="brand">
          <span className="brand-mark" aria-hidden="true">
            <BrandShieldIcon size={20} />
          </span>
          <span>AllergyGuard</span>
        </NavLink>
        <nav className="nav" aria-label="Main">
          {isCustomer ? (
            <>
              <NavLink to="/" end>Home</NavLink>
              <NavLink to="/check/packaged">Packaged food</NavLink>
              <NavLink to="/check/restaurant">Restaurant food</NavLink>
              <NavLink to="/history">Past checks</NavLink>
              <NavLink to="/feedback">My suggestions</NavLink>
              <NavLink to="/profile">My allergies</NavLink>
            </>
          ) : user?.role === "admin" ? (
            <NavLink to="/admin">Administration</NavLink>
          ) : (
            <NavLink to="/dashboard">Restaurant dashboard</NavLink>
          )}
        </nav>
        <div className="topbar-user">
          <div className="user-pill" title={user?.email}>
            <span className="user-avatar" aria-hidden="true">{initial}</span>
            <span className="user-pill-name">{user?.full_name}</span>
          </div>
          <button type="button" className="small" onClick={logout}>
            Sign out
          </button>
        </div>
      </div>
    </header>
  );
}

function Footer() {
  return (
    <footer className="site-footer">
      <div className="site-footer-inner">
        <div>
          <strong style={{ color: "var(--ag-text)" }}>AllergyGuard</strong> — Food allergen awareness &amp; evidence-based label checking.
        </div>
        <div>
          Always verify ingredients and cross-contact risks with packaging or restaurant staff before eating.
        </div>
      </div>
    </footer>
  );
}

function RequireRole({ role }: { role: UserRole }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="page">
        <Spinner />
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (user.role !== role) return <Navigate to={homeFor(user.role)} replace />;
  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">Skip to main content</a>
      <TopBar />
      <main id="main-content" className="app-main">
        <Outlet />
      </main>
      <Footer />
    </div>
  );
}

function GuestOnly() {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="page">
        <Spinner />
      </div>
    );
  }
  if (user) return <Navigate to={homeFor(user.role)} replace />;
  return <Outlet />;
}

export function App() {
  return (
    <Routes>
      <Route element={<GuestOnly />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignupPage />} />
        <Route path="/signup/restaurant" element={<RestaurantSignupPage />} />
      </Route>
      <Route element={<RequireRole role="customer" />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/check/packaged" element={<PackagedCheckPage />} />
        <Route path="/check/restaurant" element={<RestaurantCheckPage />} />
        <Route path="/check/text" element={<TextCheckPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/feedback" element={<MyFeedbackPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/history/:id" element={<HistoryDetailPage />} />
      </Route>
      <Route element={<RequireRole role="admin" />}>
        <Route path="/admin" element={<AdminLayout />}>
          <Route index element={<MonitoringPage />} />
          <Route path="review" element={<AdminReviewPage />} />
          <Route path="knowledge" element={<KnowledgePage />} />
          <Route path="unresolved" element={<UnresolvedPage />} />
          <Route path="sources" element={<SourcesPage />} />
          <Route path="manufacturers" element={<ManufacturerSitesPage />} />
          <Route path="traces" element={<TracesPage />} />
          <Route path="audit" element={<AdminAuditPage />} />
        </Route>
      </Route>
      <Route element={<RequireRole role="restaurant" />}>
        <Route path="/dashboard" element={<DashboardLayout />}>
          <Route index element={<OverviewPage />} />
          <Route path="menu" element={<MenuPage />} />
          <Route path="menu/new" element={<NewMenuItemPage />} />
          <Route path="menu/:itemId" element={<MenuItemPage />} />
          <Route path="feedback" element={<FeedbackPage />} />
          <Route path="review" element={<ReviewPage />} />
          <Route path="branches" element={<BranchesPage />} />
          <Route path="team" element={<TeamPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="audit" element={<AuditPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
