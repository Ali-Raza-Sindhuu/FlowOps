"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { ArrowRight, LoaderCircle } from "lucide-react";
import { api } from "@/lib/api";
import { prettyError } from "@/components/ui";
import type { Session } from "@/lib/types";

export function AuthScreen({ mode, onAuth }: { mode: "login" | "register"; onAuth: (session: Session) => void }) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const isRegister = mode === "register";
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setPending(true); setError("");
    const form = new FormData(event.currentTarget);
    const payload: Record<string, string> = { email: String(form.get("email")), password: String(form.get("password")) };
    if (isRegister) {
      payload.display_name = String(form.get("display_name"));
      payload.timezone = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
    }
    try { onAuth(await api.post<Session>(isRegister ? "/auth/register" : "/auth/login", payload)); }
    catch (reason) { setError(prettyError(reason)); }
    finally { setPending(false); }
  }
  return <main className="auth-screen"><div className="auth-orbit orbit-one" /><div className="auth-orbit orbit-two" /><section className="auth-card"><Link href="/dashboard" className="brand-row auth-brand"><div className="brand-mark">F</div><span className="brand-name">flowops<span>.</span></span></Link><div className="eyebrow"><span className="status-dot" /> YOUR PERSONAL OPERATING SYSTEM</div><h1>{isRegister ? "Make room for what matters." : "Good to see you again."}</h1><p className="auth-subtitle">{isRegister ? "Bring your goals, routines, and plans into one calm, focused space." : "Sign in to pick up where you left off."}</p>
    <form className="auth-form" onSubmit={submit}>
      {isRegister && <label>Your name<input required name="display_name" autoComplete="name" placeholder="How should we call you?" maxLength={120} /></label>}
      <label>Email address<input required name="email" type="email" autoComplete="email" placeholder="you@example.com" /></label>
      <label>Password<input required name="password" type="password" autoComplete={isRegister ? "new-password" : "current-password"} minLength={isRegister ? 12 : 1} placeholder={isRegister ? "At least 12 characters" : "Your password"} /></label>
      {error && <div className="form-error">{error}</div>}
      <button className="primary-button auth-submit" disabled={pending}>{pending ? <LoaderCircle className="spin" size={16} /> : null}{isRegister ? "Create your space" : "Sign in"}<ArrowRight size={16} /></button>
    </form>
    <p className="auth-switch">{isRegister ? "Already have an account?" : "New to FlowOps?"} <Link href={isRegister ? "/login" : "/register"}>{isRegister ? "Sign in" : "Create your space"}</Link></p>
    <div className="auth-security"><span className="lock-icon">⌑</span> Your space is private by default</div>
  </section><div className="auth-footnote">FLOWOPS <span>·</span> BUILD A LIFE THAT FEELS LIKE YOURS</div></main>;
}
