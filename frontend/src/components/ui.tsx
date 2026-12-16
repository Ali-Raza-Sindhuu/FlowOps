"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { ArrowLeft, ArrowUpRight, LoaderCircle, Target } from "lucide-react";


export function prettyError(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong. Please try again.";
}

export function PageTitle({ eyebrow, title, description, action }: { eyebrow?: string; title: string; description: string; action?: ReactNode }) {
  return <div className="page-heading"><div>{eyebrow && <div className="eyebrow">{eyebrow}</div>}<h1>{title}</h1><p>{description}</p></div>{action && <div className="heading-actions">{action}</div>}</div>;
}

export function Panel({ title, subtitle, action, children, className = "" }: { title: string; subtitle?: string; action?: ReactNode; children: ReactNode; className?: string }) {
  return <section className={`panel ${className}`}><div className="panel-heading"><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>{action}</div>{children}</section>;
}

export function Metric({ label, value, note, icon: Icon, tone = "orange", trend }: { label: string; value: string | number; note: string; icon: typeof Target; tone?: string; trend?: string }) {
  return <article className="metric-card"><div className="metric-top"><span>{label}</span><div className={`metric-icon ${tone}`}><Icon size={16} /></div></div><div className="metric-value">{value}</div><div className="metric-foot"><span>{note}</span>{trend && <span className="metric-trend"><ArrowUpRight size={13} />{trend}</span>}</div></article>;
}

export function Empty({ message }: { message: string }) { return <div className="empty-inline"><div className="empty-spark">✳</div><span>{message}</span></div>; }


export function timezoneParts(value: Date, timezone: string): Record<string, string> {
  return Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: timezone, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" }).formatToParts(value).map(({ type, value: part }) => [type, part]));
}

export function dateInTimezone(timezone: string, instant = new Date()): string { const parts = timezoneParts(instant, timezone); return `${parts.year}-${parts.month}-${parts.day}`; }





/**
 * Mounts heavy children (charts) one frame after the page paints, so switching sections shows
 * the new page at once and the chart fades in a moment later instead of blocking the click.
 */
export function Deferred({ children }: { children: ReactNode }) {
  const [ready, setReady] = useState(false);
  useEffect(() => {
    let timer = 0;
    const frame = requestAnimationFrame(() => { timer = window.setTimeout(() => setReady(true), 0); });
    return () => { cancelAnimationFrame(frame); clearTimeout(timer); };
  }, []);
  return ready ? <div className="deferred-in">{children}</div> : null;
}

export function Loading() { return <div className="loading-state"><LoaderCircle className="spin" size={20} /><span>Loading your space…</span></div>; }

/**
 * A form shown as its own page: it covers the content area (the sidebar and top bar stay), with a
 * way back to the page it came from. Escape also goes back.
 */
export function Modal({ title, children, onClose }: { title: string; children: ReactNode; onClose: () => void }) {
  const heading = useRef<HTMLHeadingElement>(null);
  // The page sits inside the main area, so it scrolls on its own and the screen behind stays put.
  // Forms only open in the browser (after the app has loaded), so the area is always there.
  const [host] = useState(() => typeof document === "undefined" ? null : document.querySelector<HTMLElement>(".main-area"));
  useEffect(() => {
    const handler = (event: KeyboardEvent) => { if (event.key === "Escape") onClose(); };
    window.addEventListener("keydown", handler);
    document.documentElement.classList.add("form-open");
    return () => { window.removeEventListener("keydown", handler); document.documentElement.classList.remove("form-open"); };
  }, [onClose]);
  useEffect(() => { heading.current?.focus(); }, [host]);
  if (!host) return null;
  return createPortal(<section className="form-page" role="region" aria-labelledby="form-page-title">
    <div className="form-page-inner">
      <button type="button" className="back-button" onClick={onClose}><ArrowLeft size={16}/> Back</button>
      <h1 id="form-page-title" ref={heading} tabIndex={-1}>{title}</h1>
      <div className="form-page-card">{children}</div>
    </div>
  </section>, host);
}

export const CURRENCIES = [
  { code: "PKR", label: "Pakistani Rupee (Rs)" },
  { code: "USD", label: "US Dollar ($)" },
  { code: "EUR", label: "Euro (€)" },
  { code: "GBP", label: "British Pound (£)" },
  { code: "AED", label: "UAE Dirham (د.إ)" },
  { code: "SAR", label: "Saudi Riyal (﷼)" },
  { code: "INR", label: "Indian Rupee (₹)" },
  { code: "CAD", label: "Canadian Dollar (C$)" },
  { code: "AUD", label: "Australian Dollar (A$)" },
];

export const DEFAULT_CURRENCY = "PKR";

export function currencyOf(preferences?: Record<string, unknown> | null): string {
  const value = preferences?.["currency"];
  return typeof value === "string" && value.length === 3 ? value.toUpperCase() : DEFAULT_CURRENCY;
}

// Building an Intl formatter is far slower than using one, and pages format hundreds of values
// per render (table rows, metrics, chart ticks), so each distinct formatter is made once.
const moneyFormats = new Map<string, Intl.NumberFormat>();
function moneyFormat(currency: string, compact: boolean, fraction: number): Intl.NumberFormat {
  const key = `${currency}|${compact}|${fraction}`;
  let format = moneyFormats.get(key);
  if (!format) {
    format = new Intl.NumberFormat(undefined, {
      style: "currency", currency, currencyDisplay: "narrowSymbol",
      notation: compact ? "compact" : "standard", maximumFractionDigits: fraction,
    });
    moneyFormats.set(key, format);
  }
  return format;
}

export function formatMoney(amount: number, currency = DEFAULT_CURRENCY, compact = false): string {
  const useCompact = compact && Math.abs(amount) >= 10000;
  try {
    return moneyFormat(currency, useCompact, compact || Number.isInteger(amount) ? 0 : 2).format(amount);
  } catch {
    return `${currency} ${amount.toLocaleString()}`;
  }
}

const shortDay = new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric" });
const fullDay = new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", year: "numeric" });

export function formatDay(value: string): string {
  return shortDay.format(new Date(`${value}T12:00:00`));
}

export function formatFullDay(value: string): string {
  return fullDay.format(new Date(`${value}T12:00:00`));
}

/** Chart tooltip styling; colours come from the theme so charts follow light and night mode. */
export const CHART_TOOLTIP = {
  background: "var(--chart-tip-bg)", border: "none", borderRadius: 14, fontFamily: "Manrope, sans-serif",
  color: "var(--text)", fontSize: 14, boxShadow: "0 8px 24px rgba(0,0,0,.18)",
};

/** The one accent: dark orange. Everything else is black, white and the background. */
export const ACCENT = "#c8460e";
/** Tones for telling items apart without adding colours: orange, then ink at falling strengths. */
export const CATEGORY_COLORS = ["var(--accent)", "var(--ink-1)", "var(--ink-3)", "var(--accent-soft)", "var(--ink-2)", "var(--ink-4)"];
/** A light tint of any colour, CSS variables included. */
export function soft(color: string, percent: number): string {
  return `color-mix(in srgb, ${color} ${percent}%, transparent)`;
}
