"use client";

import { useEffect, useState, type FormEvent } from "react";
import { ArrowRight, Banknote } from "lucide-react";
import { api } from "@/lib/api";
import type { Refresh } from "@/lib/data";
import { navigate } from "@/lib/navigation";
import type { Account, Allocation } from "@/lib/types";
import { Modal, currencyOf, dateInTimezone, formatMoney, prettyError } from "@/components/ui";
import type { DataState } from "@/components/types";

/** Share of every income that goes straight to savings ("pay yourself first"), in percent. */
export function savingsRate(preferences?: Record<string, unknown> | null): number {
  const value = Number(preferences?.["savings_rate"]);
  return Number.isFinite(value) && value > 0 && value <= 100 ? value : 0;
}

export function savingsWallets(data: DataState): Account[] {
  return (data.accountSummary?.accounts ?? []).filter((account) => account.is_savings);
}

/**
 * Put money into savings: moves it into a savings wallet (when it comes from another account)
 * and fills goals in priority order. Returns the split, or throws with the server's message.
 */
export function moveToSavings(spaceId: string, values: {
  amount: number; happened_on: string; from_account_id?: string | null; to_account_id: string; note?: string | null; preview?: boolean;
}): Promise<Allocation> {
  const from = values.from_account_id && values.from_account_id !== values.to_account_id ? values.from_account_id : null;
  return api.post<Allocation>(`/spaces/${spaceId}/savings/allocate`, { ...values, from_account_id: from });
}

/** "Rs 300 to Trip, Rs 200 to Gift": the split in one line. */
export function splitLine(result: Allocation, currency: string): string {
  const parts = result.allocations.map((item) => `${formatMoney(item.amount, currency)} to ${item.title}`);
  if (result.unassigned > 0) parts.push(`${formatMoney(result.unassigned, currency)} kept in the wallet`);
  return parts.join(", ");
}

export function MoveToSavingsDialog({ data, refresh, amount: start, title = "Move to savings", note, onClose }: {
  data: DataState; refresh: Refresh; amount?: number; title?: string; note?: string; onClose: () => void;
}) {
  const spaceId = data.space?.id ?? "";
  const currency = currencyOf(data.user?.preferences);
  const today = dateInTimezone(data.user?.timezone || "UTC");
  const wallets = savingsWallets(data);
  const sources = (data.accountSummary?.accounts ?? []).filter((account) => !account.is_savings);
  const richest = [...sources].sort((a, b) => b.balance - a.balance)[0];
  const [amount, setAmount] = useState(start ? String(Math.round(start * 100) / 100) : "");
  const [from, setFrom] = useState(richest?.id ?? "");
  const [to, setTo] = useState(wallets[0]?.id ?? "");
  const [preview, setPreview] = useState<Allocation | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const value = Number(amount);
  const source = sources.find((account) => account.id === from);

  // The split is worked out by the server as the amount changes, so it always matches what saving will do.
  useEffect(() => {
    if (!to || !(value > 0)) return;
    let live = true;
    const timer = window.setTimeout(() => {
      moveToSavings(spaceId, { amount: value, happened_on: today, to_account_id: to, preview: true })
        .then((result) => { if (live) setPreview(result); })
        .catch(() => { if (live) setPreview(null); });
    }, 250);
    return () => { live = false; window.clearTimeout(timer); };
  }, [spaceId, value, to, today]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true); setError("");
    try {
      await moveToSavings(spaceId, { amount: value, happened_on: today, from_account_id: from || null, to_account_id: to, note: note ?? null });
      await refresh(["savings", "accounts"]);
      onClose();
    } catch (reason) { setError(prettyError(reason)); } finally { setBusy(false); }
  }

  if (!wallets.length) return <Modal title={title} onClose={onClose}>
    <div className="modal-body savings-setup">
      <span className="savings-setup-icon"><Banknote size={22}/></span>
      <p>Choose which of your wallets holds your savings. Open a wallet on the Banks page, edit it and turn on <strong>Savings wallet</strong>.</p>
      <div className="form-actions"><button className="secondary-button" onClick={onClose}>Cancel</button><button className="primary-button" onClick={() => { onClose(); navigate("/banks"); }}>Go to Banks <ArrowRight size={15}/></button></div>
    </div>
  </Modal>;

  const shown = value > 0 ? preview : null;
  return <Modal title={title} onClose={onClose}>
    <form className="entity-form" onSubmit={submit}>
      <div className="transfer-pair">
        <label>From<select value={from} onChange={(event) => setFrom(event.target.value)}>
          <option value="">Already in the wallet</option>
          {sources.map((account) => <option key={account.id} value={account.id}>{account.name} · {formatMoney(account.balance, currency)}</option>)}
        </select></label>
        <ArrowRight className="transfer-arrow" size={16}/>
        <label>To<select value={to} onChange={(event) => setTo(event.target.value)}>
          {wallets.map((account) => <option key={account.id} value={account.id}>{account.name} · {formatMoney(account.balance, currency)}</option>)}
        </select></label>
      </div>
      <label>Amount ({currency})<input required type="number" min="0.01" step="0.01" inputMode="decimal" value={amount} onChange={(event) => setAmount(event.target.value)} autoFocus/>
        {source && value > source.balance ? <small className="warn-text">More than {source.name} holds ({formatMoney(source.balance, currency)}).</small> : null}</label>
      <div className="split-preview" aria-live="polite">
        <span className="field-label">Goes to your goals in priority order</span>
        {shown ? <ol>
          {shown.allocations.map((item) => <li key={item.goal_id}><span>{item.title}</span><strong>{formatMoney(item.amount, currency)}</strong></li>)}
          {shown.unassigned > 0 && <li className="split-rest"><span>Kept in the wallet, no goal needs it</span><strong>{formatMoney(shown.unassigned, currency)}</strong></li>}
        </ol> : <p>Enter an amount to see the split.</p>}
      </div>
      {error && <div className="form-error">{error}</div>}
      <div className="form-actions"><button type="button" className="secondary-button" onClick={onClose}>Cancel</button><button className="primary-button" disabled={busy || !(value > 0) || !to}>{busy ? "Moving…" : `Move ${value > 0 ? formatMoney(value, currency) : ""} to savings`}</button></div>
    </form>
  </Modal>;
}
