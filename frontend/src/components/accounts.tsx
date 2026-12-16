"use client";

import { useState } from "react";
import { Banknote, Landmark, Smartphone, type LucideIcon } from "lucide-react";
import { CATEGORY_COLORS, formatMoney } from "@/components/ui";
import type { Account, AccountKind } from "@/lib/types";

export const ACCOUNT_KINDS: { key: AccountKind; label: string; icon: LucideIcon }[] = [
  { key: "bank", label: "Bank account", icon: Landmark },
  { key: "wallet", label: "Mobile wallet", icon: Smartphone },
  { key: "cash", label: "Cash in hand", icon: Banknote },
];

/** Shortcuts for the accounts this person uses, offered until each one exists. */
export const ACCOUNT_SUGGESTIONS: { name: string; kind: AccountKind }[] = [
  { name: "NayaPay", kind: "wallet" },
  { name: "SadaPay", kind: "wallet" },
  { name: "Meezan Bank", kind: "bank" },
  { name: "Faysal Bank", kind: "bank" },
  { name: "Cash in hand", kind: "cash" },
];

/** Accounts are told apart by tone, not by a colour of their own. */
export function accountColor(_account: unknown, index = 0): string {
  return CATEGORY_COLORS[index % CATEGORY_COLORS.length];
}

export function AccountIcon({ kind, size = 16 }: { kind?: AccountKind | null; size?: number }) {
  const Icon = ACCOUNT_KINDS.find((item) => item.key === kind)?.icon ?? Landmark;
  return <Icon size={size}/>;
}

const LAST_USED = "flowops.lastAccount";

function readLastUsed(scope: string): string {
  try { return window.localStorage.getItem(`${LAST_USED}.${scope}`) ?? ""; } catch { return ""; }
}

/** Remember which account was used last, so the next entry starts there. */
export function rememberAccount(scope: string, accountId: string | null | undefined): void {
  try { window.localStorage.setItem(`${LAST_USED}.${scope}`, accountId ?? ""); } catch { /* private mode */ }
}

/**
 * The "Paid from" / "Received into" picker used by expense and income forms. It shows each
 * account's balance so it is obvious where the money is, and starts on the last one used.
 */
export function AccountSelect({ accounts, name = "account_id", label, scope, value, currency }: {
  accounts: Account[]; name?: string; label: string; scope: string; value?: string | null; currency: string;
}) {
  const [initial] = useState(() => {
    if (value !== undefined) return value ?? "";
    const last = typeof window === "undefined" ? "" : readLastUsed(scope);
    return accounts.some((account) => account.id === last) ? last : "";
  });
  return <label>{label}<select name={name} defaultValue={initial}>
    <option value="">Not linked to an account</option>
    {accounts.map((account) => <option key={account.id} value={account.id}>{account.name} · {formatMoney(account.balance, currency)}</option>)}
  </select></label>;
}
