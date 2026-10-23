"use client";

import { useEffect, type ReactNode } from "react";
import { ArrowUpRight, LoaderCircle, Target, X } from "lucide-react";


export function prettyError(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong. Please try again.";
}

export function PageTitle({ eyebrow, title, description, action }: { eyebrow: string; title: string; description: string; action?: ReactNode }) {
  return <div className="page-heading"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>{action && <div className="heading-actions">{action}</div>}</div>;
}

export function Panel({ title, subtitle, action, children, className = "" }: { title: string; subtitle?: string; action?: ReactNode; children: ReactNode; className?: string }) {
  return <section className={`panel ${className}`}><div className="panel-heading"><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>{action}</div>{children}</section>;
}

export function Metric({ label, value, note, icon: Icon, tone = "orange", trend }: { label: string; value: string | number; note: string; icon: typeof Target; tone?: string; trend?: string }) {
  return <article className="metric-card"><div className="metric-top"><span>{label}</span><div className={`metric-icon ${tone}`}><Icon size={16} /></div></div><div className="metric-value">{value}</div><div className="metric-foot"><span>{note}</span>{trend && <span className="metric-trend"><ArrowUpRight size={13} />{trend}</span>}</div></article>;
}

export function Empty({ message }: { message: string }) { return <div className="empty-inline"><div className="empty-spark">✳</div><span>{message}</span></div>; }

export function Priority({ priority }: { priority: number }) { const names = ["", "HIGH", "MEDIUM", "LOW", "NONE"]; return <span className={`priority p${priority}`}>{names[priority] || "MEDIUM"}</span>; }

export function timezoneParts(value: Date, timezone: string): Record<string, string> {
  return Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: timezone, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" }).formatToParts(value).map(({ type, value: part }) => [type, part]));
}

export function dateInTimezone(timezone: string, instant = new Date()): string { const parts = timezoneParts(instant, timezone); return `${parts.year}-${parts.month}-${parts.day}`; }

export function formatTime(value: string, timezone: string): string { return new Date(value).toLocaleTimeString([], { timeZone: timezone, hour: "numeric", minute: "2-digit" }); }

export function dueLabel(value: string, timezone: string) { const date = new Date(value); const isToday = dateInTimezone(timezone) === dateInTimezone(timezone, date); return `${isToday ? "Today" : date.toLocaleDateString([], { timeZone: timezone, month: "short", day: "numeric" })} · ${formatTime(value, timezone)}`; }

export function toDateTimeLocal(value?: string | null, timezone = "UTC"): string { if (!value) return ""; const parts = timezoneParts(new Date(value), timezone); return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}`; }

export function dateTimeLocalToIso(value: string, timezone: string): string {
  const [date, time] = value.split("T"); const [year, month, day] = date.split("-").map(Number); const [hour, minute] = time.split(":").map(Number);
  const desired = Date.UTC(year, month - 1, day, hour, minute);
  let instant = desired;
  for (let attempt = 0; attempt < 3; attempt += 1) {
    const parts = timezoneParts(new Date(instant), timezone);
    const represented = Date.UTC(Number(parts.year), Number(parts.month) - 1, Number(parts.day), Number(parts.hour), Number(parts.minute), Number(parts.second));
    instant += desired - represented;
  }
  return new Date(instant).toISOString();
}

export function Loading() { return <div className="loading-state"><LoaderCircle className="spin" size={20} /><span>Loading your spaceâ€¦</span></div>; }

export function Modal({ title, children, onClose }: { title: string; children: ReactNode; onClose: () => void }) {
  useEffect(() => { const handler = (event: KeyboardEvent) => { if (event.key === "Escape") onClose(); }; window.addEventListener("keydown", handler); return () => window.removeEventListener("keydown", handler); }, [onClose]);
  return <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}><section className="modal-card" role="dialog" aria-modal="true" aria-labelledby="modal-title"><div className="modal-heading"><div><div className="eyebrow">FLOWOPS · PERSONAL SPACE</div><h2 id="modal-title">{title}</h2></div><button className="icon-button" onClick={onClose} aria-label="Close dialog"><X size={18}/></button></div>{children}</section></div>;
}
