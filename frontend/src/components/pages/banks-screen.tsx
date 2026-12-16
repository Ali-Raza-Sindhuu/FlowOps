"use client";

import { useEffect, useMemo, useState, type FormEvent } from "react";
import {
  ArrowDownLeft, ArrowLeftRight, ArrowRight, ArrowUpRight, History, Landmark, Pencil, Plus,
  Trash2, Banknote,
} from "lucide-react";
import { ACCOUNT_KINDS, ACCOUNT_SUGGESTIONS, AccountIcon, accountColor } from "@/components/accounts";
import {
  Empty, Modal, PageTitle, Panel, currencyOf, dateInTimezone, formatFullDay,
  formatMoney, prettyError, soft } from "@/components/ui";
import type { DataState } from "@/components/types";
import { api } from "@/lib/api";
import type { Refresh } from "@/lib/data";
import type { Account, AccountEntry, AccountKind } from "@/lib/types";

type Draft = { name: string; kind: AccountKind };

export function BanksScreen({ data, refresh }: { data: DataState; refresh: Refresh }) {
  const spaceId = data.space?.id;
  const currency = currencyOf(data.user?.preferences);
  const today = dateInTimezone(data.user?.timezone || "UTC");
  const summary = data.accountSummary;
  const accounts = useMemo(() => summary?.accounts ?? [], [summary]);
  const [editing, setEditing] = useState<Account | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [moving, setMoving] = useState<{ from?: string; to?: string } | null>(null);
  const [viewing, setViewing] = useState<Account | null>(null);
  const [error, setError] = useState("");
  const [confirming, setConfirming] = useState<string | null>(null);

  const total = summary?.total_balance ?? 0;
  const positive = accounts.filter((account) => account.balance > 0);
  const positiveTotal = positive.reduce((sum, account) => sum + account.balance, 0);
  const suggestions = ACCOUNT_SUGGESTIONS.filter((item) => !accounts.some((account) => account.name.toLowerCase() === item.name.toLowerCase()));
  const nameOf = (id: string) => accounts.find((account) => account.id === id)?.name ?? "Archived account";
  const indexOf = (id: string) => accounts.findIndex((account) => account.id === id);

  function startNew(preset?: Draft) {
    setEditing(null);
    setDraft(preset ?? { name: "", kind: "bank" });
  }

  async function archive(account: Account) {
    // An account that still holds money asks once more, inline, before it is archived.
    if (account.balance !== 0 && confirming !== account.id) { setConfirming(account.id); return; }
    setConfirming(null);
    try { await api.delete(`/spaces/${spaceId}/accounts/${account.id}`); await refresh(["accounts"]); }
    catch (reason) { setError(prettyError(reason)); }
  }

  async function removeTransfer(id: string) {
    try { await api.delete(`/spaces/${spaceId}/transfers/${id}`); await refresh(["accounts"]); }
    catch (reason) { setError(prettyError(reason)); }
  }

  return <>
    <PageTitle eyebrow="WHERE YOUR MONEY LIVES" title="Banks" description="Every bank and wallet in one place — what each holds, what came in, what went out."
      action={<>
        <button className="secondary-button" disabled={accounts.length < 2} title={accounts.length < 2 ? "Add two accounts to move money between them" : undefined} onClick={() => setMoving({})}><ArrowLeftRight size={15}/> Move money</button>
        <button className="primary-button" onClick={() => startNew()}><Plus size={16}/> Add bank</button>
      </>}/>
    {error && <div className="form-error inline-error">{error}</div>}

    <section className="bank-hero">
      <div className="bank-hero-top">
        <div>
          <div className="eyebrow">ALL YOUR MONEY, ACROSS {accounts.length} {accounts.length === 1 ? "ACCOUNT" : "ACCOUNTS"}</div>
          <div className="bank-hero-total">{formatMoney(total, currency)}</div>
          <p>{summary?.opening_total ? `You started with ${formatMoney(summary.opening_total, currency)} already saved.` : "Add your banks and the money already in them to see your total."}</p>
        </div>
        <div className="bank-hero-flows">
          <div><span><ArrowDownLeft size={14}/> In this month</span><strong className="flow-in">+{formatMoney(summary?.month_in ?? 0, currency)}</strong></div>
          <div><span><ArrowUpRight size={14}/> Out this month</span><strong className="flow-out">−{formatMoney(summary?.month_out ?? 0, currency)}</strong></div>
        </div>
      </div>
      {positiveTotal > 0 && <>
        <div className="bank-split" role="img" aria-label="How your money is split between accounts">
          {positive.map((account) => <i key={account.id} title={`${account.name}: ${formatMoney(account.balance, currency)}`}
            style={{ width: `${account.balance / positiveTotal * 100}%`, background: accountColor(account, indexOf(account.id)) }}/>)}
        </div>
        <div className="bank-legend">{positive.map((account) => <span key={account.id}>
          <i style={{ background: accountColor(account, indexOf(account.id)) }}/>{account.name}<b>{Math.round(account.balance / positiveTotal * 100)}%</b>
        </span>)}</div>
      </>}
    </section>

    {accounts.length ? <div className="bank-grid">
      {accounts.map((account, index) => {
        const color = accountColor(account, index);
        const kind = ACCOUNT_KINDS.find((item) => item.key === account.kind);
        return <article className="bank-card" key={account.id} style={{ "--bank": color } as React.CSSProperties}>
          <div className="bank-card-head">
            <span className="bank-badge"><AccountIcon kind={account.kind} size={18}/></span>
            <div><strong>{account.name}</strong><span>{kind?.label ?? "Account"}</span></div>
            {account.is_savings && <span className="savings-tag"><Banknote size={12}/> Savings</span>}
            <div className="row-actions">
              <button className="icon-button" title="Edit account" onClick={() => { setDraft(null); setEditing(account); }}><Pencil size={14}/></button>
              <button className="icon-button" title="Archive account" onClick={() => void archive(account)}><Trash2 size={14}/></button>
            </div>
          </div>
          <div className="bank-balance">{formatMoney(account.balance, currency)}</div>
          <div className="bank-opening"><Banknote size={12}/> Started with {formatMoney(account.opening_balance, currency)}{account.opening_date ? ` on ${formatFullDay(account.opening_date)}` : ""}</div>
          <div className="bank-flows">
            <span><ArrowDownLeft size={13}/> +{formatMoney(account.month_in, currency, true)}</span>
            <span><ArrowUpRight size={13}/> −{formatMoney(account.month_out, currency, true)}</span>
            <em>this month</em>
          </div>
          {confirming === account.id && <div className="bank-confirm">
            <span>Still holds {formatMoney(account.balance, currency)}. Archive anyway? Its history is kept.</span>
            <button className="text-button danger-text" onClick={() => void archive(account)}>Archive</button>
            <button className="text-button" onClick={() => setConfirming(null)}>Keep</button>
          </div>}
          <div className="bank-actions">
            <button className="text-button" onClick={() => setViewing(account)}><History size={14}/> Activity</button>
            {accounts.length > 1 && <button className="text-button" onClick={() => setMoving({ from: account.id })}><ArrowLeftRight size={14}/> Move from here</button>}
          </div>
        </article>;
      })}
      <button className="bank-card bank-card-add" onClick={() => startNew()}><Plus size={20}/><strong>Add a bank or wallet</strong><span>And the money already in it</span></button>
    </div> : <Panel title="Add where you keep your money" subtitle="Start with the money already in each account">
      <div className="bank-empty"><Landmark size={26}/><p>Add each bank or wallet with what it holds today. From then on, link expenses and income to it and the balance keeps itself up to date.</p></div>
    </Panel>}

    {suggestions.length > 0 && <div className="bank-suggest">
      <span>QUICK ADD</span>
      {suggestions.map((item) => <button key={item.name} className="filter-chip" onClick={() => startNew({ ...item })}>
        <AccountIcon kind={item.kind} size={13}/> {item.name}
      </button>)}
    </div>}

    <Panel title="Money moved between accounts" subtitle={data.transfers.length ? `${data.transfers.length} recent` : "Nothing moved yet"}
      action={accounts.length > 1 ? <button className="text-button" onClick={() => setMoving({})}><Plus size={14}/> Move money</button> : undefined}>
      {data.transfers.length ? <div className="compact-list">{data.transfers.map((transfer) => <div className="compact-row transfer-row" key={transfer.id}>
        <span className="method-icon"><ArrowLeftRight size={13}/></span>
        <div className="compact-main">
          <strong><span style={{ color: accountColor(accounts[indexOf(transfer.from_account_id)], indexOf(transfer.from_account_id)) }}>{nameOf(transfer.from_account_id)}</span> <ArrowRight size={12}/> <span style={{ color: accountColor(accounts[indexOf(transfer.to_account_id)], indexOf(transfer.to_account_id)) }}>{nameOf(transfer.to_account_id)}</span></strong>
          <span>{formatFullDay(transfer.happened_on)}{transfer.note ? ` · ${transfer.note}` : ""}</span>
        </div>
        <strong className="amount-cell">{formatMoney(transfer.amount, currency)}</strong>
        <button className="icon-button" title="Delete transfer" onClick={() => void removeTransfer(transfer.id)}><Trash2 size={14}/></button>
      </div>)}</div> : <Empty message="Moving money from one bank to another? Record it here so both balances stay right."/>}
    </Panel>

    {(draft || editing) && <AccountForm spaceId={spaceId!} currency={currency} today={today} account={editing} draft={draft}
      onClose={() => { setDraft(null); setEditing(null); }} onSaved={() => refresh(["accounts"])}/>}
    {moving && <TransferForm spaceId={spaceId!} currency={currency} today={today} accounts={accounts} preset={moving}
      onClose={() => setMoving(null)} onSaved={() => refresh(["accounts"])}/>}
    {viewing && <ActivityDialog spaceId={spaceId!} currency={currency} account={viewing} onClose={() => setViewing(null)}/>}
  </>;
}

function AccountForm({ spaceId, currency, today, account, draft, onClose, onSaved }: {
  spaceId: string; currency: string; today: string; account: Account | null; draft: Draft | null;
  onClose: () => void; onSaved: () => Promise<void>;
}) {
  const [name, setName] = useState(account?.name ?? draft?.name ?? "");
  const [kind, setKind] = useState<AccountKind>(account?.kind ?? draft?.kind ?? "bank");
  const color = "var(--accent)";
  const [isSavings, setIsSavings] = useState(account?.is_savings ?? false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const values = {
      name: name.trim(), kind, is_savings: isSavings,
      opening_balance: Number(form.get("opening_balance") || 0),
      opening_date: form.get("opening_date") || null,
      note: form.get("note") || null,
    };
    if (!values.name) { setError("Give the account a name."); return; }
    setBusy(true); setError("");
    try {
      if (account) await api.patch(`/spaces/${spaceId}/accounts/${account.id}`, values);
      else await api.post(`/spaces/${spaceId}/accounts`, values);
      await onSaved(); onClose();
    } catch (reason) { setError(prettyError(reason)); } finally { setBusy(false); }
  }

  return <Modal title={account ? `Edit ${account.name}` : "Add a bank or wallet"} onClose={onClose}>
    <form className="entity-form" onSubmit={submit}>
      <div className="category-preview" style={{ borderColor: soft(color, 33), background: soft(color, 7) }}>
        <span className="category-badge" style={{ background: soft(color, 15), color }}><AccountIcon kind={kind} size={20}/></span>
        <div><strong>{name.trim() || "Account name"}</strong><span>{ACCOUNT_KINDS.find((item) => item.key === kind)?.label}</span></div>
      </div>
      <label>Name<input value={name} onChange={(event) => setName(event.target.value)} required maxLength={80} placeholder="e.g. Meezan Bank" autoFocus={!name}/></label>
      <div className="field">
        <span className="field-label">Type</span>
        <div className="view-tabs kind-tabs" role="radiogroup" aria-label="Account type">
          {ACCOUNT_KINDS.map((item) => <button type="button" role="radio" aria-checked={kind === item.key} key={item.key} className={`view-tab ${kind === item.key ? "selected" : ""}`} onClick={() => setKind(item.key)}><item.icon size={14}/> {item.label}</button>)}
        </div>
      </div>
      <div className="form-grid">
        <label>Money already in it ({currency})<input name="opening_balance" type="number" min="0" step="0.01" inputMode="decimal" placeholder="0" defaultValue={account ? account.opening_balance : ""} autoFocus={!!name && !account}/>
          <small>What you had saved here before you started tracking.</small></label>
        <label>As of<input name="opening_date" type="date" defaultValue={account?.opening_date ?? today}/>
          <small>Usually today.</small></label>
      </div>
      <label className="switch-row"><input type="checkbox" role="switch" checked={isSavings} onChange={(event) => setIsSavings(event.target.checked)}/>
        <span className="switch" aria-hidden/><span><strong>Savings wallet</strong><small>Money you set aside for your savings goals goes here.</small></span></label>
      <label>Note<input name="note" maxLength={200} placeholder="Optional — e.g. last 4 digits, what it's for" defaultValue={account?.note ?? ""}/></label>
      {error && <div className="form-error">{error}</div>}
      <div className="form-actions"><button type="button" className="secondary-button" onClick={onClose}>Cancel</button><button className="primary-button" disabled={busy}>{busy ? "Saving…" : account ? "Save changes" : "Add account"}</button></div>
    </form>
  </Modal>;
}

function TransferForm({ spaceId, currency, today, accounts, preset, onClose, onSaved }: {
  spaceId: string; currency: string; today: string; accounts: Account[]; preset: { from?: string; to?: string };
  onClose: () => void; onSaved: () => Promise<void>;
}) {
  const [from, setFrom] = useState(preset.from ?? accounts[0]?.id ?? "");
  const [to, setTo] = useState(preset.to ?? accounts.find((account) => account.id !== (preset.from ?? accounts[0]?.id))?.id ?? "");
  const [amount, setAmount] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const source = accounts.find((account) => account.id === from);
  const overdraw = source && Number(amount) > source.balance;

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (from === to) { setError("Pick two different accounts."); return; }
    const form = new FormData(event.currentTarget);
    setBusy(true); setError("");
    try {
      await api.post(`/spaces/${spaceId}/transfers`, {
        from_account_id: from, to_account_id: to, amount: Number(amount),
        happened_on: String(form.get("happened_on")), note: form.get("note") || null,
      });
      await onSaved(); onClose();
    } catch (reason) { setError(prettyError(reason)); } finally { setBusy(false); }
  }

  const option = (account: Account) => <option key={account.id} value={account.id}>{account.name} · {formatMoney(account.balance, currency)}</option>;
  return <Modal title="Move money" onClose={onClose}>
    <form className="entity-form" onSubmit={submit}>
      <div className="transfer-pair">
        <label>From<select value={from} onChange={(event) => setFrom(event.target.value)}>{accounts.map(option)}</select></label>
        <button type="button" className="icon-button transfer-swap" title="Swap" aria-label="Swap accounts" onClick={() => { setFrom(to); setTo(from); }}><ArrowLeftRight size={15}/></button>
        <label>To<select value={to} onChange={(event) => setTo(event.target.value)}>{accounts.map(option)}</select></label>
      </div>
      <div className="form-grid">
        <label>Amount ({currency})<input required type="number" min="0.01" step="0.01" inputMode="decimal" placeholder="0.00" value={amount} onChange={(event) => setAmount(event.target.value)} autoFocus/>
          {overdraw ? <small className="warn-text">More than {source.name} holds ({formatMoney(source.balance, currency)}).</small> : <small>Both balances update together.</small>}</label>
        <label>Date<input required type="date" name="happened_on" defaultValue={today}/></label>
      </div>
      <label>Note<input name="note" maxLength={200} placeholder="Optional — e.g. moved savings to Meezan"/></label>
      {error && <div className="form-error">{error}</div>}
      <div className="form-actions"><button type="button" className="secondary-button" onClick={onClose}>Cancel</button><button className="primary-button" disabled={busy || from === to}>{busy ? "Moving…" : "Move money"}</button></div>
    </form>
  </Modal>;
}

const ENTRY_LABEL: Record<AccountEntry["kind"], string> = {
  opening: "Starting balance", income: "Income", expense: "Expense", transfer_in: "Moved in", transfer_out: "Moved out",
};

function ActivityDialog({ spaceId, currency, account, onClose }: { spaceId: string; currency: string; account: Account; onClose: () => void }) {
  const [entries, setEntries] = useState<AccountEntry[] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let live = true;
    api.get<{ entries: AccountEntry[] }>(`/spaces/${spaceId}/accounts/${account.id}/activity`)
      .then((result) => { if (live) setEntries(result.entries); })
      .catch((reason: unknown) => { if (live) setError(prettyError(reason)); });
    return () => { live = false; };
  }, [spaceId, account.id]);

  return <Modal title={`${account.name} · activity`} onClose={onClose}>
    <div className="modal-body">
      <div className="contribution-head"><div><strong>{formatMoney(account.balance, currency)}</strong><span>balance now</span></div><span className="date-pill">{(entries?.length ?? 1) - 1} entries</span></div>
      {error && <div className="form-error">{error}</div>}
      {!entries ? <div className="loading-state small-loading">Loading…</div> : <div className="ledger">
        {entries.map((entry) => <div className={`ledger-row ledger-${entry.kind}`} key={entry.id}>
          <div className="ledger-main"><strong>{entry.title}</strong><span>{[entry.kind === "opening" ? null : ENTRY_LABEL[entry.kind], entry.date ? formatFullDay(entry.date) : null, entry.detail].filter(Boolean).join(" · ")}</span></div>
          <div className="ledger-amounts"><strong>{entry.kind === "opening" ? "" : entry.amount > 0 ? "+" : "−"}{formatMoney(Math.abs(entry.amount), currency)}</strong><span>{formatMoney(entry.balance_after, currency)}</span></div>
        </div>)}
        {entries.length === 1 && <Empty message="Link an expense or income to this account and it shows up here."/>}
      </div>}
    </div>
  </Modal>;
}
