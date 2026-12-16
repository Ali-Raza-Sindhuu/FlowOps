"use client";

import { useState } from "react";
import {
  ArrowDownRight, ArrowRight, ArrowUpRight, HandCoins, Banknote, Plus, Receipt, Repeat, Target, Wallet,
} from "lucide-react";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis } from "recharts";
import { ACCENT, CHART_TOOLTIP, Deferred, currencyOf, formatDay, formatMoney } from "@/components/ui";
import type { DataState } from "@/components/types";
import { navigate } from "@/lib/navigation";
import { AccountIcon } from "@/components/accounts";
import { CategoryIcon } from "@/components/category-icons";
import { MoveToSavingsDialog } from "@/components/savings-move";
import type { Refresh } from "@/lib/data";

function greeting(hour: number): string {
  return hour < 12 ? "morning" : hour < 17 ? "afternoon" : "evening";
}

/** A card heading: a small icon in a soft square, the title, and an optional link on the right. */
function CardHead({ icon: Icon, title, href, link }: { icon: typeof Wallet; title: string; href?: string; link?: string }) {
  return <div className="db-head">
    <span className="db-icon"><Icon size={14}/></span>
    <h2>{title}</h2>
    {href && <button className="db-link" onClick={() => navigate(href)}>{link} <ArrowRight size={13}/></button>}
  </div>;
}

function Change({ pct, upIsBad = true }: { pct: number | null; upIsBad?: boolean }) {
  if (pct === null) return <>this month</>;
  const up = pct > 0;
  return <span className={`db-change ${up === upIsBad ? "is-bad" : ""}`}>
    {up ? <ArrowUpRight size={12}/> : <ArrowDownRight size={12}/>}{Math.abs(pct)}%<em>vs last month</em>
  </span>;
}

export function DashboardScreen({ data, refresh }: { data: DataState; refresh: Refresh }) {
  const [sweeping, setSweeping] = useState<number | null>(null);
  const currency = currencyOf(data.user?.preferences);
  const money = (value: number) => formatMoney(value, currency);
  const spending = data.expenseSummary;
  const savings = data.savingsSummary;
  const banks = data.accountSummary;
  const now = new Date();

  // With accounts, follow the real money in the everyday accounts, so what is left is what they hold.
  const flow = banks?.count
    ? { carried: banks.carried_over, received: banks.month_received, spent: banks.month_spent, saved: banks.month_to_savings, fromSavings: banks.month_spent_from_savings }
    : { carried: 0, received: data.incomeSummary?.total ?? 0, spent: spending?.total ?? 0, saved: savings?.saved_this_month ?? 0, fromSavings: 0 };
  const had = flow.carried + flow.received;
  const left = had - flow.spent - flow.saved;
  const over = left < 0;
  const scale = Math.max(had, flow.spent + flow.saved, 1);
  const share = (value: number) => `${Math.max(0, value) / scale * 100}%`;
  const due = savings?.monthly_due ?? 0;
  // Spread what is left over the rest of the month, today included.
  const daysLeft = new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate() - now.getDate() + 1;

  const days = (spending?.by_day ?? []).map((day) => ({ day: formatDay(day.date), spent: day.total }));
  const peak = days.reduce((best, day, index) => day.spent > (days[best]?.spent ?? 0) ? index : best, 0);
  const goals = data.savingsGoals.filter((goal) => goal.status === "active")
    .sort((a, b) => Number(b.kind === "monthly") - Number(a.kind === "monthly"));
  const recent = [...data.expenses].sort((a, b) => b.spent_on.localeCompare(a.spent_on)).slice(0, 5);
  const categories = spending?.by_category.slice(0, 5) ?? [];

  return <div className="db">
    <header className="db-title">
      <h1>Good {greeting(now.getHours())}, {data.user?.display_name?.split(" ")[0] ?? "there"}</h1>
      <p>{now.toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}</p>
    </header>

    <div className="db-grid">
      <section className="db-card db-hero" aria-label="This month">
        <CardHead icon={Wallet} title={over ? "Spent more than you had" : "Left to use"}/>
        <div className={`db-hero-amount ${over ? "is-over" : ""}`}>{over ? "−" : ""}{money(Math.abs(left))}</div>
        <div className="db-notes">
          <span>of {money(had)} you had this month</span>
          {flow.fromSavings > 0 && <span><Banknote size={12}/> {money(flow.fromSavings)} spent from savings</span>}
          {due > 0 && <span className="is-accent"><Repeat size={12}/> {money(due)} due for monthly musts</span>}
        </div>
        <div className="db-bar" role="img" aria-label={`Spent ${money(flow.spent)}, saved ${money(flow.saved)}, ${over ? "over by" : "left"} ${money(Math.abs(left))}`}>
          <i className="is-spent" style={{ width: share(flow.spent) }}/>
          <i className="is-saved" style={{ width: share(flow.saved) }}/>
        </div>
        <div className="db-legend">
          <span><i className="is-spent"/>Spent {money(flow.spent)}</span>
          <span><i className="is-saved"/>Saved {money(flow.saved)}</span>
          {!over && <span><i/>Left {money(left)}</span>}
        </div>
        {left > 0 && <div className="db-allowance"><strong>{money(Math.floor(left / daysLeft * 100) / 100)}</strong>a day for the {daysLeft === 1 ? "last day" : `${daysLeft} days`} left this month</div>}
        <div className="db-actions">
          {left > 0
            ? <button className="db-btn is-dark" onClick={() => setSweeping(left)}><Banknote size={14}/> Move to savings</button>
            : <button className="db-btn is-dark" onClick={() => navigate("/income")}><HandCoins size={14}/> Log income</button>}
          <button className="db-btn" onClick={() => navigate("/expenses")}><Plus size={14}/> Add expense</button>
          {left > 0 && <button className="db-btn" onClick={() => navigate("/income")}><HandCoins size={14}/> Log income</button>}
        </div>
      </section>

      <div className="db-tiles">
        <section className="db-card db-tile">
          <CardHead icon={Wallet} title="Already had"/>
          <strong>{money(flow.carried)}</strong>
          <small>before this month</small>
        </section>
        <section className="db-card db-tile">
          <CardHead icon={HandCoins} title="Received"/>
          <strong>{money(flow.received)}</strong>
          <small>this month</small>
        </section>
        <section className="db-card db-tile">
          <CardHead icon={Receipt} title="Spent"/>
          <strong>{money(flow.spent)}</strong>
          <small><Change pct={spending?.change_pct ?? null}/></small>
        </section>
        <button className="db-card db-tile db-orange" onClick={() => navigate("/banks")}>
          <CardHead icon={Wallet} title="Your money"/>
          <strong>{money(banks?.total_balance ?? 0)}</strong>
          <small>{banks?.savings_balance
            ? <>{money(banks.spendable_balance)} to spend, {money(banks.savings_balance)} saved</>
            : `${banks?.count ?? 0} account${banks?.count === 1 ? "" : "s"}`}</small>
        </button>
      </div>

      <section className="db-card db-chart">
        <CardHead icon={Receipt} title="Spending this month" href="/expenses" link="All expenses"/>
        <div className="db-chart-total">
          <strong>{money(spending?.total ?? 0)}</strong>
          <span>{money(Math.round(spending?.daily_average ?? 0))} a day on average, {money(spending?.previous_total ?? 0)} last month</span>
        </div>
        <div className="db-chart-area">{days.length ? <Deferred><ResponsiveContainer width="100%" height="100%">
          <BarChart data={days} margin={{ top: 8, right: 0, left: 0, bottom: 0 }} barCategoryGap="22%">
            <XAxis dataKey="day" tickLine={false} axisLine={false} tick={{ fill: "var(--ink-3)", fontSize: 11, fontFamily: "Manrope, sans-serif" }} minTickGap={18}/>
            <Tooltip contentStyle={CHART_TOOLTIP} cursor={{ fill: "var(--card-2)" }} formatter={(value) => [money(Number(value ?? 0)), "Spent"]}/>
            <Bar dataKey="spent" radius={[6, 6, 6, 6]} minPointSize={3}>
              {days.map((day, index) => <Cell key={day.day} fill={index === peak && day.spent > 0 ? ACCENT : "var(--card-3)"}/>)}
            </Bar>
          </BarChart>
        </ResponsiveContainer></Deferred> : <p className="db-empty">Log an expense to see your spending by day.</p>}</div>
      </section>

      <section className="db-card db-goals">
        <div className="db-head">
          <span className="db-icon"><Target size={14}/></span>
          <h2>Savings goals</h2>
          <button className="db-btn is-light" onClick={() => navigate("/savings")}><Plus size={13}/> New goal</button>
        </div>
        {goals.length ? <ul className="db-goal-list">{goals.slice(0, 5).map((goal) => {
          const unit = goal.currency || currency;
          const saved = goal.kind === "monthly" ? goal.saved_this_month : goal.saved_amount;
          return <li key={goal.id}>
            <span className="db-goal-name">{goal.kind === "monthly" ? <Repeat size={13} aria-label="Every month"/> : <Target size={13}/>}{goal.title}</span>
            <span className="db-goal-pct">{goal.progress}%</span>
            <span className="db-goal-bar"><i style={{ width: `${Math.min(goal.progress, 100)}%` }}/></span>
            <span className="db-goal-amount">{formatMoney(saved, unit)} <em>/ {formatMoney(goal.target_amount, unit)}{goal.kind === "monthly" ? " a month" : ""}</em></span>
          </li>;
        })}</ul> : <p className="db-empty">Name something to save for, or a must for every month.</p>}
        <button className="db-link" onClick={() => navigate("/savings")}>All goals <ArrowRight size={13}/></button>
      </section>

      <section className="db-card db-third">
        <CardHead icon={Wallet} title="Accounts" href="/banks" link={banks?.count ? "Manage" : "Add"}/>
        {banks?.count ? <ul className="db-rows">{banks.accounts.map((account) => <li key={account.id}>
          <span className="db-icon"><AccountIcon kind={account.kind} size={14}/></span>
          <span className="db-row-main"><span>{account.name}</span>{account.is_savings && <em>Savings</em>}</span>
          <span className="db-row-amount">{money(account.balance)}</span>
        </li>)}</ul> : <p className="db-empty">Add your banks, wallets and cash.</p>}
      </section>

      <section className="db-card db-third">
        <CardHead icon={Banknote} title="Where it went" href="/expenses" link="Breakdown"/>
        {categories.length ? <ul className="db-rows db-split">{categories.map((item, index) => <li key={item.category_id ?? "none"}>
          <span className="db-row-main"><span>{item.name}</span></span>
          <span className="db-row-amount">{money(item.total)}</span>
          <span className="db-split-bar"><i className={index === 0 ? "is-top" : ""} style={{ width: `${item.share}%` }}/></span>
        </li>)}</ul> : <p className="db-empty">Give expenses a category to see where money goes.</p>}
      </section>

      <section className="db-card db-third">
        <CardHead icon={Receipt} title="Recent expenses" href="/expenses" link="View all"/>
        {recent.length ? <ul className="db-rows">{recent.map((expense) => {
          const category = data.expenseCategories.find((entry) => entry.id === expense.category_id);
          return <li key={expense.id}>
            <span className="db-icon"><CategoryIcon name={category?.icon} size={14}/></span>
            <span className="db-row-main"><span>{expense.description}</span><small>{category?.name ?? "No category"}, {formatDay(expense.spent_on)}</small></span>
            <span className="db-row-amount">{formatMoney(expense.amount, expense.currency || currency)}</span>
          </li>;
        })}</ul> : <p className="db-empty">Nothing logged yet.</p>}
      </section>
    </div>

    {sweeping !== null && <MoveToSavingsDialog data={data} refresh={refresh} amount={sweeping} title="Save what's left this month" note="Left over this month" onClose={() => setSweeping(null)}/>}
  </div>;
}
