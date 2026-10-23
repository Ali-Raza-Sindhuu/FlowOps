"use client";

import { useRouter } from "next/navigation";
import { ArrowRight, BarChart3, Check, CheckCircle2, ListTodo, Plus, Sparkles, Target, Zap } from "lucide-react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis } from "recharts";
import { api } from "@/lib/api";
import type { Habit, Task } from "@/lib/types";
import { PageTitle, Panel, Metric, Empty, Priority, formatTime, dueLabel } from "@/components/ui";
import type { DataState } from "@/components/types";

export function DashboardScreen({ data, refresh, onNewTask }: { data: DataState; refresh: () => void; onNewTask: () => void }) {
  const router = useRouter();
  const dashboard = data.dashboard;
  const week = data.weekly;
  const tasks = dashboard?.tasks ?? [];
  const habits = dashboard?.habits ?? [];
  const completedIds = new Set(dashboard?.completed_tasks.map((task) => task.id) ?? []);
  const habitDone = new Set((dashboard?.habit_logs ?? []).filter((log) => log.status === "completed").map((log) => log.habit_id));
  const progress = (dashboard?.summary.tasks_due ?? 0) + (dashboard?.summary.habits_scheduled ?? 0);
  const done = (dashboard?.summary.tasks_completed ?? 0) + (dashboard?.summary.habits_completed ?? 0);
  const completion = progress ? Math.min(100, Math.round(done / progress * 100)) : 0;
  const chartData = week?.days.map((day) => ({ day: new Date(`${day.date}T12:00:00`).toLocaleDateString(undefined, { weekday: "short" }), done: day.tasks_completed })) ?? [];
  const toggleTask = async (task: Task) => {
    await api.post(`/spaces/${data.space!.id}/tasks/${task.id}/${task.status === "completed" ? "reopen" : "complete"}`); refresh();
  };
  const checkHabit = async (habit: Habit) => { await api.post(`/spaces/${data.space!.id}/habits/${habit.id}/check-ins`, { status: "completed" }); refresh(); };
  const date = dashboard?.date ? new Date(`${dashboard.date}T12:00:00`) : new Date();
  return <>
    <PageTitle eyebrow={`${date.toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" }).toUpperCase()} · YOUR PERSONAL SPACE`} title={`Good ${new Date().getHours() < 12 ? "morning" : new Date().getHours() < 17 ? "afternoon" : "evening"}, ${data.user?.display_name?.split(" ")[0] ?? "there"}.`} description="A clear view of what you’re building, and what matters today." action={<><button className="secondary-button" onClick={() => router.push("/analytics")}><BarChart3 size={15} /> View insights</button><button className="primary-button" onClick={onNewTask}><Plus size={16} /> New task</button></>} />
    <div className="metric-grid"><Metric label="OPEN TASKS" value={data.tasks.filter((task) => !["completed", "cancelled"].includes(task.status)).length} note="Across your life areas" icon={ListTodo} trend="Keep moving"/><Metric label="GOALS IN MOTION" value={data.goals.filter((goal) => goal.status === "active").length} note="A little progress each day" icon={Target} tone="green"/><Metric label="HABIT CONSISTENCY" value={`${Math.round((week?.habit_consistency ?? 0) * 100)}%`} note="This week" icon={Zap} tone="blue"/><Metric label="DONE TODAY" value={done} note={`${completion}% of today's plan`} icon={CheckCircle2} tone="violet"/></div>
    <div className="dashboard-grid">
      <Panel className="focus-panel" title="Your week, in focus" subtitle="Completed tasks · last 7 days" action={<button className="text-button" onClick={() => router.push("/analytics")}>Full report <ArrowRight size={14}/></button>}>
        <div className="chart-wrap">{chartData.length ? <ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData} margin={{ top: 12, right: 8, left: -22, bottom: 0 }}><defs><linearGradient id="focusFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#f05224" stopOpacity={0.25}/><stop offset="95%" stopColor="#f05224" stopOpacity={0.01}/></linearGradient></defs><CartesianGrid stroke="#262626" vertical={false}/><XAxis dataKey="day" tickLine={false} axisLine={false} tick={{ fill: "#737373", fontSize: 11 }}/><Tooltip contentStyle={{ background: "#171717", border: "1px solid #353535", borderRadius: 8, color: "#fff", fontSize: 12 }} cursor={{ stroke: "#414141", strokeDasharray: "3 3" }}/><Area type="monotone" dataKey="done" name="Tasks completed" stroke="#ed4a1d" strokeWidth={2} fill="url(#focusFill)" activeDot={{ r: 4, fill: "#ff5c32", stroke: "#171717", strokeWidth: 2 }}/></AreaChart></ResponsiveContainer> : <Empty message="Your weekly activity will appear here."/>}</div>
        <div className="chart-summary"><div><span className="summary-square"/><strong>{week?.tasks_completed ?? 0}</strong><span>tasks completed this week</span></div><span className="summary-divider"/><div><strong>{Math.round((week?.habit_consistency ?? 0) * 100)}%</strong><span>habit consistency</span></div></div>
      </Panel>
      <Panel title="Today's progress" subtitle="Small steps add up" className="progress-panel" action={<span className="date-pill"><span className="status-dot"/> LIVE</span>}>
        <div className="progress-ring-wrap"><div className="progress-ring" style={{ "--progress": `${completion}%` } as React.CSSProperties}><div><strong>{completion}<small>%</small></strong><span>complete</span></div></div><div className="ring-label"><span className="legend-dot orange-dot"/>Tasks <strong>{dashboard?.summary.tasks_completed ?? 0}<i>/{dashboard?.summary.tasks_due ?? 0}</i></strong></div><div className="ring-label"><span className="legend-dot green-dot"/>Habits <strong>{dashboard?.summary.habits_completed ?? 0}<i>/{dashboard?.summary.habits_scheduled ?? 0}</i></strong></div></div>
        <div className="progress-note"><Sparkles size={14}/><span>{completion >= 75 ? "You’re building real momentum." : completion > 0 ? "Keep your focus on the next small win." : "Start with one small thing today."}</span></div>
      </Panel>
      <Panel title="Today’s tasks" subtitle={`${tasks.length} on your plate`} action={<button className="text-button" onClick={() => router.push("/tasks")}>View all <ArrowRight size={14}/></button>} className="tasks-panel">
        {tasks.length ? <div className="compact-list">{tasks.slice(0, 5).map((task) => <div className="compact-row" key={task.id}><button className={`check-button ${completedIds.has(task.id) ? "checked" : ""}`} onClick={() => void toggleTask(task)} aria-label={task.status === "completed" ? "Reopen task" : "Complete task"}>{completedIds.has(task.id) ? <Check size={12}/> : null}</button><div className="compact-main"><strong className={completedIds.has(task.id) ? "strike" : ""}>{task.title}</strong><span>{task.due_at ? dueLabel(task.due_at, data.user?.timezone ?? "UTC") : "No due date"}</span></div><Priority priority={task.priority}/></div>)}</div> : <Empty message="No tasks due today. Take a breath, or add a task."/>}
      </Panel>
      <Panel title="Daily rituals" subtitle="Show up for yourself" action={<button className="text-button" onClick={() => router.push("/habits")}>Habits <ArrowRight size={14}/></button>} className="habits-panel">
        {habits.length ? <div className="compact-list">{habits.slice(0, 5).map((habit) => <div className="compact-row" key={habit.id}><button className={`check-button ${habitDone.has(habit.id) ? "checked green-check" : ""}`} onClick={() => !habitDone.has(habit.id) && void checkHabit(habit)} aria-label="Complete habit">{habitDone.has(habit.id) ? <Check size={12}/> : null}</button><div className="compact-main"><strong>{habit.name}</strong><span>{habit.recurrence === "daily" ? "Every day" : "Weekly routine"}</span></div><span className="habit-done-label">{habitDone.has(habit.id) ? "DONE" : "TODAY"}</span></div>)}</div> : <Empty message="Create a routine to make consistency easier."/>}
      </Panel>
      <Panel title="Goals in motion" subtitle="Your next milestones" action={<button className="text-button" onClick={() => router.push("/goals")}>All goals <ArrowRight size={14}/></button>} className="goals-panel">
        {data.goals.filter((goal) => goal.status === "active").slice(0, 4).map((goal) => { const amount = goal.target_value ? Math.min(100, (goal.current_value / goal.target_value) * 100) : null; return <div className="goal-progress-row" key={goal.id}><div className="goal-row-head"><strong>{goal.title}</strong><span>{amount === null ? "IN MOTION" : `${Math.round(amount)}%`}</span></div><div className="thin-progress"><i style={{ width: `${amount ?? 0}%` }}/></div></div>; })}
        {!data.goals.length && <Empty message="Your next big thing starts with a goal."/>}
      </Panel>
      <Panel title="On the calendar" subtitle="Next up in your day" action={<button className="text-button" onClick={() => router.push("/calendar")}>Open calendar <ArrowRight size={14}/></button>} className="schedule-panel">
        {dashboard?.scheduled.length ? <div className="compact-list">{dashboard.scheduled.slice(0, 4).map((entry) => <div className="schedule-row" key={entry.id}><div className="schedule-time">{formatTime(entry.starts_at, data.user?.timezone ?? "UTC")}</div><div className="schedule-mark"/><div className="schedule-copy"><strong>{entry.title}</strong><span>{formatTime(entry.starts_at, data.user?.timezone ?? "UTC")} — {formatTime(entry.ends_at, data.user?.timezone ?? "UTC")}</span></div></div>)}</div> : <Empty message="Your calendar has room for what matters."/>}
      </Panel>
    </div>
  </>;
}
