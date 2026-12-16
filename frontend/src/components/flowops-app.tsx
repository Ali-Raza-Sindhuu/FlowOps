"use client";

import { memo, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSelector } from "react-redux";
import {
  Bell, ChevronDown, CircleHelp, HandCoins, Landmark, LayoutDashboard, Menu, Banknote, Plus, Receipt, Search,
  Settings2, Tags, UserRound, X,
} from "lucide-react";
import { AppScreen } from "@/components/app-screen";
import { ThemeToggle } from "@/components/theme-toggle";
import { Loading } from "@/components/ui";
import { ensureSession } from "@/lib/api";
import { loadInitial, refreshData } from "@/lib/data";
import { AppLink, navigate, useCurrentPath } from "@/lib/navigation";
import type { RootState } from "@/lib/store";
import type { Section, User } from "@/lib/types";

const navigation: { key: Section; label: string; icon: typeof LayoutDashboard }[] = [
  { key: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { key: "banks", label: "Banks", icon: Landmark },
  { key: "expenses", label: "Expenses", icon: Receipt },
  { key: "income", label: "Income", icon: HandCoins },
  { key: "savings", label: "Savings", icon: Banknote },
  { key: "categories", label: "Categories", icon: Tags },
];

function useFlowData() {
  const data = useSelector((state: RootState) => state.flow.data);
  const loading = useSelector((state: RootState) => state.flow.loading);
  const error = useSelector((state: RootState) => state.flow.error);
  useEffect(() => { void loadInitial(); }, []);
  return { data, loading, error };
}

const Sidebar = memo(function Sidebar({ selectedSection, open, onClose, onCompose }: {
  selectedSection: Section; open: boolean; onClose: () => void; onCompose: () => void;
}) {
  return (
    <aside className={`sidebar ${open ? "sidebar-open" : ""}`}>
      <div className="brand-row"><div className="brand-mark">F</div><span className="brand-name">flowops<span>.</span></span><button className="icon-button close-mobile" aria-label="Close menu" onClick={onClose}><X size={17} /></button></div>
      <AppLink href="/expenses" className="create-button" onClick={onCompose}><Plus size={16} strokeWidth={2.5} /> New expense</AppLink>
      <nav className="main-nav" aria-label="Main navigation">
        {navigation.map(({ key, label, icon: Icon }) => <AppLink key={key} href={`/${key}`} onClick={onClose} className={`nav-item ${selectedSection === key ? "active" : ""}`} aria-current={selectedSection === key ? "page" : undefined}><Icon size={18} strokeWidth={1.8} /><span>{label}</span></AppLink>)}
      </nav>
    </aside>
  );
});

/** The avatar in the top bar opens a small menu with the account pages. */
function ProfileMenu({ user }: { user: User | null }) {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const outside = (event: PointerEvent) => { if (!root.current?.contains(event.target as Node)) setOpen(false); };
    const escape = (event: KeyboardEvent) => { if (event.key === "Escape") setOpen(false); };
    window.addEventListener("pointerdown", outside);
    window.addEventListener("keydown", escape);
    return () => { window.removeEventListener("pointerdown", outside); window.removeEventListener("keydown", escape); };
  }, [open]);
  const go = (href: string) => { setOpen(false); navigate(href); };
  const initial = user?.display_name?.slice(0, 1).toUpperCase() ?? "F";
  return (
    <div className="profile-menu" ref={root}>
      <button className="profile-trigger" aria-haspopup="menu" aria-expanded={open} aria-label="Account menu" onClick={() => setOpen((value) => !value)}>
        <span className="top-avatar">{initial}</span><ChevronDown size={14} />
      </button>
      {open && <div className="profile-dropdown" role="menu">
        <div className="profile-dropdown-head"><span className="avatar">{initial}</span><div><strong>{user?.display_name ?? "Your profile"}</strong><span>{user?.email}</span></div></div>
        <button role="menuitem" onClick={() => go("/profile")}><UserRound size={16} /> Profile</button>
        <button role="menuitem" onClick={() => go("/settings")}><Settings2 size={16} /> Settings</button>
      </div>}
    </div>
  );
}

// Memoised: when Next catches up with the URL a moment later, the app does not render twice.
const AppRoot = memo(function AppRoot({ section }: { section: string }) {
  const [mobileNav, setMobileNav] = useState(false);
  const [query, setQuery] = useState("");
  const searchInput = useRef<HTMLInputElement>(null);
  const [composing, setComposing] = useState(false);
  const { data, loading, error } = useFlowData();
  const refresh = refreshData;
  const closeNav = useCallback(() => setMobileNav(false), []);
  const composed = useCallback(() => setComposing(false), []);
  const compose = useCallback(() => { setMobileNav(false); setComposing(true); }, []);

  useEffect(() => {
    // The owner's session is reopened in place: this space has no sign-in screen.
    const expired = () => { void ensureSession().then(() => refreshData()).catch(() => undefined); };
    window.addEventListener("flowops:session-expired", expired);
    return () => window.removeEventListener("flowops:session-expired", expired);
  }, []);

  const selectedSection = useMemo<Section>(() => navigation.some((item) => item.key === section) || section === "settings" || section === "profile" || section === "notifications" ? section as Section : "dashboard", [section]);
  // Leaving Expenses drops a pending "New expense" so it does not reopen on the next visit.
  const [shownSection, setShownSection] = useState(selectedSection);
  if (shownSection !== selectedSection) { setShownSection(selectedSection); if (selectedSection !== "expenses") setComposing(false); }

  // Look for new notifications now and then, and on coming back to the tab: after midnight this
  // is what brings in the day's suggestion to move money to savings.
  useEffect(() => {
    const check = () => { if (document.visibilityState === "visible") void refreshData(["notifications"]); };
    const timer = window.setInterval(check, 5 * 60 * 1000);
    document.addEventListener("visibilitychange", check);
    return () => { window.clearInterval(timer); document.removeEventListener("visibilitychange", check); };
  }, []);
  const waiting = data.notifications?.pending ?? 0;

  useEffect(() => {
    const focusSearch = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") { event.preventDefault(); searchInput.current?.focus(); }
    };
    window.addEventListener("keydown", focusSearch);
    return () => window.removeEventListener("keydown", focusSearch);
  }, []);

  return (
    <div className="app-shell">
      {mobileNav && <button className="nav-scrim" aria-label="Close navigation" onClick={() => setMobileNav(false)} />}
      <Sidebar selectedSection={selectedSection} open={mobileNav} onClose={closeNav} onCompose={compose} />
      <main className="main-area">
        <header className="topbar">
          <div className="mobile-brand"><button className="icon-button mobile-menu" onClick={() => setMobileNav(true)} aria-label="Open menu"><Menu size={19} /></button><span className="brand-name">flowops<span>.</span></span></div>
          <div className="topbar-spacer">
            {selectedSection === "expenses" && <label className="search-box"><Search size={15} /><input ref={searchInput} aria-label="Search expenses" placeholder="Search expenses..." value={query} onChange={(event) => setQuery(event.target.value)} /><kbd>⌘ K</kbd></label>}
          </div>
          <div className="top-actions">
            <ThemeToggle />
            <AppLink href="/notifications" className={`icon-button notification ${selectedSection === "notifications" ? "current" : ""}`}
              aria-label={waiting ? `Notifications, ${waiting} waiting` : "Notifications"}><Bell size={18} />{waiting > 0 && <i>{waiting > 9 ? "9+" : waiting}</i>}</AppLink>
            <ProfileMenu user={data.user} />
          </div>
        </header>
        <div className="page-wrap">
          {error && <div className="alert error-alert"><CircleHelp size={16} /><span>{error}</span><button onClick={() => void refreshData()}>Retry</button></div>}
          {loading ? <Loading /> : <AppScreen key={selectedSection} section={selectedSection} data={data} refresh={refresh} query={selectedSection === "expenses" ? query : ""} composing={composing} onComposed={composed} />}
        </div>
      </main>
    </div>
  );
});

export function FlowOpsApp() {
  const pathname = useCurrentPath();
  const section = pathname.split("/").filter(Boolean)[0] || "dashboard";
  return <AppRoot section={section} />;
}
