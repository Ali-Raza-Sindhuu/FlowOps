"use client";

import { memo } from "react";
import { BanksScreen } from "@/components/pages/banks-screen";
import { CategoriesScreen } from "@/components/pages/categories-screen";
import { NotificationsScreen } from "@/components/pages/notifications-screen";
import { DashboardScreen } from "@/components/pages/dashboard-screen";
import { ExpensesScreen } from "@/components/pages/expenses-screen";
import { IncomeScreen } from "@/components/pages/income-screen";
import { SavingsScreen } from "@/components/pages/savings-screen";
import { ProfileScreen, SettingsScreen } from "@/components/pages/settings-screen";
import type { DataState } from "@/components/types";
import type { Refresh } from "@/lib/data";
import type { Section } from "@/lib/types";

type Props = { section: Section; data: DataState; refresh: Refresh; query: string; composing: boolean; onComposed: () => void };

// Memoised so shell-only changes (menu, typing in search on other screens) do not redraw the page.
export const AppScreen = memo(function AppScreen({ section, data, refresh, query, composing, onComposed }: Props) {
  switch (section) {
    case "expenses": return <ExpensesScreen data={data} refresh={refresh} query={query} composing={composing} onComposed={onComposed} />;
    case "banks": return <BanksScreen data={data} refresh={refresh} />;
    case "income": return <IncomeScreen data={data} refresh={refresh} />;
    case "savings": return <SavingsScreen data={data} refresh={refresh} />;
    case "notifications": return <NotificationsScreen data={data} refresh={refresh} />;
    case "categories": return <CategoriesScreen data={data} refresh={refresh} />;
    case "profile": return <ProfileScreen data={data} refresh={refresh} />;
    case "settings": return <SettingsScreen data={data} refresh={refresh} />;
    default: return <DashboardScreen data={data} refresh={refresh} />;
  }
});
