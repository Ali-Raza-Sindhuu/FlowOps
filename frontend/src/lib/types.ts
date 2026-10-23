export type User = {
  id: string;
  email: string;
  display_name: string;
  timezone: string;
  preferences: Record<string, unknown>;
};

export type Session = {
  access_token: string;
  refresh_token: string;
  user?: User;
  space_id?: string;
};

export type Space = { id: string; name: string; kind: "personal" | "shared" };
export type Area = { id: string; name: string; slug: string; icon?: string | null; sort_order: number };
export type Goal = {
  id: string; title: string; description?: string | null; status: string;
  target_date?: string | null; target_value?: number | null; current_value: number;
  unit?: string | null; life_area_id?: string | null;
};
export type Milestone = { id: string; title: string; due_date?: string | null; completed_at?: string | null };
export type Task = {
  id: string; title: string; description?: string | null; status: string; priority: number;
  due_at?: string | null; completed_at?: string | null; goal_id?: string | null; life_area_id?: string | null;
};
export type Habit = {
  id: string; name: string; recurrence: "daily" | "weekly"; weekdays: number[];
  life_area_id?: string | null;
};
export type HabitLog = { id: string; habit_id: string; local_date: string; status: "completed" | "skipped"; note?: string | null };
export type ScheduleEntry = {
  id: string; title: string; task_id?: string | null; starts_at: string; ends_at: string;
  timezone: string; notes?: string | null;
};
export type Activity = {
  id: string; entity_type: string; entity_id: string; action: string;
  details: Record<string, unknown>; created_at: string;
};
export type Dashboard = {
  date: string; tasks: Task[]; overdue_tasks: Task[]; scheduled: ScheduleEntry[];
  habits: Habit[]; habit_logs: HabitLog[]; completed_tasks: Task[];
  goal_highlights: { id: string; title: string; progress: number | null; target_date?: string | null }[];
  summary: { tasks_due: number; tasks_completed: number; habits_completed: number; habits_scheduled: number };
};
export type WeeklyAnalytics = {
  week_start: string; days: { date: string; tasks_completed: number }[];
  tasks_completed: number; habit_check_ins_completed: number; habit_occurrences_scheduled: number;
  habit_consistency: number; goal_progress: { goal_id: string; title: string; progress: number | null }[];
};
export type AnalyticsSummary = {
  days: number; tasks_created: number; tasks_completed: number; task_completion_rate: number;
  goal_progress: { goal_id: string; title: string; progress: number | null }[]; activity: Activity[];
};

export type Section = "dashboard" | "areas" | "goals" | "tasks" | "habits" | "calendar" | "activity" | "analytics" | "settings";
