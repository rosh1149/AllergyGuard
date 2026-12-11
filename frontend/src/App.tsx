import { useEffect, useRef, useState } from "react";
import { NavLink, Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import type { UserRole } from "./api/types";
import { useAuth } from "./auth/AuthContext";
import {
  BookOpenIcon,
  BrandShieldIcon,
  ChevronDownIcon,
  ClockIcon,
  CompassIcon,
  HeartShieldIcon,
  HomeIcon,
  IdCardIcon,
  LogOutIcon,
  MenuIcon,
  MessageSquareIcon,
  PackageIcon,
  PanelLeftCloseIcon,
  PanelLeftOpenIcon,
  UtensilsIcon,
  XIcon,
} from "./components/Icons";
import { Spinner } from "./components/ui";
import { SyncProvider } from "./api/sync";
import { NotificationBell } from "./components/NotificationBell";
import { AdminCommunityPage, CustomerCommunityPage, RestaurantCommunityPage } from "./pages/community/CommunityIntelligence";
import { CommunitySharePage, ContributionDetailPage, ReportDetailPage, RestaurantFeedbackPage } from "./pages/community/CommunityWorkflows";
import { ReviewerDashboardPage } from "./pages/reviewer/ReviewerDashboard";
import { LanguageSwitcher, useI18n } from "./i18n/I18nContext";
import { LoginPage, RestaurantSignupPage, SignupPage } from "./pages/Auth";
import { AccountSettingsPage } from "./pages/customer/AccountSettings";
import {
  AdminAuditPage,
  AdminLayout,
  AdminReviewPage,
  IndianAdminPage,
  ManufacturerSitesPage,
  MonitoringPage,
  SourcesPage,
  TracesPage,
  UnresolvedPage,
} from "./pages/admin/AdminPages";
import { FoodLabelGuidePage } from "./pages/customer/FoodLabelGuide";
import { KnowledgePage } from "./pages/admin/KnowledgePage";
import { AllergyPassportPage, SharedPassportViewPage } from "./pages/indian/AllergyPassportPage";
import { DishDetailPage, ExploreDishesPage } from "./pages/indian/ExploreDishes";
import { ExploreIngredientsPage, IngredientDetailPage } from "./pages/indian/ExploreIngredients";
import { AwarenessCardsPage, CorrectionsPage, LearningModePage } from "./pages/indian/LearningAndAwareness";
import { CompareProductsPage, HiddenDetectorPage, RestaurantQuestionsPage } from "./pages/indian/ToolsPages";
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
  if (role === "customer") return "/";
  if (role === "admin") return "/admin";
  if (role === "reviewer") return "/reviewer";
  return "/dashboard";
}

function TopBar({ onOpenDrawer }: { onOpenDrawer: () => void }) {
  const { user, logout } = useAuth();
  const { t } = useI18n();
  const [menuOpen, setMenuOpen] = useState(false);
  const [demoMode, setDemoMode] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);
  const initial = (user?.full_name?.trim()[0] ?? "A").toUpperCase();

  useEffect(() => {
    fetch("/api/health")
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d && d.demo_mode) setDemoMode(true);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!menuOpen) return;
    const onDocClick = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) setMenuOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setMenuOpen(false);
    };
    document.addEventListener("mousedown", onDocClick);
    window.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDocClick);
      window.removeEventListener("keydown", onKey);
    };
  }, [menuOpen]);

  return (
    <header className="topbar">
      <div className="topbar-inner">
        <div className="topbar-left">
          <button
            type="button"
            className="mobile-menu-btn"
            aria-label="Open navigation menu"
            onClick={onOpenDrawer}
          >
            <MenuIcon size={20} />
          </button>
          <NavLink to={homeFor(user?.role)} className="brand">
            <span className="brand-mark" aria-hidden="true">
              <BrandShieldIcon size={20} />
            </span>
            <span>{t("brandName")}</span>
          </NavLink>
        </div>

        <div className="topbar-user">
          {demoMode && (
            <span className="badge neutral demo-env-badge" title="Fictional demonstration dataset">
              DEMO<span className="hide-xs"> ENVIRONMENT · Sample data</span>
            </span>
          )}
          <NotificationBell />
          <LanguageSwitcher compact />
          <div className="user-menu-wrap" ref={menuRef}>
            <button
              type="button"
              className="user-pill user-menu-trigger"
              aria-expanded={menuOpen}
              aria-haspopup="menu"
              onClick={() => setMenuOpen((o) => !o)}
            >
              <span className="user-avatar" aria-hidden="true">{initial}</span>
              <span className="user-pill-name">{user?.full_name}</span>
              <ChevronDownIcon size={15} />
            </button>
            {menuOpen && (
              <div className="user-dropdown" role="menu">
                <div className="user-dropdown-head">
                  <strong>{user?.full_name}</strong>
                  <small className="muted">{user?.email}</small>
                </div>
                {user?.role === "customer" && (
                  <>
                    <NavLink to="/profile" className="user-dropdown-item" role="menuitem" onClick={() => setMenuOpen(false)}>
                      <HeartShieldIcon size={16} />
                      <span>{t("navAllergies")}</span>
                    </NavLink>
                    <NavLink to="/account" className="user-dropdown-item" role="menuitem" onClick={() => setMenuOpen(false)}>
                      <IdCardIcon size={16} />
                      <span>{t("accountSettingsTitle")}</span>
                    </NavLink>
                  </>
                )}
                <button
                  type="button"
                  className="user-dropdown-item danger"
                  role="menuitem"
                  onClick={() => {
                    setMenuOpen(false);
                    logout();
                  }}
                >
                  <LogOutIcon size={16} />
                  <span>{t("signOut")}</span>
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}

function LeftSidebar({
  role,
  collapsed,
  mobileOpen,
  onToggleCollapse,
  onCloseMobile,
}: {
  role: UserRole;
  collapsed: boolean;
  mobileOpen: boolean;
  onToggleCollapse: () => void;
  onCloseMobile: () => void;
}) {
  const { t } = useI18n();
  const customerItems = [
    { to: "/", label: t("navHome"), icon: <HomeIcon size={19} />, end: true },
    { to: "/check/packaged", label: t("navPackaged"), icon: <PackageIcon size={19} /> },
    { to: "/check/restaurant", label: t("navRestaurant"), icon: <UtensilsIcon size={19} /> },
    { to: "/history", label: t("navHistory"), icon: <ClockIcon size={19} /> },
    { to: "/explore/ingredients", label: t("navExplore"), icon: <CompassIcon size={19} /> },
    { to: "/profile", label: t("navAllergies"), icon: <HeartShieldIcon size={19} /> },
    { to: "/feedback", label: t("navSuggestions"), icon: <MessageSquareIcon size={19} /> },
    { to: "/community", label: t("navCommunity"), icon: <CompassIcon size={19} /> },
    { to: "/passport", label: t("navPassport"), icon: <IdCardIcon size={19} /> },
    { to: "/guide", label: t("navGuide"), icon: <BookOpenIcon size={19} /> },
  ];

  const items =
    role === "customer"
      ? customerItems
      : role === "admin"
        ? [
            { to: "/admin", label: t("navAdmin"), icon: <CompassIcon size={19} />, end: true },
            { to: "/admin/community", label: t("navFinalApprovals"), icon: <MessageSquareIcon size={19} /> },
          ]
        : role === "reviewer"
          ? [{ to: "/reviewer", label: t("navReviewTasks"), icon: <CompassIcon size={19} />, end: true }]
          : [
              { to: "/dashboard", label: t("navDashboard"), icon: <CompassIcon size={19} />, end: true },
              { to: "/dashboard/community", label: t("navCommunity"), icon: <MessageSquareIcon size={19} /> },
            ];

  return (
    <>
      {mobileOpen && <div className="drawer-backdrop" aria-hidden="true" onClick={onCloseMobile} />}
      <aside
        className={`app-sidebar${collapsed ? " collapsed" : ""}${mobileOpen ? " mobile-open" : ""}`}
        aria-label="Primary navigation"
      >
        <div className="sidebar-mobile-head">
          <span className="brand">
            <span className="brand-mark" aria-hidden="true"><BrandShieldIcon size={18} /></span>
            <span>{t("brandName")}</span>
          </span>
          <button type="button" className="icon-btn" aria-label="Close navigation menu" onClick={onCloseMobile}>
            <XIcon size={20} />
          </button>
        </div>

        <nav className="sidebar-links" aria-label="Main">
          {items.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className="sidebar-link"
              data-tooltip={collapsed ? item.label : undefined}
              title={collapsed ? item.label : undefined}
              aria-label={item.label}
              onClick={onCloseMobile}
            >
              <span className="sidebar-link-icon" aria-hidden="true">{item.icon}</span>
              <span className="sidebar-link-label">{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-mobile-lang">
            <LanguageSwitcher compact />
          </div>
          <button
            type="button"
            className="sidebar-collapse-btn"
            aria-expanded={!collapsed}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            onClick={onToggleCollapse}
          >
            {collapsed ? <PanelLeftOpenIcon size={18} /> : <PanelLeftCloseIcon size={18} />}
            {!collapsed && <span>Collapse</span>}
          </button>
        </div>
      </aside>
    </>
  );
}

function Footer() {
  const { t } = useI18n();
  return (
    <footer className="site-footer">
      <div className="site-footer-inner">
        <div>
          <strong style={{ color: "var(--ag-text)" }}>{t("brandName")}</strong> — {t("footerTagline")}
        </div>
        <div>{t("footerDisclaimer")}</div>
      </div>
    </footer>
  );
}

function RequireRole({ role }: { role: UserRole }) {
  const { user, loading } = useAuth();
  const { t } = useI18n();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState<boolean>(() => {
    try {
      return localStorage.getItem("allergyguard.sidebarCollapsed") === "true";
    } catch {
      return false;
    }
  });
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!mobileOpen) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setMobileOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener("keydown", onKey);
    };
  }, [mobileOpen]);

  function toggleCollapse() {
    setCollapsed((prev) => {
      const next = !prev;
      try {
        localStorage.setItem("allergyguard.sidebarCollapsed", String(next));
      } catch {
        // Ignore storage errors
      }
      return next;
    });
  }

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
    <SyncProvider>
      <div className="app-shell">
        <a className="skip-link" href="#main-content">{t("skipToContent")}</a>
        <TopBar onOpenDrawer={() => setMobileOpen(true)} />
        <div className="app-body">
          <LeftSidebar
            role={user.role}
            collapsed={collapsed}
            mobileOpen={mobileOpen}
            onToggleCollapse={toggleCollapse}
            onCloseMobile={() => setMobileOpen(false)}
          />
          <div className="app-main-col">
            <main id="main-content" className="app-main">
              <Outlet />
            </main>
            <Footer />
          </div>
        </div>
      </div>
    </SyncProvider>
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
  const { user } = useAuth();
  const { bindUserLocale } = useI18n();

  useEffect(() => {
    bindUserLocale(user?.id ?? null);
  }, [user?.id, bindUserLocale]);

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
        <Route path="/account" element={<AccountSettingsPage />} />
        <Route path="/feedback" element={<MyFeedbackPage />} />
        <Route path="/community" element={<CustomerCommunityPage />} />
        <Route path="/community/restaurant-feedback" element={<RestaurantFeedbackPage />} />
        <Route path="/community/reports/:reportId" element={<ReportDetailPage />} />
        <Route path="/community/share" element={<CommunitySharePage />} />
        <Route path="/community/share/:contributionId" element={<ContributionDetailPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/history/:id" element={<HistoryDetailPage />} />
        <Route path="/explore/ingredients" element={<ExploreIngredientsPage />} />
        <Route path="/explore/ingredients/:slug" element={<IngredientDetailPage />} />
        <Route path="/explore/dishes" element={<ExploreDishesPage />} />
        <Route path="/explore/dishes/:slug" element={<DishDetailPage />} />
        <Route path="/tools/hidden-detector" element={<HiddenDetectorPage />} />
        <Route path="/tools/questions" element={<RestaurantQuestionsPage />} />
        <Route path="/tools/compare" element={<CompareProductsPage />} />
        <Route path="/learn" element={<LearningModePage />} />
        <Route path="/awareness" element={<AwarenessCardsPage />} />
        <Route path="/corrections" element={<CorrectionsPage />} />
        <Route path="/passport" element={<AllergyPassportPage />} />
        <Route path="/guide" element={<FoodLabelGuidePage />} />
      </Route>
      <Route path="/passport/shared/:token" element={<SharedPassportViewPage />} />
      <Route element={<RequireRole role="reviewer" />}>
        <Route path="/reviewer" element={<ReviewerDashboardPage />} />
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
          <Route path="indian" element={<IndianAdminPage />} />
          <Route path="community" element={<AdminCommunityPage />} />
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
          <Route path="community" element={<RestaurantCommunityPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
