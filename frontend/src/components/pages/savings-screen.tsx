"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import type { Refresh } from "@/lib/data";
import {
  ArrowDown, ArrowRight, ArrowUp, CalendarClock, CalendarSync, Gift, Pencil, Banknote, Plus, Repeat, Target, Trash2, TrendingUp, Wallet,
} from "lucide-react";
import { MoveToSavingsDialog, savingsRate, savingsWallets } from "@/components/savings-move";
import { navigate } from "@/lib/navigation";
import { api } from "@/lib/api";
import type { SavingsContribution, SavingsGoal, SavingsKind } from "@/lib/types";
import {
  CATEGORY_COLORS, Empty, Metric, Modal, PageTitle, Panel, currencyOf, formatFullDay, formatMoney,
  prettyError, soft } from "@/components/ui";
import type { DataState } from "@/components/types";

const STATUS_LABEL: Record<string, string> = { active: "Saving", achieved: "Achieved", paused: "On hold" };

function isoDay(value: Date): string {
  return `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, "0")}-${String(value.getDate()).padStart(2, "0")}`;
}

function goalColor(goal: SavingsGoal, index: number): string {
  return CATEGORY_COLORS[index % CATEGORY_COLORS.length];
}

function deadlineLabel(goal: SavingsGoal): string {
  if (!goal.target_date) return "No target date";
  if (goal.days_left === null) return formatFullDay(goal.target_date);
  if (goal.days_left < 0) return `${Math.abs(goal.days_left)} days past target`;
  if (goal.days_left === 0) return "Target is today";
  return `${goal.days_left} days left`;
}

export function SavingsScreen({ data, refresh }: { data: DataState; refresh: Refresh }) {
  const spaceId = data.space?.id;
  const currency = currencyOf(data.user?.preferences);
  const goals = data.savingsGoals;
  const summary = data.savingsSummary;
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState<SavingsGoal | null>(null);
  const [contributing, setContributing] = useState<SavingsGoal | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [moving, setMoving] = useState(false);
  const [formKind, setFormKind] = useState<SavingsKind>("goal");
  const wallets = savingsWallets(data);
  const rate = savingsRate(data.user?.preferences);

  // Monthly musts are always filled first; each group keeps its own order.
  const monthly = goals.filter((goal) => goal.kind === "monthly");
  const saving = goals.filter((goal) => goal.kind !== "monthly");

  /** Moves a goal one place up or down within its group; the order is the order money fills them. */
  async function shift(group: SavingsGoal[], index: number, step: -1 | 1) {
    const target = index + step;
    if (target < 0 || target >= group.length) return;
    const moved = [...group];
    [moved[index], moved[target]] = [moved[target], moved[index]];
    const ids = (group === monthly ? [...moved, ...saving] : [...monthly, ...moved]).map((goal) => goal.id);
    try { await api.put(`/spaces/${spaceId}/savings-goals/order`, { ids }); await load(); }
    catch (reason) { setError(prettyError(reason)); }
  }

  // Goals live in the shared store; after a change only that slice is refetched.
  const load = () => refresh(["savings"]);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    const form = new FormData(event.currentTarget);
    const values = {
      title: String(form.get("title")),
      kind: formKind,
      note: form.get("note") || null,
      target_amount: Number(form.get("target_amount")),
      currency,
      target_date: formKind === "monthly" ? null : form.get("target_date") || null,
      status: String(form.get("status") || "active"),
    };
    try {
      if (editing) await api.patch(`/spaces/${spaceId}/savings-goals/${editing.id}`, values);
      else await api.post(`/spaces/${spaceId}/savings-goals`, values);
      closeForm(); await load();
    } catch (reason) { setError(prettyError(reason)); } finally { setBusy(false); }
  }

  async function archive(goal: SavingsGoal) {
    try { await api.delete(`/spaces/${spaceId}/savings-goals/${goal.id}`); await load(); }
    catch (reason) { setError(prettyError(reason)); }
  }

  function closeForm() { setShowForm(false); setEditing(null); }
  function openForm(kind: SavingsKind, goal: SavingsGoal | null = null) { setFormKind(goal?.kind ?? kind); setEditing(goal); setShowForm(true); }

  const active = saving.filter((goal) => goal.status === "active");

  function card(goal: SavingsGoal, index: number, group: SavingsGoal[]) {
    const color = goalColor(goal, goals.indexOf(goal));
    const money = goal.currency || currency;
    const isMonthly = goal.kind === "monthly";
    const overdue = !isMonthly && goal.days_left !== null && goal.days_left < 0 && goal.status === "active";
    const label = isMonthly && goal.status === "active" ? (goal.remaining_amount > 0 ? "Due this month" : "Done this month") : STATUS_LABEL[goal.status] ?? goal.status;
    return <article className={`savings-card ${isMonthly ? "monthly-card" : ""}`} key={goal.id}>
      <div className="savings-card-top">
        <span className="priority-chip" title="Priority: money fills goals in this order">{index + 1}</span>
        <span className="savings-icon" style={{ background: soft(color, 13), color }}>{isMonthly ? <Repeat size={16}/> : <Gift size={16}/>}</span>
        <span className={`status-badge ${goal.status === "achieved" || (isMonthly && goal.remaining_amount === 0) ? "completed" : goal.status}`}><i/>{label}</span>
        <div className="row-actions savings-card-actions">
          <button className="icon-button tiny-icon" title="Higher priority" aria-label={`Move ${goal.title} up`} disabled={index === 0} onClick={() => void shift(group, index, -1)}><ArrowUp size={13}/></button>
          <button className="icon-button tiny-icon" title="Lower priority" aria-label={`Move ${goal.title} down`} disabled={index === group.length - 1} onClick={() => void shift(group, index, 1)}><ArrowDown size={13}/></button>
          <button className="icon-button tiny-icon" title="Edit" onClick={() => openForm(goal.kind, goal)}><Pencil size={13}/></button>
          <button className="icon-button tiny-icon" title="Archive" onClick={() => void archive(goal)}><Trash2 size={13}/></button>
        </div>
      </div>
      <h3>{goal.title}</h3>
      {goal.note && <p>{goal.note}</p>}
      {isMonthly
        ? <div className="savings-amounts"><strong style={{ color }}>{formatMoney(goal.saved_this_month, money)}</strong><span>of {formatMoney(goal.target_amount, money)} this month</span></div>
        : <div className="savings-amounts"><strong style={{ color }}>{formatMoney(goal.saved_amount, money)}</strong><span>of {formatMoney(goal.target_amount, money)}</span></div>}
      <div className="thin-progress"><i style={{ width: `${goal.progress}%`, background: color }}/></div>
      <div className="savings-meta">
        {isMonthly
          ? <span><CalendarSync size={12}/> {goal.days_left === 0 ? "Last day of the month" : `${goal.days_left} days left this month`}</span>
          : <span className={overdue ? "overdue-text" : ""}><CalendarClock size={12}/> {deadlineLabel(goal)}</span>}
        <span>{goal.progress}%</span>
      </div>
      {isMonthly && goal.remaining_amount > 0 && <div className="savings-hint must-hint"><Wallet size={12}/> {formatMoney(goal.remaining_amount, money)} still needed this month</div>}
      {!isMonthly && goal.per_week_needed ? <div className="savings-hint"><Wallet size={12}/> Set aside about {formatMoney(goal.per_week_needed, money)} a week to make it</div> : null}
      <button className="savings-add" onClick={() => setContributing(goal)}><Plus size={14}/> Add to savings</button>
    </article>;
  }

  return <>
    <PageTitle title="Savings" description="Money set aside for the things, and the people, you are saving for."
      action={<><button className="secondary-button" onClick={() => openForm("goal")}><Plus size={16}/> New goal</button><button className="primary-button" onClick={() => setMoving(true)}><Banknote size={16}/> Move to savings</button></>}/>
    {error && <div className="form-error inline-error">{error}</div>}

    <section className="saving-plan" aria-label="How you save">
      <div><span>Savings wallet</span><strong>{wallets.length ? wallets.map((wallet) => wallet.name).join(", ") : "Not chosen"}</strong>
        {wallets.length ? <small>{formatMoney(data.accountSummary?.savings_balance ?? 0, currency)} in it</small> : <button className="text-button" onClick={() => navigate("/banks")}>Choose one <ArrowRight size={13}/></button>}</div>
      <div><span>From every income</span><strong>{rate ? `${rate}% first` : "Off"}</strong>
        <button className="text-button" onClick={() => navigate("/settings")}>{rate ? "Change" : "Turn on"} <ArrowRight size={13}/></button></div>
      <div><span>What&rsquo;s left at month end</span><strong>Move it from the dashboard</strong><small>Monthly musts fill first, then goals in order</small></div>
    </section>

    <div className="metric-grid">
      <Metric label="Must save this month" value={formatMoney(summary?.monthly_due ?? 0, currency, true)} note={summary?.monthly_required ? `Still due, of ${formatMoney(summary.monthly_required, currency)} every month` : "No monthly musts yet"} icon={Repeat}/>
      <Metric label="Saved this month" value={formatMoney(summary?.saved_this_month ?? 0, currency, true)} note="Put aside since the 1st" icon={TrendingUp} tone="blue"/>
      <Metric label="Total saved" value={formatMoney(summary?.saved_total ?? 0, currency, true)} note="Across all your savings" icon={Banknote} tone="green"/>
      <Metric label="Goals still to go" value={formatMoney(summary?.remaining_total ?? 0, currency, true)} note={`${summary?.active_goals ?? 0} goals in progress`} icon={Target} tone="violet"/>
    </div>

    <section className="savings-section">
      <div className="savings-section-head">
        <div><h2>Every month</h2><p>Musts you set aside each month, filled before anything else.</p></div>
        <button className="text-button" onClick={() => openForm("monthly")}><Plus size={14}/> Add a monthly must</button>
      </div>
      <div className="savings-grid">
        {monthly.map((goal, index) => card(goal, index, monthly))}
        {!monthly.length && <button className="savings-empty-card" onClick={() => openForm("monthly")}><Repeat size={18}/><strong>Add a monthly must</strong><span>Rent share, a course fee, a fixed amount for later: whatever you must put aside every month.</span></button>}
      </div>
    </section>

    <section className="savings-section">
      <div className="savings-section-head">
        <div><h2>Saving up for</h2><p>{summary?.target_total ? `${formatMoney(summary.saved_total - (summary.monthly_saved ?? 0), currency)} of ${formatMoney(summary.target_total, currency)} so far, filled in this order.` : "One-off goals, filled in this order."}</p></div>
        <button className="text-button" onClick={() => openForm("goal")}><Plus size={14}/> Add a goal</button>
      </div>
      <div className="savings-grid">
        {saving.map((goal, index) => card(goal, index, saving))}
        {!saving.length && <div className="savings-empty"><Empty message="Create a savings goal, such as a gift, a trip or a cushion, and start putting money aside."/></div>}
      </div>
    </section>

    {active.some((goal) => goal.target_date) && <Panel title="Next up" subtitle="Goals with a date approaching">
      <div className="compact-list">{[...active].filter((goal) => goal.target_date).sort((a, b) => (a.target_date ?? "").localeCompare(b.target_date ?? "")).slice(0, 5).map((goal) => <div className="goal-progress-row" key={goal.id}>
        <div className="goal-row-head"><strong>{goal.title}</strong><span>{formatMoney(goal.remaining_amount, goal.currency || currency)} to go, {deadlineLabel(goal).toLowerCase()}</span></div>
        <div className="thin-progress"><i style={{ width: `${goal.progress}%`, background: goalColor(goal, goals.indexOf(goal)) }}/></div>
      </div>)}</div>
    </Panel>}

    {showForm && <Modal title={editing ? `Edit ${editing.title}` : formKind === "monthly" ? "New monthly must" : "New savings goal"} onClose={closeForm}><form className="entity-form" onSubmit={save}>
      <div className="field">
        <span className="field-label">Type</span>
        <div className="view-tabs kind-tabs" role="radiogroup" aria-label="Type of saving">
          <button type="button" role="radio" aria-checked={formKind === "goal"} className={`view-tab ${formKind === "goal" ? "selected" : ""}`} onClick={() => setFormKind("goal")}><Gift size={14}/> Save up for something</button>
          <button type="button" role="radio" aria-checked={formKind === "monthly"} className={`view-tab ${formKind === "monthly" ? "selected" : ""}`} onClick={() => setFormKind("monthly")}><Repeat size={14}/> Must save every month</button>
        </div>
        <span className="field-hint">{formKind === "monthly" ? "Filled first every month, before your other goals. It starts again on the 1st." : "Saved up once, until it reaches the amount."}</span>
      </div>
      <label>{formKind === "monthly" ? "What is it for?" : "What are you saving for?"}<input required name="title" maxLength={160} placeholder={formKind === "monthly" ? "e.g. University fee" : "e.g. Bilal's birthday gift"} defaultValue={editing?.title}/></label>
      <label>Note<textarea name="note" rows={2} placeholder="Optional" defaultValue={editing?.note ?? ""}/></label>
      <div className="form-grid">
        <label>{formKind === "monthly" ? `Amount every month (${currency})` : `Target amount (${currency})`}<input required name="target_amount" type="number" min="0.01" step="0.01" placeholder="0.00" defaultValue={editing?.target_amount}/></label>
        {formKind === "goal" && <label>Target date<input type="date" name="target_date" defaultValue={editing?.target_date ?? ""}/></label>}
      </div>
      <div className="form-grid">
        <label>Status<select name="status" defaultValue={editing?.status ?? "active"}><option value="active">Saving</option><option value="paused">On hold</option>{formKind === "goal" && <option value="achieved">Achieved</option>}</select></label>
      </div>
      {error && <div className="form-error">{error}</div>}
      <div className="form-actions"><button type="button" className="secondary-button" onClick={closeForm}>Cancel</button><button className="primary-button" disabled={busy}>{busy ? "Saving…" : editing ? "Save goal" : "Create goal"}</button></div>
    </form></Modal>}

    {moving && <MoveToSavingsDialog data={data} refresh={refresh} onClose={() => setMoving(false)}/>}
    {contributing && <ContributionsDialog spaceId={spaceId!} goal={contributing} currency={currency} onClose={() => { setContributing(null); void load(); }}/>}
  </>;
}

function ContributionsDialog({ spaceId, goal, currency, onClose }: { spaceId: string; goal: SavingsGoal; currency: string; onClose: () => void }) {
  const [items, setItems] = useState<SavingsContribution[]>([]);
  const [saved, setSaved] = useState(goal.saved_amount);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const reload = useCallback(async () => {
    try {
      const rows = await api.get<SavingsContribution[]>(`/spaces/${spaceId}/savings-goals/${goal.id}/contributions`);
      setItems(rows); setSaved(rows.reduce((total, row) => total + row.amount, 0));
    } catch (reason) { setError(prettyError(reason)); }
  }, [spaceId, goal.id]);

  useEffect(() => {
    let live = true;
    api.get<SavingsContribution[]>(`/spaces/${spaceId}/savings-goals/${goal.id}/contributions`)
      .then((rows) => {
        if (!live) return;
        setItems(rows); setSaved(rows.reduce((total, row) => total + row.amount, 0));
      })
      .catch((reason: unknown) => { if (live) setError(prettyError(reason)); });
    return () => { live = false; };
  }, [spaceId, goal.id]);

  async function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    const element = event.currentTarget; const form = new FormData(element);
    try {
      await api.post(`/spaces/${spaceId}/savings-goals/${goal.id}/contributions`, {
        amount: Number(form.get("amount")),
        happened_on: String(form.get("happened_on")),
        note: form.get("note") || null,
      });
      element.reset(); await reload();
    } catch (reason) { setError(prettyError(reason)); } finally { setBusy(false); }
  }

  async function remove(item: SavingsContribution) {
    try { await api.delete(`/spaces/${spaceId}/savings-contributions/${item.id}`); await reload(); }
    catch (reason) { setError(prettyError(reason)); }
  }

  const progress = goal.target_amount ? Math.min(100, Math.round(saved / goal.target_amount * 100)) : 0;

  return <Modal title={`Savings · ${goal.title}`} onClose={onClose}>
    <div className="modal-body">
    <div className="contribution-head">
      <div><strong>{formatMoney(saved, goal.currency || currency)}</strong><span>of {formatMoney(goal.target_amount, goal.currency || currency)}</span></div>
      <span className="date-pill">{progress}%</span>
    </div>
    <div className="thin-progress"><i style={{ width: `${progress}%` }}/></div>
    <form className="category-form contribution-form" onSubmit={add}>
      <input name="amount" required type="number" step="0.01" placeholder={`Amount (${currency})`} aria-label="Amount"/>
      <input name="happened_on" required type="date" defaultValue={isoDay(new Date())} aria-label="Date"/>
      <input name="note" maxLength={200} placeholder="Note (optional)" aria-label="Note"/>
      <button className="primary-button" disabled={busy} aria-label="Add contribution"><Plus size={14}/></button>
    </form>
    <p className="contribution-tip">Use a negative amount to record money you took back out.</p>
    {error && <div className="form-error milestone-error">{error}</div>}
    {items.length ? <div className="category-list">{items.map((item) => <div className="category-row" key={item.id}>
      <span className={`breakdown-dot ${item.amount < 0 ? "withdraw-dot" : ""}`}/>
      <div className="category-copy"><strong>{formatMoney(item.amount, goal.currency || currency)}</strong><span>{formatFullDay(item.happened_on)}{item.note ? ` · ${item.note}` : ""}</span></div>
      <button className="icon-button" title="Remove entry" onClick={() => void remove(item)}><Trash2 size={14}/></button>
    </div>)}</div> : <Empty message="No contributions yet. Add the first amount you set aside."/>}
    </div>
  </Modal>;
}
