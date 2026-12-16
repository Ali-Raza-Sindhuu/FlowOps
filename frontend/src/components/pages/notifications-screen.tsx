"use client";

import { useEffect, useState } from "react";
import { ArrowRight, BellOff, Check, Banknote, X } from "lucide-react";
import { api } from "@/lib/api";
import type { Refresh } from "@/lib/data";
import type { AppNotification, NotificationAction } from "@/lib/types";
import { Empty, PageTitle, currencyOf, formatFullDay, formatMoney, prettyError } from "@/components/ui";
import type { DataState } from "@/components/types";

const STATUS_LABEL: Record<NotificationAction["status"], string> = {
  pending: "Waiting", done: "Moved", dismissed: "Skipped", expired: "Replaced by a newer suggestion",
};

export function NotificationsScreen({ data, refresh }: { data: DataState; refresh: Refresh }) {
  const spaceId = data.space?.id;
  const currency = currencyOf(data.user?.preferences);
  const feed = data.notifications;
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  // Opening the page counts as reading what is on it.
  const unread = feed?.unread ?? 0;
  useEffect(() => {
    if (!spaceId || !unread) return;
    void api.post(`/spaces/${spaceId}/notifications/read`).then(() => refresh(["notifications"])).catch(() => undefined);
  }, [spaceId, unread, refresh]);

  async function run(key: string, call: () => Promise<unknown>, done: string) {
    setBusy(key); setError(""); setNotice("");
    try { await call(); setNotice(done); }
    catch (reason) { setError(prettyError(reason)); }
    finally { await refresh(["notifications", "accounts", "savings"]); setBusy(null); }
  }

  const confirm = (action: NotificationAction) => run(action.id,
    () => api.post(`/spaces/${spaceId}/notification-actions/${action.id}/confirm`),
    `Moved ${action.from_name} to ${action.to_name}.`);
  const dismiss = (action: NotificationAction) => run(action.id,
    () => api.post(`/spaces/${spaceId}/notification-actions/${action.id}/dismiss`), `Skipped ${action.from_name}.`);
  const confirmAll = (item: AppNotification) => run(item.id,
    () => api.post(`/spaces/${spaceId}/notifications/${item.id}/confirm-all`), "Moved everything that was waiting.");

  return <>
    <PageTitle title="Notifications" description="Moves to savings waiting for you to confirm. Nothing moves until you do."/>
    {error && <div className="form-error inline-error">{error}</div>}
    {notice && <div className="form-success inline-success"><Check size={15}/>{notice}</div>}

    {feed?.items.length ? <div className="notice-list">{feed.items.map((item) => {
      const waiting = item.actions.filter((action) => action.status === "pending");
      const total = waiting.reduce((sum, action) => sum + action.amount, 0);
      return <section className={`notice-card ${waiting.length ? "has-waiting" : ""}`} key={item.id}>
        <div className="notice-head">
          <span className="notice-icon"><Banknote size={18}/></span>
          <div>
            <h2>{item.title}</h2>
            <p>{formatFullDay(item.day)}{item.body ? `. ${item.body}` : ""}</p>
          </div>
          {waiting.length > 1 && <button className="save-button" disabled={busy !== null} onClick={() => void confirmAll(item)}>
            <Check size={15}/> {busy === item.id ? "Moving…" : `Confirm all, ${formatMoney(total, currency)}`}</button>}
        </div>
        <ul className="notice-actions">{item.actions.map((action) => <li key={action.id} className={`notice-action is-${action.status}`}>
          <span className="notice-route">{action.from_name} <ArrowRight size={14}/> {action.to_name}</span>
          <span className="notice-amount">{formatMoney(action.amount, currency)}</span>
          {action.status === "pending"
            ? <span className="notice-buttons">
              <button className="secondary-button" disabled={busy !== null} onClick={() => void dismiss(action)}><X size={14}/> Skip</button>
              <button className="save-button" disabled={busy !== null} onClick={() => void confirm(action)}><Check size={14}/> {busy === action.id ? "Moving…" : "Confirm"}</button>
            </span>
            : <span className="notice-status">{STATUS_LABEL[action.status]}</span>}
        </li>)}</ul>
      </section>;
    })}</div> : <div className="notice-empty"><BellOff size={22}/><Empty message="Nothing to confirm. After midnight, the money your accounts hold is suggested here as moves to your savings wallet."/></div>}
  </>;
}
