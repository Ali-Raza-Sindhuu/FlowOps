import type { Activity, AnalyticsSummary, Area as AreaModel, Dashboard, Goal, Habit, HabitLog, ScheduleEntry, Space, Task, User, WeeklyAnalytics } from "@/lib/types";

export type DataState = {
  user: User | null; space: Space | null; areas: AreaModel[]; goals: Goal[]; tasks: Task[];
  habits: Habit[]; logs: HabitLog[]; schedules: ScheduleEntry[]; activities: Activity[];
  dashboard: Dashboard | null; weekly: WeeklyAnalytics | null; analytics: AnalyticsSummary | null;
};
