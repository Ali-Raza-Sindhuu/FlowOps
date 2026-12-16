import type { AccountSummary, Transfer, Expense, ExpenseCategory, ExpenseSummary, Income, IncomeSummary, NotificationFeed, SavingsGoal, SavingsSummary, Space, User } from "@/lib/types";

export type DataState = {
  user: User | null; space: Space | null;
  expenses: Expense[]; expenseCategories: ExpenseCategory[]; expenseSummary: ExpenseSummary | null;
  incomes: Income[]; incomeSummary: IncomeSummary | null;
  savingsGoals: SavingsGoal[]; savingsSummary: SavingsSummary | null;
  accountSummary: AccountSummary | null; transfers: Transfer[];
  notifications: NotificationFeed | null;
};
