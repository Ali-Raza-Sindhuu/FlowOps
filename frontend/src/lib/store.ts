import { configureStore, createSlice, type PayloadAction } from "@reduxjs/toolkit";
import type { DataState } from "@/components/types";

export type FlowState = {
  data: DataState;
  loading: boolean;
  error: string;
};

const initialState: FlowState = {
  data: {
    user: null, space: null, areas: [], goals: [], tasks: [], habits: [], logs: [],
    schedules: [], activities: [], dashboard: null, weekly: null, analytics: null,
  },
  loading: true,
  error: "",
};

const flowSlice = createSlice({
  name: "flow",
  initialState,
  reducers: {
    setData(state, action: PayloadAction<DataState>) { state.data = action.payload; },
    setLoading(state, action: PayloadAction<boolean>) { state.loading = action.payload; },
    setError(state, action: PayloadAction<string>) { state.error = action.payload; },
    resetFlow() { return initialState; },
  },
});

export const { setData, setLoading, setError, resetFlow } = flowSlice.actions;
export const store = configureStore({ reducer: { flow: flowSlice.reducer } });
export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
