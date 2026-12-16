import { configureStore, createSlice, type PayloadAction } from "@reduxjs/toolkit";
import type { DataState } from "@/components/types";

export type FlowState = {
  data: DataState;
  loading: boolean;
  /** True once the first load finished; later loads refresh silently in the background. */
  loaded: boolean;
  error: string;
};

const initialState: FlowState = {
  data: {
    user: null, space: null,
    expenses: [], expenseCategories: [], expenseSummary: null,
    incomes: [], incomeSummary: null,
    savingsGoals: [], savingsSummary: null,
    accountSummary: null, transfers: [],
    notifications: null,
  },
  loading: true,
  loaded: false,
  error: "",
};

const flowSlice = createSlice({
  name: "flow",
  initialState,
  reducers: {
    setData(state, action: PayloadAction<DataState>) { state.data = action.payload; state.loaded = true; },
    mergeData(state, action: PayloadAction<Partial<DataState>>) { state.data = { ...state.data, ...action.payload }; state.loaded = true; },
    setLoading(state, action: PayloadAction<boolean>) { state.loading = action.payload; },
    setError(state, action: PayloadAction<string>) { state.error = action.payload; },
    resetFlow() { return initialState; },
  },
});

export const { setData, mergeData, setLoading, setError, resetFlow } = flowSlice.actions;
export const store = configureStore({ reducer: { flow: flowSlice.reducer } });
export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
