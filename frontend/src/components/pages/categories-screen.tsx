"use client";

import { useState, type FormEvent } from "react";
import { Pencil, Plus, Tags, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import type { Refresh } from "@/lib/data";
import type { ExpenseCategory } from "@/lib/types";
import { CATEGORY_COLORS, PageTitle, currencyOf, formatMoney, prettyError, soft } from "@/components/ui";
import type { DataState } from "@/components/types";
import { CATEGORY_ICONS, CategoryIcon } from "@/components/category-icons";

function categoryColor(category: ExpenseCategory | undefined, index: number): string {
  return CATEGORY_COLORS[index % CATEGORY_COLORS.length];
}

export function CategoriesScreen({ data, refresh }: { data: DataState; refresh: Refresh }) {
  const spaceId = data.space?.id;
  const currency = currencyOf(data.user?.preferences);
  const spending = data.expenseSummary;
  const items = data.expenseCategories;
  const [editing, setEditing] = useState<ExpenseCategory | null>(null);
  const [name, setName] = useState("");
  const [budget, setBudget] = useState("");
  const color = "var(--accent)";
  const [icon, setIcon] = useState("tag");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function startNew() {
    setEditing(null); setName(""); setBudget(""); setIcon("tag"); setError("");
  }

  function startEdit(category: ExpenseCategory) {
    setEditing(category); setName(category.name); setError("");
    setBudget(category.monthly_budget ? String(category.monthly_budget) : "");
  }

  // Categories live in the shared store with the expenses they sort.
  const reload = () => refresh(["expenses"]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!name.trim()) { setError("Give the category a name."); return; }
    setBusy(true); setError("");
    const values = { name: name.trim(), icon, monthly_budget: budget ? Number(budget) : null };
    try {
      if (editing) await api.patch(`/spaces/${spaceId}/expense-categories/${editing.id}`, values);
      else await api.post(`/spaces/${spaceId}/expense-categories`, values);
      await reload(); startNew();
    } catch (reason) { setError(prettyError(reason)); } finally { setBusy(false); }
  }

  async function archive(category: ExpenseCategory) {
    try {
      await api.delete(`/spaces/${spaceId}/expense-categories/${category.id}`);
      if (editing?.id === category.id) startNew();
      await reload();
    } catch (reason) { setError(prettyError(reason)); }
  }

  return <>
    <PageTitle title="Categories" description="Sort your spending, and set a monthly budget where you want one."/>
    <div className="category-manager category-page">
      <form className="category-editor" onSubmit={submit}>
        <div className="category-editor-head">
          <strong>{editing ? `Edit “${editing.name}”` : "New category"}</strong>
          {editing && <button type="button" className="text-button" onClick={startNew}><Plus size={14}/> New instead</button>}
        </div>

        <div className="category-preview" style={{ borderColor: soft(color, 33), background: soft(color, 7) }}>
          <span className="category-badge" style={{ background: soft(color, 15), color }}><CategoryIcon name={icon} size={20}/></span>
          <div><strong>{name.trim() || "Category name"}</strong><span>{budget ? `${formatMoney(Number(budget), currency)} a month` : "No monthly budget"}</span></div>
        </div>

        <label className="field">
          <span className="field-label">Name</span>
          <input value={name} onChange={(event) => setName(event.target.value)} maxLength={80} placeholder="e.g. Groceries"/>
        </label>

        <label className="field">
          <span className="field-label">Monthly budget <em>optional</em></span>
          <span className="money-input"><span>{currency}</span><input value={budget} onChange={(event) => setBudget(event.target.value)} type="number" min="0" step="1" inputMode="decimal" placeholder="0"/></span>
          <span className="field-hint">You’ll see when spending in this category goes over it.</span>
        </label>

        <div className="field">
          <span className="field-label">Icon</span>
          <div className="icon-picker" role="radiogroup" aria-label="Category icon">
            {Object.entries(CATEGORY_ICONS).map(([key, entry]) => <button type="button" key={key} role="radio" aria-checked={icon === key} title={entry.label}
              className={`icon-choice ${icon === key ? "picked" : ""}`} style={icon === key ? { borderColor: color, color, background: soft(color, 12) } : undefined}
              onClick={() => setIcon(key)}><entry.icon size={18}/></button>)}
          </div>
        </div>

        {error && <div className="form-error">{error}</div>}
        <div className="form-actions">
          {editing && <button type="button" className="secondary-button" onClick={startNew}>Cancel</button>}
          <button className="primary-button" disabled={busy}>{busy ? "Saving…" : editing ? "Save changes" : <><Plus size={16}/> Create category</>}</button>
        </div>
      </form>

      <div className="category-collection">
        <div className="category-collection-head"><strong>Your categories</strong><span>{items.length}</span><em>Spending this month</em></div>
        {items.length ? <div className="category-list">{items.map((category, index) => {
          const tint = categoryColor(category, index);
          const spent = spending?.by_category.find((entry) => entry.category_id === category.id)?.total ?? 0;
          const limit = category.monthly_budget ?? 0;
          const used = limit ? Math.min(100, Math.round(spent / limit * 100)) : 0;
          return <div className={`category-row ${editing?.id === category.id ? "selected" : ""}`} key={category.id}>
            <span className="category-badge" style={{ background: soft(tint, 15), color: tint }}><CategoryIcon name={category.icon} size={17}/></span>
            <div className="category-copy">
              <strong>{category.name}</strong>
              <span>{limit ? `${formatMoney(spent, currency)} of ${formatMoney(limit, currency)} this month` : spent ? `${formatMoney(spent, currency)} this month, no budget` : "No budget set"}</span>
              {limit > 0 && <div className="thin-progress"><i style={{ width: `${used}%`, background: spent > limit ? "var(--accent)" : tint }}/></div>}
            </div>
            <div className="row-actions">
              <button className="icon-button" title="Edit category" onClick={() => startEdit(category)}><Pencil size={15}/></button>
              <button className="icon-button" title="Archive category" onClick={() => void archive(category)}><Trash2 size={15}/></button>
            </div>
          </div>; })}</div> : <div className="category-empty"><Tags size={22}/><strong>No categories yet</strong><span>Create one, such as Food, Transport or Bills, to sort your spending.</span></div>}
      </div>
    </div>
  </>;
}
