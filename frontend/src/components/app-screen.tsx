"use client";

import { useRouter } from "next/navigation";
import { DashboardScreen } from "@/components/pages/dashboard-screen";
import { AreasScreen } from "@/components/pages/areas-screen";
import { GoalsScreen } from "@/components/pages/goals-screen";
import { TasksScreen } from "@/components/pages/tasks-screen";
import { HabitsScreen } from "@/components/pages/habits-screen";
import { CalendarScreen } from "@/components/pages/calendar-screen";
import { ActivityScreen } from "@/components/pages/activity-screen";
import { AnalyticsScreen } from "@/components/pages/analytics-screen";
import { SettingsScreen } from "@/components/pages/settings-screen";
import { Loading } from "@/components/ui";
import type { DataState } from "@/components/types";
import type { Section } from "@/lib/types";

export function AppScreen({ section, data, refresh, query, onNewTask, openNewTask, clearNewTask }: { section: Section; data: DataState; refresh: () => void; query: string; onNewTask: () => void; openNewTask: boolean; clearNewTask: () => void }) {
  const router = useRouter();
  switch (section) {
    case "dashboard": return <DashboardScreen data={data} refresh={refresh} onNewTask={onNewTask} />;
    case "areas": return <AreasScreen data={data} refresh={refresh} />;
    case "goals": return <GoalsScreen data={data} refresh={refresh} />;
    case "tasks": return <TasksScreen data={data} refresh={refresh} query={query} openNewTask={openNewTask} clearNewTask={clearNewTask} />;
    case "habits": return <HabitsScreen data={data} refresh={refresh} />;
    case "calendar": return <CalendarScreen data={data} refresh={refresh} />;
    case "activity": return <ActivityScreen data={data} />;
    case "analytics": return <AnalyticsScreen data={data} />;
    case "settings": return <SettingsScreen data={data} refresh={refresh} />;
    default: router.replace("/dashboard"); return <Loading />;
  }
}
