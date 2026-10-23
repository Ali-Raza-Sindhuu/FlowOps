"use client";

import { Activity as ActivityIcon } from "lucide-react";
import type { Activity } from "@/lib/types";
import { PageTitle, Panel, Empty } from "@/components/ui";
import type { DataState } from "@/components/types";

export function ActivityScreen({ data }: { data: DataState }) {
  const grouped = data.activities.reduce<Record<string, Activity[]>>((groups, event) => { const key = new Date(event.created_at).toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" }); (groups[key] ??= []).push(event); return groups; }, {});
  return <><PageTitle eyebrow="A RECORD OF YOUR MOMENTUM" title="Activity" description="The small wins and meaningful changes, all in one timeline."/><div className="activity-layout"><Panel title="Recent activity" subtitle="Your latest actions in FlowOps" className="activity-panel">{data.activities.length ? Object.entries(grouped).map(([day, events]) => <div className="activity-day" key={day}><div className="activity-date-label">{day.toUpperCase()}</div>{events.map((event) => <div className="activity-row" key={event.id}><div className={`activity-glyph ${event.entity_type}`}><ActivityIcon size={15}/></div><div className="activity-body"><strong>{activityTitle(event)}</strong><span>{event.entity_type.replaceAll("_", " ")} · {event.action}</span></div><time>{new Date(event.created_at).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}</time></div>)}</div>) : <Empty message="Your activity will appear here as you make progress."/>}</Panel><Panel title="Your momentum" subtitle="A few numbers from the last 30 days"><div className="activity-metrics"><div><strong>{data.analytics?.tasks_completed ?? 0}</strong><span>Tasks completed</span></div><div><strong>{data.analytics?.tasks_created ?? 0}</strong><span>Tasks created</span></div><div><strong>{Math.round((data.analytics?.task_completion_rate ?? 0) * 100)}%</strong><span>Completion rate</span></div></div></Panel></div></>;
}

export function activityTitle(event: Activity) { const details = event.details as Record<string, unknown>; const title = details.title ?? details.name; if (typeof title === "string") return `${event.action === "created" ? "Created" : event.action === "completed" ? "Completed" : event.action === "updated" ? "Updated" : event.action} “${title}”`; return `${event.action[0]?.toUpperCase()}${event.action.slice(1)} a ${event.entity_type.replaceAll("_", " ")}`; }
