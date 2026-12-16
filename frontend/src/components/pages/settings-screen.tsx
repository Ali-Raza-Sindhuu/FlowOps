"use client";

import { useState, type FormEvent } from "react";
import { ArrowRight, CheckCircle2, LockKeyhole, Banknote } from "lucide-react";
import { api } from "@/lib/api";
import { CURRENCIES, PageTitle, Panel, currencyOf, prettyError } from "@/components/ui";
import { ThemeToggle } from "@/components/theme-toggle";
import type { DataState } from "@/components/types";
import type { Refresh } from "@/lib/data";
import { navigate } from "@/lib/navigation";
import { savingsRate, savingsWallets } from "@/components/savings-move";

const TIMEZONES = ["UTC", "Asia/Karachi", "America/New_York", "America/Los_Angeles", "Europe/London", "Europe/Berlin", "Asia/Dubai", "Asia/Tokyo", "Australia/Sydney"];

/** Saves one form's fields to the profile and reports the outcome in place. */
function useProfileSave(refresh: Refresh) {
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  async function save(values: Record<string, unknown>, done: string) {
    setSaving(true); setNotice(""); setError("");
    try {
      await api.patch("/users/me", values);
      await refresh(["user", "expenses", "income", "accounts"]);
      setNotice(done);
    } catch (reason) { setError(prettyError(reason)); } finally { setSaving(false); }
  }
  return { saving, notice, error, save };
}

function Outcome({ notice, error }: { notice: string; error: string }) {
  return <>{notice && <div className="form-success"><CheckCircle2 size={15}/>{notice}</div>}{error && <div className="form-error">{error}</div>}</>;
}

export function ProfileScreen({ data, refresh }: { data: DataState; refresh: Refresh }) {
  const { saving, notice, error, save } = useProfileSave(refresh);
  const user = data.user;
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void save({ display_name: form.get("display_name"), timezone: form.get("timezone") }, "Profile saved.");
  }
  return <>
    <PageTitle title="Profile" description="Your name and the time zone your dates follow."/>
    <div className="settings-layout">
      <Panel title="Your details">
        <form className="settings-form" onSubmit={submit}>
          <label>Display name<input name="display_name" defaultValue={user?.display_name} required maxLength={120}/></label>
          <label>Email address<input value={user?.email ?? ""} readOnly disabled/></label>
          <label>Time zone<select name="timezone" defaultValue={user?.timezone ?? "UTC"}>{TIMEZONES.map((tz) => <option key={tz}>{tz}</option>)}</select><small>Used for dates across your expenses and savings.</small></label>
          <Outcome notice={notice} error={error}/>
          <button className="primary-button" disabled={saving}>{saving ? "Saving…" : "Save profile"}</button>
        </form>
      </Panel>
    </div>
  </>;
}

function SavingPanel({ data, refresh }: { data: DataState; refresh: Refresh }) {
  const { saving, notice, error, save } = useProfileSave(refresh);
  const wallets = savingsWallets(data);
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const rate = Number(form.get("savings_rate") || 0);
    void save({ preferences: {
      ...(data.user?.preferences ?? {}), savings_rate: rate,
      nightly_sweep: form.get("nightly_sweep") === "on",
      sweep_account_id: form.get("sweep_account_id") || null,
    } }, "Saving settings saved.");
  }
  return <Panel title="Saving">
    <form className="settings-form" onSubmit={submit}>
      <label>Save from every income (%)<input name="savings_rate" type="number" min="0" max="100" step="1" inputMode="numeric" defaultValue={savingsRate(data.user?.preferences) || ""} placeholder="e.g. 20"/>
        <small>When you log income, this share is moved to your savings wallet first. Leave empty to turn it off.</small></label>
      <label className="switch-row"><input type="checkbox" role="switch" name="nightly_sweep" defaultChecked={data.user?.preferences?.["nightly_sweep"] !== false}/>
        <span className="switch" aria-hidden/><span><span className="switch-title">Suggest moving everything to savings after midnight</span><small>Each night, what your other accounts hold is listed in Notifications for you to confirm.</small></span></label>
      {wallets.length > 1 && <label>Move it to<select name="sweep_account_id" defaultValue={String(data.user?.preferences?.["sweep_account_id"] ?? wallets[0].id)}>
        {wallets.map((wallet) => <option key={wallet.id} value={wallet.id}>{wallet.name}</option>)}</select></label>}
      <div className="settings-wallet">
        <Banknote size={16}/>
        <span>{wallets.length ? <>Savings go to <strong>{wallets.map((wallet) => wallet.name).join(", ")}</strong></> : "No savings wallet chosen yet"}</span>
        <button type="button" className="text-button" onClick={() => navigate("/banks")}>{wallets.length ? "Change" : "Choose"} <ArrowRight size={14}/></button>
      </div>
      <Outcome notice={notice} error={error}/>
      <button className="primary-button" disabled={saving}>{saving ? "Saving…" : "Save"}</button>
    </form>
  </Panel>;
}

export function SettingsScreen({ data, refresh }: { data: DataState; refresh: Refresh }) {
  const { saving, notice, error, save } = useProfileSave(refresh);
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void save({ preferences: { ...(data.user?.preferences ?? {}), currency: String(form.get("currency")) } }, "Settings saved.");
  }
  return <>
    <PageTitle title="Settings" description="How amounts are shown, how you save, and how FlowOps looks."/>
    <div className="settings-layout">
      <div className="settings-side">
      <Panel title="Money">
        <form className="settings-form" onSubmit={submit}>
          <label>Currency<select name="currency" defaultValue={currencyOf(data.user?.preferences)}>{CURRENCIES.map((item) => <option key={item.code} value={item.code}>{item.label}</option>)}</select><small>Used across your expenses, income and savings goals.</small></label>
          <Outcome notice={notice} error={error}/>
          <button className="primary-button" disabled={saving}>{saving ? "Saving…" : "Save settings"}</button>
        </form>
      </Panel>
      <SavingPanel data={data} refresh={refresh}/>
      </div>
      <div className="settings-side">
        <Panel title="Appearance"><div className="settings-row"><span>Theme</span><ThemeToggle/></div></Panel>
        <Panel title="Privacy"><div className="settings-row"><LockKeyhole size={16}/><span>Your data is private to your account.</span></div></Panel>
      </div>
    </div>
  </>;
}
