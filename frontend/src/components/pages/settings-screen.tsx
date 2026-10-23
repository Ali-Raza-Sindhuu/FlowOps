"use client";

import { useState, type FormEvent } from "react";
import { CheckCircle2, House } from "lucide-react";
import { api } from "@/lib/api";
import { PageTitle, Panel, prettyError } from "@/components/ui";
import type { DataState } from "@/components/types";

export function SettingsScreen({ data, refresh }: { data: DataState; refresh: () => void }) {
  const [saving, setSaving] = useState(false); const [notice, setNotice] = useState(""); const [error, setError] = useState("");
  async function save(event: FormEvent<HTMLFormElement>) { event.preventDefault(); setSaving(true); setNotice(""); setError(""); const form = new FormData(event.currentTarget); try { await api.patch("/users/me", { display_name: form.get("display_name"), timezone: form.get("timezone"), preferences: data.user?.preferences ?? {} }); setNotice("Your profile was updated."); refresh(); } catch (reason) { setError(prettyError(reason)); } finally { setSaving(false); } }
  return <><PageTitle eyebrow="MAKE IT YOURS" title="Settings" description="A few details that help FlowOps fit your day."/><div className="settings-layout"><Panel title="Your profile" subtitle="These details shape your personal workspace"><form className="settings-form" onSubmit={save}><label>Display name<input name="display_name" defaultValue={data.user?.display_name} required maxLength={120}/></label><label>Email address<input value={data.user?.email ?? ""} readOnly disabled/></label><label>Time zone<select name="timezone" defaultValue={data.user?.timezone ?? "UTC"}>{["UTC", "Asia/Karachi", "America/New_York", "America/Los_Angeles", "Europe/London", "Europe/Berlin", "Asia/Dubai", "Asia/Tokyo", "Australia/Sydney"].map((tz) => <option key={tz}>{tz}</option>)}</select><small>Used for your daily dashboard, habit check-ins, and calendar.</small></label>{notice && <div className="form-success"><CheckCircle2 size={15}/>{notice}</div>}{error && <div className="form-error">{error}</div>}<button className="primary-button" disabled={saving}>{saving ? "Saving…" : "Save changes"}</button></form></Panel><Panel title="Your space" subtitle="Private by default"><div className="settings-space"><div className="space-glyph"><House size={17}/></div><div><strong>{data.space?.name ?? "Personal space"}</strong><span>Only you can access your personal data.</span></div><span className="status-badge active"><i/>PRIVATE</span></div><div className="settings-api"><span>CONNECTED API</span><strong>FlowOps REST API</strong><small>Requests use your authenticated personal-space session.</small></div></Panel></div></>;
}
