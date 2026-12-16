"use client";

import { useMemo, useState, type FormEvent } from "react";
import { Banknote, CalendarDays, Check, CheckCircle2, Coins, HandCoins, Pencil, Plus, Scale, Trash2, TrendingUp } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis } from "recharts";
import { api } from "@/lib/api";
import type { Refresh } from "@/lib/data";
import { AccountIcon, AccountSelect, rememberAccount } from "@/components/accounts";
import { moveToSavings, savingsRate, savingsWallets, splitLine } from "@/components/savings-move";
import type { Income, IncomeFrequency } from "@/lib/types";
import {
  CATEGORY_COLORS, CHART_TOOLTIP, Deferred, Empty, Metric, Modal, PageTitle, Panel, currencyOf, formatDay, formatFullDay,
  dateInTimezone, formatMoney, prettyError, ACCENT } from "@/components/ui";
import type { DataState } from "@/components/types";

export const POCKET_MONEY = "Pocket money";
const SOURCES = [POCKET_MONEY, "Allowance", "Gift", "Freelance", "Salary", "Other"];
const FREQUENCIES: { key: IncomeFrequency; label: string }[] = [
  { key: "daily", label: "Daily" },
  { key: "weekly", label: "Weekly" },
  { key: "monthly", label: "Monthly" },
  { key: "one_time", label: "One-time" },
];

export function IncomeScreen({ data, refresh }: { data: DataState; refresh: Refresh }) {
  const spaceId = data.space?.id;
  const currency = currencyOf(data.user?.preferences);
  const today = dateInTimezone(data.user?.timezone || "UTC");
  const rows = data.incomes;
  const summary = data.incomeSummary;
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState<Income | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [quickAmount, setQuickAmount] = useState("");
  const [notice, setNotice] = useState("");
  // Pay yourself first: a share of each income goes to the savings wallet before anything else.
  const rate = savingsRate(data.user?.preferences);
  const wallet = savingsWallets(data)[0];
  const offerSaving = rate > 0 && !!wallet;
  const [saveShare, setSaveShare] = useState(true);

  // Income lives in the shared store; after a change only that slice is refetched.
  const reload = () => refresh(["income", "accounts", "savings"]);

  /** Moves this income's share into savings; the income itself is already saved. */
  async function paySelfFirst(amount: number, accountId: string | null, day: string) {
    if (!offerSaving || !saveShare || !spaceId) return;
    const share = Math.round(amount * rate) / 100;
    if (share <= 0) return;
    try {
      const result = await moveToSavings(spaceId, { amount: share, happened_on: day, from_account_id: accountId, to_account_id: wallet.id, note: `${rate}% of income` });
      setNotice(`Saved ${formatMoney(share, currency)} to ${wallet.name}${result.allocations.length || result.unassigned ? `: ${splitLine(result, currency)}` : ""}.`);
    } catch (reason) { setError(`Income was logged, but moving ${formatMoney(share, currency)} to savings failed: ${prettyError(reason)}`); }
  }
  const accounts = data.accountSummary?.accounts ?? [];
  const [quickAccount, setQuickAccount] = useState(() => {
    try { return window.localStorage.getItem("flowops.lastAccount.income") ?? ""; } catch { return ""; }
  });
  const pocketAccount = accounts.some((account) => account.id === quickAccount) ? quickAccount : "";

  // The usual pocket money is the amount of the most recent pocket-money entry.
  const lastPocket = useMemo(() => rows.find((row) => row.source === POCKET_MONEY), [rows]);
  const loggedToday = rows.some((row) => row.source === POCKET_MONEY && row.received_on === today);
  const usual = quickAmount || (lastPocket ? String(lastPocket.amount) : "");
  const pocketThisMonth = summary?.by_source.find((item) => item.source === POCKET_MONEY);
  const spent = data.expenseSummary?.total ?? 0;
  const net = (summary?.total ?? 0) - spent;

  async function logPocketMoney() {
    const amount = Number(usual);
    if (!amount || amount <= 0) { setError("Enter how much pocket money you received."); return; }
    setBusy(true); setError(""); setNotice("");
    try {
      await api.post(`/spaces/${spaceId}/income`, { source: POCKET_MONEY, amount, currency, received_on: today, frequency: "daily", account_id: pocketAccount || null });
      await paySelfFirst(amount, pocketAccount || null, today);
      setQuickAmount(""); await reload();
    } catch (reason) { setError(prettyError(reason)); } finally { setBusy(false); }
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    const form = new FormData(event.currentTarget);
    const custom = String(form.get("custom_source") || "").trim();
    const picked = String(form.get("source"));
    const values = {
      source: picked === "Other" && custom ? custom : picked,
      amount: Number(form.get("amount")),
      currency,
      received_on: String(form.get("received_on")),
      frequency: String(form.get("frequency")),
      account_id: form.get("account_id") || null,
      note: form.get("note") || null,
    };
    try {
      if (editing) await api.patch(`/spaces/${spaceId}/income/${editing.id}`, values);
      else {
        await api.post(`/spaces/${spaceId}/income`, values);
        await paySelfFirst(values.amount, values.account_id as string | null, values.received_on);
      }
      if (!editing) { rememberAccount("income", values.account_id as string | null); setQuickAccount(String(values.account_id ?? "")); }
      closeForm(); await reload();
    } catch (reason) { setError(prettyError(reason)); } finally { setBusy(false); }
  }

  async function remove(row: Income) {
    try { await api.delete(`/spaces/${spaceId}/income/${row.id}`); await reload(); }
    catch (reason) { setError(prettyError(reason)); }
  }

  function closeForm() { setShowForm(false); setEditing(null); }

  const chartData = (summary?.by_day ?? []).map((day) => ({ day: formatDay(day.date), received: day.total }));
  const editingSource = editing ? (SOURCES.includes(editing.source) ? editing.source : "Other") : POCKET_MONEY;

  return <>
    <PageTitle eyebrow="MONEY COMING IN" title="Income" description="Your pocket money and anything else you receive, logged as it comes in."
      action={<button className="primary-button" onClick={() => setShowForm(true)}><Plus size={16}/> Add income</button>}/>
    {error && <div className="form-error inline-error">{error}</div>}
    {notice && <div className="form-success inline-success"><CheckCircle2 size={15}/>{notice}</div>}

    <section className="pocket-card">
      <div className="pocket-copy">
        <span className="pocket-icon"><HandCoins size={22}/></span>
        <div>
          <div className="eyebrow">TODAY · {new Date().toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" }).toUpperCase()}</div>
          <h2>{loggedToday ? "Pocket money logged for today" : "Did you get your pocket money today?"}</h2>
          <p>{loggedToday
            ? `You've received ${formatMoney(pocketThisMonth?.total ?? 0, currency)} in pocket money this month across ${pocketThisMonth?.count ?? 0} days.`
            : lastPocket ? `Your usual amount is ${formatMoney(lastPocket.amount, currency)}. One tap logs it.` : "Enter the amount once — next time it is filled in for you."}</p>
        </div>
      </div>
      {loggedToday
        ? <span className="pocket-done"><Check size={16}/> Logged</span>
        : <div className="pocket-action">
          {accounts.length > 0 && <select className="pocket-account" aria-label="Received into" value={pocketAccount} onChange={(event) => { setQuickAccount(event.target.value); rememberAccount("income", event.target.value); }}>
            <option value="">No account</option>
            {accounts.map((account) => <option key={account.id} value={account.id}>{account.name}</option>)}
          </select>}
          <label className="pocket-amount"><span>{currency}</span><input type="number" min="1" step="1" inputMode="decimal" aria-label="Pocket money amount" placeholder="Amount" value={usual} onChange={(event) => setQuickAmount(event.target.value)}/></label>
          <button className="primary-button" disabled={busy} onClick={() => void logPocketMoney()}><Plus size={16}/> Log for today</button>
          {offerSaving && <label className="save-share"><input type="checkbox" checked={saveShare} onChange={(event) => setSaveShare(event.target.checked)}/>
            <Banknote size={14}/> Save {rate}%{Number(usual) > 0 ? ` (${formatMoney(Math.round(Number(usual) * rate) / 100, currency)})` : ""} to {wallet.name}</label>}
        </div>}
    </section>

    <div className="metric-grid">
      <Metric label="Received this month" value={formatMoney(summary?.total ?? 0, currency, true)} note={`${summary?.count ?? 0} entries since the 1st`} icon={TrendingUp} tone="green"
        trend={summary?.change_pct === null || summary?.change_pct === undefined ? undefined : `${summary.change_pct > 0 ? "+" : ""}${summary.change_pct}% vs last month`}/>
      <Metric label="Pocket money" value={formatMoney(pocketThisMonth?.total ?? 0, currency, true)} note={`${pocketThisMonth?.count ?? 0} days this month`} icon={Coins}/>
      <Metric label="Daily average" value={formatMoney(summary?.daily_average ?? 0, currency, true)} note={`Across ${summary?.days ?? 0} days`} icon={CalendarDays} tone="blue"/>
      <Metric label="Left after spending" value={formatMoney(net, currency, true)} note={`${formatMoney(spent, currency, true)} spent this month`} icon={Scale} tone="violet"/>
    </div>

    <div className="expense-grid">
      <Panel className="focus-panel" title="Received each day" subtitle={summary ? `${formatFullDay(summary.from)} — ${formatFullDay(summary.to)}` : "This month"}>
        <div className="chart-wrap">{chartData.some((day) => day.received > 0) ? <Deferred><ResponsiveContainer width="100%" height="100%"><BarChart data={chartData} margin={{ top: 12, right: 8, left: -14, bottom: 0 }}>
          <CartesianGrid stroke="var(--chart-grid)" vertical={false}/>
          <XAxis dataKey="day" tickLine={false} axisLine={false} tick={{ fill: "var(--chart-tick)", fontSize: 13 }} minTickGap={18}/>
          <Tooltip contentStyle={CHART_TOOLTIP} cursor={{ fill: "var(--chart-hover)" }} formatter={(value) => [formatMoney(Number(value ?? 0), currency), "Received"]}/>
          <Bar dataKey="received" name="Received" fill={ACCENT} radius={[4, 4, 0, 0]} maxBarSize={22}/>
        </BarChart></ResponsiveContainer></Deferred> : <Empty message="Log your pocket money to see it build up day by day."/>}</div>
      </Panel>

      <Panel title="Where it came from" subtitle="By source this month" className="breakdown-panel">
        {summary?.by_source.length ? <div className="breakdown-list">{summary.by_source.map((item, index) => {
          const share = summary.total ? Math.round(item.total / summary.total * 100) : 0;
          const color = CATEGORY_COLORS[(index + 1) % CATEGORY_COLORS.length];
          return <div className="breakdown-row" key={item.source}>
            <span className="breakdown-dot" style={{ background: color }}/>
            <div className="breakdown-main">
              <div className="breakdown-head"><strong>{item.source}</strong><span>{formatMoney(item.total, currency)}</span></div>
              <div className="thin-progress"><i style={{ width: `${share}%`, background: color }}/></div>
              <div className="breakdown-foot"><span>{item.count} entr{item.count === 1 ? "y" : "ies"} · {share}%</span></div>
            </div>
          </div>; })}</div> : <Empty message="Sources appear once you log income."/>}
      </Panel>
    </div>

    <Panel title="All income" subtitle={`${rows.length} entries`} action={<button className="text-button" onClick={() => setShowForm(true)}><Plus size={14}/> Add</button>}>
      <div className="table-scroll"><table className="data-table"><thead><tr><th>Source</th><th>Received into</th><th>How often</th><th>Date</th><th className="align-right">Amount</th><th></th></tr></thead><tbody>
        {rows.map((row) => <tr key={row.id}>
          <td><div className="table-primary"><span className="table-marker" style={{ background: ACCENT }}/><div><strong>{row.source}</strong><small>{row.note || "No note"}</small></div></div></td>
          <td>{(() => { const account = accounts.find((entry) => entry.id === row.account_id); return account ? <span className="method-chip"><AccountIcon kind={account.kind} size={12}/>{account.name}</span> : <span className="table-muted">—</span>; })()}</td>
          <td><span className="method-chip">{FREQUENCIES.find((item) => item.key === row.frequency)?.label ?? row.frequency}</span></td>
          <td className="table-muted">{formatFullDay(row.received_on)}</td>
          <td className="align-right amount-cell income-amount">+{formatMoney(row.amount, row.currency || currency)}</td>
          <td><div className="row-actions"><button className="icon-button" title="Edit entry" onClick={() => { setEditing(row); setShowForm(true); }}><Pencil size={14}/></button><button className="icon-button" title="Delete entry" onClick={() => void remove(row)}><Trash2 size={14}/></button></div></td>
        </tr>)}
      </tbody></table>
      {!rows.length && <Empty message="Nothing received yet. Log today's pocket money above."/>}</div>
    </Panel>

    {showForm && <Modal title={editing ? "Edit income" : "Add income"} onClose={closeForm}><form className="entity-form" onSubmit={save}>
      <div className="form-grid">
        <label>Source<select name="source" defaultValue={editingSource}>{SOURCES.map((source) => <option key={source} value={source}>{source}</option>)}</select></label>
        <label>If other, name it<input name="custom_source" maxLength={120} placeholder="e.g. Eid money" defaultValue={editing && !SOURCES.includes(editing.source) ? editing.source : ""}/></label>
      </div>
      <div className="form-grid">
        <label>Amount ({currency})<input required name="amount" type="number" min="0.01" step="0.01" placeholder="0.00" defaultValue={editing?.amount ?? lastPocket?.amount}/></label>
        <label>Received on<input required type="date" name="received_on" defaultValue={editing?.received_on ?? today}/></label>
      </div>
      {accounts.length > 0 && <AccountSelect accounts={accounts} label="Received into" scope="income" value={editing ? editing.account_id ?? null : undefined} currency={currency}/>}
      <label>How often<select name="frequency" defaultValue={editing?.frequency ?? "daily"}>{FREQUENCIES.map((item) => <option key={item.key} value={item.key}>{item.label}</option>)}</select></label>
      <label>Note<textarea name="note" rows={2} placeholder="Optional details…" defaultValue={editing?.note ?? ""}/></label>
      {!editing && offerSaving && <label className="switch-row"><input type="checkbox" role="switch" checked={saveShare} onChange={(event) => setSaveShare(event.target.checked)}/>
        <span className="switch" aria-hidden/><span><strong>Save {rate}% to {wallet.name}</strong><small>Moved first, then split across your goals in priority order.</small></span></label>}
      {error && <div className="form-error">{error}</div>}
      <div className="form-actions"><button type="button" className="secondary-button" onClick={closeForm}>Cancel</button><button className="primary-button" disabled={busy}>{busy ? "Saving…" : editing ? "Save entry" : "Add income"}</button></div>
    </form></Modal>}
  </>;
}
