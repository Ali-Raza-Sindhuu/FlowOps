"use client";

import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import {
  ArrowDownRight, ArrowUpRight, Banknote, CalendarDays, CreditCard, Landmark, Pencil,
  Plus, Receipt, Tags, Trash2, Wallet,
} from "lucide-react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis } from "recharts";
import { api } from "@/lib/api";
import type { Expense, ExpenseCategory, ExpenseSummary, PaymentMethod } from "@/lib/types";
import {
  CATEGORY_COLORS, CHART_TOOLTIP, Deferred, Empty, Metric, Modal, PageTitle, Panel, currencyOf, formatDay, formatFullDay,
  dateInTimezone, formatMoney, prettyError, soft, ACCENT } from "@/components/ui";
import type { Refresh } from "@/lib/data";
import type { DataState } from "@/components/types";
import { CategoryIcon } from "@/components/category-icons";
import { AccountIcon, AccountSelect, rememberAccount } from "@/components/accounts";
import { navigate } from "@/lib/navigation";

const METHODS: { key: PaymentMethod; label: string; icon: typeof Wallet }[] = [
  { key: "cash", label: "Cash", icon: Banknote },
  { key: "card", label: "Card", icon: CreditCard },
  { key: "bank", label: "Bank transfer", icon: Landmark },
  { key: "wallet", label: "Mobile wallet", icon: Wallet },
  { key: "other", label: "Other", icon: Receipt },
];

const RANGES = [
  { key: "this_month", label: "This month" },
  { key: "last_30", label: "Last 30 days" },
  { key: "last_month", label: "Last month" },
  { key: "this_year", label: "This year" },
];

function isoDay(value: Date): string {
  return `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, "0")}-${String(value.getDate()).padStart(2, "0")}`;
}

function rangeDates(key: string, today: string): { from: string; to: string } {
  const now = new Date(`${today}T12:00:00`);
  if (key === "last_30") {
    const start = new Date(now); start.setDate(start.getDate() - 29);
    return { from: isoDay(start), to: today };
  }
  if (key === "last_month") {
    const start = new Date(now.getFullYear(), now.getMonth() - 1, 1);
    const end = new Date(now.getFullYear(), now.getMonth(), 0);
    return { from: isoDay(start), to: isoDay(end) };
  }
  if (key === "this_year") return { from: `${today.slice(0, 4)}-01-01`, to: today };
  return { from: `${today.slice(0, 7)}-01`, to: today };
}

function categoryColor(category: ExpenseCategory | undefined, index: number): string {
  return CATEGORY_COLORS[index % CATEGORY_COLORS.length];
}

export function ExpensesScreen({ data, refresh, query, composing, onComposed }: { data: DataState; refresh: Refresh; query: string; composing: boolean; onComposed: () => void }) {
  const spaceId = data.space?.id;
  const currency = currencyOf(data.user?.preferences);
  const today = dateInTimezone(data.user?.timezone || "UTC");
  const [range, setRange] = useState("this_month");
  const [categoryFilter, setCategoryFilter] = useState("all");
  // Other periods are fetched on demand; "This month" is already in the shared store.
  const [fetched, setFetched] = useState<{ key: string; rows: Expense[]; summary: ExpenseSummary } | null>(null);
  const [showForm, setShowForm] = useState(() => typeof window !== "undefined" && new URLSearchParams(window.location.search).has("new"));
  const [editing, setEditing] = useState<Expense | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const { from, to } = useMemo(() => rangeDates(range, today), [range, today]);
  const fromStore = range === "this_month";
  const rangeKey = `${from}:${to}`;

  // "New expense" in the sidebar opens the form here, even when this screen is already showing.
  const formOpen = showForm || composing;

  const fetchPeriod = useCallback(async () => {
    const [nextRows, nextSummary] = await Promise.all([
      api.get<Expense[]>(`/spaces/${spaceId}/expenses?from=${from}&to=${to}&limit=300`),
      api.get<ExpenseSummary>(`/spaces/${spaceId}/expenses/summary?from=${from}&to=${to}`),
    ]);
    return { key: `${from}:${to}`, rows: nextRows, summary: nextSummary };
  }, [spaceId, from, to]);

  const load = useCallback(async () => {
    if (!spaceId || fromStore) return;
    try { setFetched(await fetchPeriod()); setError(""); }
    catch (reason) { setError(prettyError(reason)); }
  }, [spaceId, fromStore, fetchPeriod]);

  useEffect(() => {
    if (!spaceId || fromStore) return;
    let live = true;
    fetchPeriod()
      .then((next) => { if (live) { setFetched(next); setError(""); } })
      .catch((reason: unknown) => { if (live) setError(prettyError(reason)); });
    return () => { live = false; };
  }, [spaceId, fromStore, fetchPeriod]);

  const storeRows = useMemo(() => data.expenses.filter((row) => row.spent_on >= from && row.spent_on <= to), [data.expenses, from, to]);
  // While another period loads, keep showing what is on screen instead of flashing empty.
  const rows = fromStore || !fetched ? storeRows : fetched.rows;
  const summary = fromStore || !fetched ? data.expenseSummary : fetched.summary;
  const switching = !fromStore && fetched?.key !== rangeKey;

  /** After a change: refresh the shared store (dashboard and this month), and the open period if it is another one. */
  const afterChange = () => Promise.all([refresh(["expenses", "accounts"]), load()]);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    const form = new FormData(event.currentTarget);
    const values = {
      description: String(form.get("description")),
      merchant: form.get("merchant") || null,
      amount: Number(form.get("amount")),
      currency,
      spent_on: String(form.get("spent_on")),
      category_id: form.get("category_id") || null,
      account_id: form.get("account_id") || null,
      payment_method: String(form.get("payment_method")),
      note: form.get("note") || null,
    };
    try {
      if (editing) await api.patch(`/spaces/${spaceId}/expenses/${editing.id}`, values);
      else await api.post(`/spaces/${spaceId}/expenses`, values);
      if (!editing) rememberAccount("expense", values.account_id as string | null);
      closeForm(); await afterChange();
    } catch (reason) { setError(prettyError(reason)); } finally { setBusy(false); }
  }

  async function remove(expense: Expense) {
    try { await api.delete(`/spaces/${spaceId}/expenses/${expense.id}`); await afterChange(); }
    catch (reason) { setError(prettyError(reason)); }
  }

  function closeForm() {
    setShowForm(false); setEditing(null); onComposed();
    if (window.location.search) window.history.replaceState(null, "", "/expenses");
  }

  const categories = data.expenseCategories;
  const accounts = data.accountSummary?.accounts ?? [];
  const visible = useMemo(() => {
    const needle = query.toLowerCase();
    return rows.filter((row) =>
      (categoryFilter === "all" || row.category_id === categoryFilter) &&
      (!needle || row.description.toLowerCase().includes(needle) || (row.merchant ?? "").toLowerCase().includes(needle)));
  }, [rows, categoryFilter, query]);

  const chartData = (summary?.by_day ?? []).map((day) => ({ day: formatDay(day.date), spent: day.total }));
  const change = summary?.change_pct ?? null;
  const rising = (change ?? 0) > 0;
  const topCategory = summary?.by_category[0];

  return <>
    <PageTitle eyebrow="EVERY RUPEE, ACCOUNTED FOR" title="Expenses" description="What you spent, where it went, and what it means for the month."
      action={<><button className="secondary-button" onClick={() => navigate("/categories")}><Tags size={15}/> Categories</button><button className="primary-button" onClick={() => setShowForm(true)}><Plus size={16}/> Add expense</button></>}/>
    {error && <div className="form-error inline-error">{error}</div>}

    <div className="metric-grid">
      <Metric label="Spent this period" value={formatMoney(summary?.total ?? 0, currency, true)} note={`${summary?.count ?? 0} expenses · ${formatDay(from)} – ${formatDay(to)}`} icon={Receipt}
        trend={change === null ? undefined : `${rising ? "+" : ""}${change}% vs previous`}/>
      <Metric label="Daily average" value={formatMoney(summary?.daily_average ?? 0, currency, true)} note={`Across ${summary?.days ?? 0} days`} icon={CalendarDays} tone="blue"/>
      <Metric label="Top category" value={topCategory ? formatMoney(topCategory.total, currency, true) : formatMoney(0, currency, true)} note={topCategory ? `${topCategory.name} · ${topCategory.share}% of spending` : "No spending yet"} icon={Tags} tone="violet"/>
      <Metric label="Budget used" value={summary?.budget_used_pct === null || summary?.budget_used_pct === undefined ? "—" : `${summary.budget_used_pct}%`} note={summary?.budget_total ? `of ${formatMoney(summary.budget_total, currency, true)} budgeted` : "Set budgets on your categories"} icon={Banknote} tone="green"/>
    </div>

    <div className="expense-toolbar">
      <div className="view-tabs">{RANGES.map((item) => <button key={item.key} className={`view-tab ${range === item.key ? "selected" : ""}`} onClick={() => setRange(item.key)}>{item.label}</button>)}</div>
      <div className="toolbar-right">
        <span className="toolbar-filter-label">Category</span>
        <button className={`filter-chip ${categoryFilter === "all" ? "chosen" : ""}`} onClick={() => setCategoryFilter("all")}>All</button>
        {categories.map((category) => <button key={category.id} className={`filter-chip ${categoryFilter === category.id ? "chosen" : ""}`} onClick={() => setCategoryFilter(category.id)}>{category.name}</button>)}
      </div>
    </div>

    <div className="expense-grid" style={{ opacity: switching ? 0.6 : 1, transition: "opacity .15s" }}>
      <Panel className="focus-panel" title="Spending over time" subtitle={`${formatFullDay(from)} — ${formatFullDay(to)}`}
        action={<span className={`metric-trend ${rising ? "trend-up" : "trend-down"}`}>{rising ? <ArrowUpRight size={13}/> : <ArrowDownRight size={13}/>}{change === null ? "No prior data" : `${change}%`}</span>}>
        <div className="chart-wrap">{chartData.length ? <Deferred><ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData} margin={{ top: 12, right: 8, left: -14, bottom: 0 }}>
          
          <CartesianGrid stroke="var(--chart-grid)" vertical={false}/>
          <XAxis dataKey="day" tickLine={false} axisLine={false} tick={{ fill: "var(--chart-tick)", fontSize: 13 }} minTickGap={18}/>
          <Tooltip contentStyle={CHART_TOOLTIP} cursor={{ stroke: "var(--chart-cursor)", strokeDasharray: "3 3" }} formatter={(value) => [formatMoney(Number(value ?? 0), currency), "Spent"]}/>
          <Area type="monotone" dataKey="spent" name="Spent" stroke={ACCENT} strokeWidth={2} fill="none" activeDot={{ r: 4, fill: ACCENT, stroke: "var(--chart-dot-ring)", strokeWidth: 2 }}/>
        </AreaChart></ResponsiveContainer></Deferred> : <Empty message="Add your first expense to see the trend."/>}</div>
        <div className="chart-summary">
          <div><span className="summary-square"/><strong>{formatMoney(summary?.total ?? 0, currency)}</strong><span>spent in this period</span></div>
          <span className="summary-divider"/>
          <div><strong>{formatMoney(summary?.previous_total ?? 0, currency)}</strong><span>previous period</span></div>
        </div>
      </Panel>

      <Panel title="Where it went" subtitle="By category" className="breakdown-panel">
        {summary?.by_category.length ? <div className="breakdown-list">{summary.by_category.map((item, index) => {
          const category = categories.find((entry) => entry.id === item.category_id);
          const color = categoryColor(category, index);
          const overBudget = item.monthly_budget ? item.total > item.monthly_budget : false;
          return <div className="breakdown-row" key={item.category_id ?? "none"}>
            <span className="category-badge small-badge" style={{ background: soft(color, 15), color }}><CategoryIcon name={category?.icon ?? item.icon} size={14}/></span>
            <div className="breakdown-main">
              <div className="breakdown-head"><strong>{item.name}</strong><span>{formatMoney(item.total, currency)}</span></div>
              <div className="thin-progress"><i style={{ width: `${item.share}%`, background: color }}/></div>
              <div className="breakdown-foot"><span>{item.count} expense{item.count === 1 ? "" : "s"} · {item.share}%</span>{item.monthly_budget ? <span className={overBudget ? "over-budget" : "under-budget"}>{overBudget ? "over" : "within"} {formatMoney(item.monthly_budget, currency, true)}</span> : null}</div>
            </div>
          </div>; })}</div> : <Empty message="Categorise your spending to see this breakdown."/>}
      </Panel>

      <Panel title="How you paid" subtitle="By payment method" className="methods-panel">
        {summary?.by_payment_method.length ? <div className="method-list">{summary.by_payment_method.map((item) => {
          const method = METHODS.find((entry) => entry.key === item.method) ?? METHODS[4];
          const share = summary.total ? Math.round(item.total / summary.total * 100) : 0;
          return <div className="method-row" key={item.method}><span className="method-icon"><method.icon size={14}/></span><div className="method-copy"><strong>{method.label}</strong><span>{share}% of spending</span></div><strong className="method-amount">{formatMoney(item.total, currency)}</strong></div>; })}</div>
          : <Empty message="Payment methods appear once you log expenses."/>}
      </Panel>
    </div>

    <Panel title="All expenses" subtitle={`${visible.length} in this period`} action={<button className="text-button" onClick={() => setShowForm(true)}><Plus size={14}/> Add</button>}>
      <div className="table-scroll"><table className="data-table"><thead><tr><th>Expense</th><th>Category</th><th>Paid from</th><th>Date</th><th className="align-right">Amount</th><th></th></tr></thead><tbody>
        {visible.map((expense) => {
          const index = categories.findIndex((entry) => entry.id === expense.category_id);
          const category = index >= 0 ? categories[index] : undefined;
          const method = METHODS.find((entry) => entry.key === expense.payment_method) ?? METHODS[4];
          const account = accounts.find((entry) => entry.id === expense.account_id);
          return <tr key={expense.id}>
            <td><div className="table-primary"><span className="category-badge small-badge" style={{ background: `${categoryColor(category, Math.max(index, 0))}26`, color: categoryColor(category, Math.max(index, 0)) }}><CategoryIcon name={category?.icon} size={14}/></span><div><strong>{expense.description}</strong><small>{expense.merchant || expense.note || "No merchant noted"}</small></div></div></td>
            <td>{category ? <span className="area-chip">{category.name}</span> : <span className="area-chip muted-chip">Uncategorised</span>}</td>
            <td>{account ? <span className="method-chip"><AccountIcon kind={account.kind} size={12}/>{account.name}</span> : <span className="method-chip"><method.icon size={12}/>{method.label}</span>}</td>
            <td className="table-muted">{formatFullDay(expense.spent_on)}</td>
            <td className="align-right amount-cell">{formatMoney(expense.amount, expense.currency || currency)}</td>
            <td><div className="row-actions"><button className="icon-button" title="Edit expense" onClick={() => { setEditing(expense); setShowForm(true); }}><Pencil size={14}/></button><button className="icon-button" title="Delete expense" onClick={() => void remove(expense)}><Trash2 size={14}/></button></div></td>
          </tr>; })}
      </tbody></table>
      {!visible.length && <Empty message={query ? "No expenses match your search." : "Nothing logged for this period yet."}/>}</div>
    </Panel>

    {formOpen && <Modal title={editing ? "Edit expense" : "Add an expense"} onClose={closeForm}><form className="entity-form" onSubmit={save}>
      <label>What did you spend on?<input required name="description" maxLength={200} placeholder="e.g. Weekly groceries" defaultValue={editing?.description}/></label>
      <div className="form-grid">
        <label>Amount ({currency})<input required name="amount" type="number" min="0.01" step="0.01" placeholder="0.00" defaultValue={editing?.amount}/></label>
        <label>Date<input required type="date" name="spent_on" defaultValue={editing?.spent_on ?? today}/></label>
      </div>
      <div className="form-grid">
        <label>Category<select name="category_id" defaultValue={editing?.category_id ?? ""}><option value="">Uncategorised</option>{categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}</select></label>
        <label>Paid with<select name="payment_method" defaultValue={editing?.payment_method ?? "cash"}>{METHODS.map((method) => <option key={method.key} value={method.key}>{method.label}</option>)}</select></label>
      </div>
      {accounts.length > 0 && <AccountSelect accounts={accounts} label="Paid from" scope="expense" value={editing ? editing.account_id ?? null : undefined} currency={currency}/>}
      <label>Merchant<input name="merchant" maxLength={120} placeholder="Optional — where you paid" defaultValue={editing?.merchant ?? ""}/></label>
      <label>Note<textarea name="note" rows={2} placeholder="Optional details…" defaultValue={editing?.note ?? ""}/></label>
      {error && <div className="form-error">{error}</div>}
      <div className="form-actions"><button type="button" className="secondary-button" onClick={closeForm}>Cancel</button><button className="primary-button" disabled={busy}>{busy ? "Saving…" : editing ? "Save expense" : "Add expense"}</button></div>
    </form></Modal>}

  </>;
}
