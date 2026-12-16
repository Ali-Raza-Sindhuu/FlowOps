import { dateInTimezone } from "@/components/ui";
import { api, ensureSession } from "@/lib/api";
import { mergeData, setError, setLoading, store } from "@/lib/store";
import type { AccountSummary, Transfer, Expense, ExpenseCategory, ExpenseSummary, Income, IncomeSummary, NotificationFeed, SavingsGoal, SavingsSummary, Space, User } from "@/lib/types";

/** Slices of the store that can be refreshed on their own after a change. */
export type DataPart = "user" | "expenses" | "income" | "savings" | "accounts" | "notifications";
export type Refresh = (parts?: DataPart[]) => Promise<void>;

const ALL: DataPart[] = ["user", "expenses", "income", "savings", "accounts", "notifications"];

function monthBounds(user: User | null): { monthStart: string; today: string } {
  const today = dateInTimezone(user?.timezone || "UTC");
  return { monthStart: `${today.slice(0, 7)}-01`, today };
}

async function fetchParts(parts: DataPart[]): Promise<void> {
  await ensureSession();
  let { user, space } = store.getState().flow.data;
  const patch: Parameters<typeof mergeData>[0] = {};

  if (parts.includes("user") || !user || !space) {
    const [nextUser, spaces] = await Promise.all([api.get<User>("/auth/me"), space ? Promise.resolve([space]) : api.get<Space[]>("/spaces")]);
    const nextSpace = spaces.find((item) => item.kind === "personal") ?? spaces[0] ?? null;
    if (!nextSpace) throw new Error("No personal space is available for this account.");
    user = nextUser; space = nextSpace;
    patch.user = user; patch.space = space;
  }

  const base = `/spaces/${space.id}`;
  const { monthStart, today } = monthBounds(user);
  const jobs: Promise<void>[] = [];
  if (parts.includes("expenses")) jobs.push(Promise.all([
    api.get<Expense[]>(`${base}/expenses?limit=300`),
    api.get<ExpenseCategory[]>(`${base}/expense-categories`),
    api.get<ExpenseSummary>(`${base}/expenses/summary?from=${monthStart}&to=${today}`),
  ]).then(([expenses, expenseCategories, expenseSummary]) => { Object.assign(patch, { expenses, expenseCategories, expenseSummary }); }));
  if (parts.includes("income")) jobs.push(Promise.all([
    api.get<Income[]>(`${base}/income?limit=200`),
    api.get<IncomeSummary>(`${base}/income/summary?from=${monthStart}&to=${today}`),
  ]).then(([incomes, incomeSummary]) => { Object.assign(patch, { incomes, incomeSummary }); }));
  if (parts.includes("savings")) jobs.push(Promise.all([
    api.get<SavingsGoal[]>(`${base}/savings-goals`),
    api.get<SavingsSummary>(`${base}/savings/summary`),
  ]).then(([savingsGoals, savingsSummary]) => { Object.assign(patch, { savingsGoals, savingsSummary }); }));
  if (parts.includes("accounts")) jobs.push(Promise.all([
    api.get<AccountSummary>(`${base}/accounts/summary`),
    api.get<Transfer[]>(`${base}/transfers?limit=30`),
  ]).then(([accountSummary, transfers]) => { Object.assign(patch, { accountSummary, transfers }); }));
  if (parts.includes("notifications")) jobs.push(
    // Checking also makes the day's suggestion once it is past midnight for this person.
    api.get<NotificationFeed>(`${base}/notifications`).then((notifications) => { patch.notifications = notifications; }),
  );
  await Promise.all(jobs);

  // One dispatch per refresh, so the screen re-renders once with everything in place.
  store.dispatch(mergeData(patch));
  store.dispatch(setError(""));
}

let initial: Promise<void> | null = null;

/** First load: shared by every caller (including React's dev double-mount), runs once. */
export function loadInitial(): Promise<void> {
  if (store.getState().flow.loaded) return Promise.resolve();
  if (!initial) {
    store.dispatch(setLoading(true));
    initial = fetchParts(ALL)
      .catch((err: unknown) => { store.dispatch(setError(err instanceof Error ? err.message : "Could not load your data.")); })
      .finally(() => { store.dispatch(setLoading(false)); initial = null; });
  }
  return initial;
}

/** Quiet background refresh of only the slices a change touched. */
export const refreshData: Refresh = async (parts = ALL) => {
  try { await fetchParts(parts); }
  catch (err) { store.dispatch(setError(err instanceof Error ? err.message : "Could not load your data.")); }
};
