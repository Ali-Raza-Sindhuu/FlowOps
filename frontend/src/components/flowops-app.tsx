"use client";

import { Loading, dateInTimezone } from "@/components/ui";
import { AuthScreen } from "@/components/auth-screen";
import { AppScreen } from "@/components/app-screen";

import { usePathname, useRouter } from "next/navigation";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import {
  Activity as ActivityIcon, BarChart3, Bell, CalendarDays, ChevronDown, ChevronRight,
  CircleHelp, Flag, House, LayoutDashboard, ListTodo, LoaderCircle, LogOut, Menu, Plus, Search,
  Settings2, X, Zap,
} from "lucide-react";
import { api, hasSession, setSession, subscribeSession, type ApiSession } from "@/lib/api";
import { resetFlow, setData as storeData, setError as storeError, setLoading as storeLoading, type AppDispatch, type RootState } from "@/lib/store";
import { useDispatch, useSelector } from "react-redux";
import type { Activity, AnalyticsSummary, Area as AreaModel, Dashboard, Goal, Habit, HabitLog, ScheduleEntry, Section, Session, Space, Task, User, WeeklyAnalytics } from "@/lib/types";

const navigation: { key: Section; label: string; icon: typeof LayoutDashboard }[] = [
  { key: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { key: "areas", label: "Life areas", icon: CircleHelp },
  { key: "goals", label: "Goals", icon: Flag },
  { key: "tasks", label: "Tasks", icon: ListTodo },
  { key: "habits", label: "Habits", icon: Zap },
  { key: "calendar", label: "Calendar", icon: CalendarDays },
  { key: "activity", label: "Activity", icon: ActivityIcon },
  { key: "analytics", label: "Analytics", icon: BarChart3 },
];



function useFlowData() {
  const dispatch = useDispatch<AppDispatch>();
  const data = useSelector((state: RootState) => state.flow.data);
  const loading = useSelector((state: RootState) => state.flow.loading);
  const error = useSelector((state: RootState) => state.flow.error);
  const [refreshKey, setRefreshKey] = useState(0);
  const refresh = useCallback(() => setRefreshKey((value) => value + 1), []);

  useEffect(() => {
    let mounted = true;
    async function load() {
      const token = typeof window !== "undefined" ? window.sessionStorage.getItem("flowops.session.v1") : null;
      if (!token) { dispatch(storeLoading(false)); return; }
      dispatch(storeLoading(true));
      try {
        const user = await api.get<User>("/auth/me");
        const spaces = await api.get<Space[]>("/spaces");
        const space = spaces.find((item) => item.kind === "personal") ?? spaces[0] ?? null;
        if (!space) throw new Error("No personal space is available for this account.");
        const today = dateInTimezone(user.timezone);
        const [areas, goals, tasks, habits, dashboard, weekly, analytics, activities, schedules] = await Promise.all([
          api.get<AreaModel[]>(`/spaces/${space.id}/life-areas`),
          api.get<Goal[]>(`/spaces/${space.id}/goals`),
          api.get<Task[]>(`/spaces/${space.id}/tasks?limit=100&sort=due_at`),
          api.get<Habit[]>(`/spaces/${space.id}/habits`),
          api.get<Dashboard>("/dashboard/today"),
          api.get<WeeklyAnalytics>(`/spaces/${space.id}/analytics/weekly`),
          api.get<AnalyticsSummary>(`/spaces/${space.id}/analytics/summary?days=30`),
          api.get<Activity[]>(`/spaces/${space.id}/activities?limit=30`),
          api.get<ScheduleEntry[]>(`/spaces/${space.id}/schedule/views/weekly?on=${today}`),
        ]);
        if (!mounted) return;
        const logResults = await Promise.allSettled(habits.map((habit) => api.get<HabitLog[]>(`/spaces/${space.id}/habits/${habit.id}/check-ins?since=${today}`)));
        const logs = logResults.flatMap((result) => result.status === "fulfilled" ? result.value : []);
        dispatch(storeData({ user, space, areas, goals, tasks, habits, logs, dashboard, weekly, analytics, activities, schedules }));
        dispatch(storeError(""));
      } catch (err) {
        if (mounted) dispatch(storeError(err instanceof Error ? err.message : "Could not load your FlowOps data."));
      } finally { if (mounted) dispatch(storeLoading(false)); }
    }
    void load();
    return () => { mounted = false; };
  }, [dispatch, refreshKey]);

  const clearData = useCallback(() => dispatch(resetFlow()), [dispatch]);
  return { data, loading, error, refresh, clearData };
}

function AppRoot({ section }: { section: string }) {
  const router = useRouter();
  const path = usePathname();
  const authenticated = useSyncExternalStore(subscribeSession, hasSession, () => null);
  const [mobileNav, setMobileNav] = useState(false);
  const [query, setQuery] = useState("");
  const [newTaskRequested, setNewTaskRequested] = useState(false);
  const searchInput = useRef<HTMLInputElement>(null);
  const { data, loading, error, refresh, clearData } = useFlowData();
  const isAuth = section === "login" || section === "register";

  useEffect(() => {
    if (authenticated === null) return;
    if (!authenticated && !isAuth) router.replace("/login");
    if (authenticated && isAuth) router.replace("/dashboard");
  }, [authenticated, isAuth, router]);

  useEffect(() => {
    const expired = () => { router.replace("/login"); };
    window.addEventListener("flowops:session-expired", expired);
    return () => window.removeEventListener("flowops:session-expired", expired);
  }, [router]);

  const onAuth = (session: Session) => {
    setSession(session as ApiSession);
    router.replace("/dashboard");
    refresh();
  };

  const onLogout = async () => {
    const stored = window.sessionStorage.getItem("flowops.session.v1");
    try {
      if (stored) {
        const session = JSON.parse(stored) as Session;
        if (session.refresh_token) await api.post("/auth/logout", { refresh_token: session.refresh_token });
      }
    } catch { /* a local logout must still complete when the API is unreachable */ }
    setSession(null);
    clearData();
    router.replace("/login");
  };

  const selectedSection = useMemo<Section>(() => navigation.some((item) => item.key === section) || section === "settings" ? section as Section : "dashboard", [section]);
  const current = navigation.find((item) => item.key === selectedSection) ?? (selectedSection === "settings" ? { label: "Settings" } : navigation[0]);
  const requestNewTask = useCallback(() => { setNewTaskRequested(true); if (selectedSection !== "tasks") router.push("/tasks"); }, [router, selectedSection]);

  useEffect(() => {
    const handleShortcuts = (event: KeyboardEvent) => {
      if (!(event.metaKey || event.ctrlKey)) return;
      if (event.key.toLowerCase() === "k") { event.preventDefault(); searchInput.current?.focus(); }
      if (event.key.toLowerCase() === "n") { event.preventDefault(); requestNewTask(); }
    };
    window.addEventListener("keydown", handleShortcuts);
    return () => window.removeEventListener("keydown", handleShortcuts);
  }, [requestNewTask]);

  if (isAuth) return <AuthScreen mode={section as "login" | "register"} onAuth={onAuth} />;
  if (authenticated === null || (!authenticated && path !== "/login" && path !== "/register")) return <div className="boot-screen"><div className="brand-mark">F</div><LoaderCircle className="spin" size={18} /></div>;
  if (!authenticated) return <AuthScreen mode="login" onAuth={onAuth} />;

  return (
    <div className="app-shell">
      {mobileNav && <button className="nav-scrim" aria-label="Close navigation" onClick={() => setMobileNav(false)} />}
      <aside className={`sidebar ${mobileNav ? "sidebar-open" : ""}`}>
        <div className="brand-row"><div className="brand-mark">F</div><span className="brand-name">flowops<span>.</span></span><button className="icon-button close-mobile" aria-label="Close menu" onClick={() => setMobileNav(false)}><X size={17} /></button></div>
        <button className="create-button" onClick={requestNewTask}><Plus size={16} strokeWidth={2.5} /> New task <span className="shortcut">âŒ˜ N</span></button>
        <div className="nav-caption">WORKSPACE</div>
        <nav className="main-nav" aria-label="Main navigation">
          {navigation.map(({ key, label, icon: Icon }) => <a key={key} href={`/${key}`} onClick={(event) => { event.preventDefault(); router.push(`/${key}`); setMobileNav(false); }} className={`nav-item ${selectedSection === key ? "active" : ""}`}><Icon size={16} strokeWidth={1.8} /><span>{label}</span>{key === "tasks" && data.dashboard?.summary.tasks_due ? <span className="nav-count">{data.dashboard.summary.tasks_due}</span> : null}</a>)}
        </nav>
        <div className="sidebar-bottom">
          <div className="nav-caption">PERSONAL SPACE</div>
          <div className="space-selector"><div className="space-glyph"><House size={14} /></div><span>{data.space?.name ?? "My space"}</span><ChevronDown size={14} /></div>
          <Link href="/settings" onClick={() => setMobileNav(false)} className={`nav-item ${selectedSection === "settings" ? "active" : ""}`}><Settings2 size={16} /><span>Settings</span></Link>
          <div className="profile-row"><div className="avatar">{data.user?.display_name?.slice(0, 1).toUpperCase() ?? "F"}</div><div className="profile-copy"><strong>{data.user?.display_name ?? "Your profile"}</strong><span>{data.user?.email ?? "Personal account"}</span></div><button className="icon-button" onClick={onLogout} title="Sign out" aria-label="Sign out"><LogOut size={15} /></button></div>
        </div>
        <div className="sidebar-footer"><span className="status-dot" /> PRIVATE PERSONAL SPACE</div>
      </aside>
      <main className="main-area">
        <header className="topbar"><div className="mobile-brand"><button className="icon-button mobile-menu" onClick={() => setMobileNav(true)} aria-label="Open menu"><Menu size={19} /></button><span className="brand-name">flowops<span>.</span></span></div><div className="breadcrumbs"><span>My space</span><ChevronRight size={13} /><strong>{current.label}</strong></div><div className="top-actions">{selectedSection === "tasks" && <label className="search-box"><Search size={15} /><input ref={searchInput} aria-label="Search tasks" placeholder="Search tasks..." value={query} onChange={(event) => setQuery(event.target.value)} /><kbd>âŒ˜ K</kbd></label>}<button className="icon-button notification" aria-label="Notifications"><Bell size={16} /><i /></button><div className="top-avatar">{data.user?.display_name?.slice(0, 1).toUpperCase() ?? "F"}</div></div></header>
        <div className="page-wrap">
          {error && <div className="alert error-alert"><CircleHelp size={16} /><span>{error}</span><button onClick={refresh}>Retry</button></div>}
          {loading ? <Loading /> : <AppScreen key={`${selectedSection}:${newTaskRequested}`} section={selectedSection} data={data} refresh={refresh} query={query} onNewTask={requestNewTask} openNewTask={selectedSection === "tasks" && newTaskRequested} clearNewTask={() => setNewTaskRequested(false)} />}
          <footer className="page-footer"><span>FLOWOPS PERSONAL OS</span><span>One day at a time <span className="orange">âœ³</span></span></footer>
        </div>
      </main>
    </div>
  );
}

export function FlowOpsApp() {
  const pathname = usePathname();
  const section = pathname.split("/").filter(Boolean)[0] || "dashboard";
  return <AppRoot section={section} />;
}

