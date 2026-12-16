export type User = {
  id: string;
  email: string;
  display_name: string;
  timezone: string;
  preferences: Record<string, unknown>;
};

export type Session = {
  access_token: string;
  refresh_token: string;
  user?: User;
  space_id?: string;
};

export type Space = { id: string; name: string; kind: "personal" | "shared" };

export type PaymentMethod = "cash" | "card" | "bank" | "wallet" | "other";

export type ExpenseCategory = {
  id: string; name: string; slug: string; icon?: string | null; color?: string | null;
  monthly_budget?: number | null; sort_order: number; archived_at?: string | null;
};
export type Expense = {
  id: string; description: string; merchant?: string | null; amount: number; currency: string;
  spent_on: string; category_id?: string | null; account_id?: string | null; payment_method: PaymentMethod; note?: string | null;
  created_at?: string;
};
export type CategoryBreakdown = {
  category_id: string | null; name: string; color?: string | null; icon?: string | null;
  total: number; count: number; share: number; monthly_budget?: number | null;
};
export type ExpenseSummary = {
  from: string; to: string; days: number; total: number; count: number; daily_average: number;
  largest: number; previous_total: number; change_pct: number | null;
  budget_total: number; budget_used_pct: number | null;
  by_category: CategoryBreakdown[];
  by_day: { date: string; total: number }[];
  by_payment_method: { method: PaymentMethod; total: number }[];
};

export type IncomeFrequency = "one_time" | "daily" | "weekly" | "monthly";
export type Income = {
  id: string; source: string; amount: number; currency: string; received_on: string;
  frequency: IncomeFrequency; account_id?: string | null; note?: string | null;
};
export type IncomeSummary = {
  from: string; to: string; days: number; total: number; count: number; daily_average: number;
  previous_total: number; change_pct: number | null;
  by_source: { source: string; total: number; count: number }[];
  by_day: { date: string; total: number }[];
};

export type SavingsKind = "goal" | "monthly";
export type SavingsGoal = {
  /** "goal": save up to a total once. "monthly": the amount must be set aside every month. */
  kind: SavingsKind; saved_this_month: number;
  id: string; title: string; note?: string | null; target_amount: number; saved_amount: number;
  remaining_amount: number; progress: number; currency: string; target_date?: string | null;
  status: "active" | "achieved" | "paused"; icon?: string | null; color?: string | null;
  sort_order: number; contributions: number; days_left: number | null; per_week_needed: number | null;
  archived_at?: string | null; created_at?: string | null;
};
export type SavingsContribution = {
  id: string; goal_id: string; amount: number; happened_on: string; note?: string | null;
};
export type SavingsSummary = {
  goals: number; active_goals: number; achieved_goals: number; saved_total: number;
  target_total: number; remaining_total: number; progress: number; saved_this_month: number;
  next_up: SavingsGoal[];
  /** Monthly musts: needed every month, already put aside this month, and still due. */
  monthly_required: number; monthly_saved: number; monthly_due: number;
};

export type AccountKind = "bank" | "wallet" | "cash";
export type Account = {
  id: string; name: string; kind: AccountKind; color?: string | null;
  /** Money already in the account before tracking started. */
  opening_balance: number; opening_date?: string | null; note?: string | null; sort_order: number;
  /** Where money set aside for savings goals is kept. */
  is_savings: boolean;
  balance: number; total_in: number; total_out: number; month_in: number; month_out: number;
};
export type AccountSummary = {
  total_balance: number; savings_balance: number; spendable_balance: number;
  /** What the everyday accounts held before this month's activity. */
  carried_over: number;
  /** This month in the everyday accounts: income in, spending out, and net moved to savings. */
  month_received: number; month_spent: number; month_to_savings: number; month_spent_from_savings: number; opening_total: number; month_in: number; month_out: number; count: number;
  accounts: Account[];
};
export type Transfer = {
  id: string; from_account_id: string; to_account_id: string; amount: number; happened_on: string; note?: string | null;
};
export type AccountEntry = {
  id: string; kind: "opening" | "income" | "expense" | "transfer_in" | "transfer_out";
  date?: string | null; title: string; detail?: string | null; amount: number; balance_after: number;
};

export type Section = "dashboard" | "banks" | "expenses" | "income" | "savings" | "categories" | "notifications" | "settings" | "profile";

/** How an amount put into savings is split across goals, highest priority first. */
export type Allocation = {
  amount: number; unassigned: number; transfer_id: string | null;
  allocations: { goal_id: string; title: string; kind: SavingsKind; amount: number }[];
};

/** One step a notification asks to confirm: move an amount from one account to another. */
export type NotificationAction = {
  id: string; from_account_id: string; from_name: string; to_account_id: string; to_name: string;
  amount: number; status: "pending" | "done" | "dismissed" | "expired"; transfer_id: string | null;
};
export type AppNotification = {
  id: string; kind: "sweep"; day: string; title: string; body?: string | null; read: boolean;
  created_at?: string | null; actions: NotificationAction[];
};
export type NotificationFeed = { items: AppNotification[]; pending: number; unread: number };
