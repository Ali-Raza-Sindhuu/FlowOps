const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "/api/v1").replace(/\/$/, "");
const SESSION_KEY = "flowops.session.v1";

export type ApiSession = { access_token: string; refresh_token: string; user?: unknown; space_id?: string };

export function readSession(): ApiSession | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.sessionStorage.getItem(SESSION_KEY);
    return raw ? (JSON.parse(raw) as ApiSession) : null;
  } catch {
    return null;
  }
}

export function writeSession(session: ApiSession | null): void {
  if (typeof window === "undefined") return;
  if (session) window.sessionStorage.setItem(SESSION_KEY, JSON.stringify(session));
  else window.sessionStorage.removeItem(SESSION_KEY);
  window.dispatchEvent(new Event("flowops:session-change"));
}

export function hasSession(): boolean {
  return typeof window !== "undefined" && window.sessionStorage.getItem(SESSION_KEY) !== null;
}

export function subscribeSession(callback: () => void): () => void {
  window.addEventListener("flowops:session-change", callback);
  window.addEventListener("storage", callback);
  return () => {
    window.removeEventListener("flowops:session-change", callback);
    window.removeEventListener("storage", callback);
  };
}

async function request<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  const session = readSession();
  const headers = new Headers(init.headers);
  if (!(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  if (session?.access_token) headers.set("Authorization", `Bearer ${session.access_token}`);
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers, cache: "no-store" });
  // Only the endpoints that hand out tokens are left alone; everything else (including /auth/me)
  // gets a fresh token and is tried once more.
  const issuesTokens = path.startsWith("/auth/refresh") || path.startsWith("/auth/personal-session");
  if (response.status === 401 && retry && session?.refresh_token && !issuesTokens) {
    const refreshed = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: session.refresh_token }),
    });
    if (refreshed.ok) {
      const tokens = (await refreshed.json()) as Pick<ApiSession, "access_token" | "refresh_token">;
      writeSession({ ...session, ...tokens });
      return request<T>(path, init, false);
    }
    // The refresh token ran out too: reopen the owner's session in place and try again.
    writeSession(null);
    await ensureSession();
    return request<T>(path, init, false);
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null) as { detail?: string } | null;
    throw new Error(body?.detail || `Request failed (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body?: unknown) => request<T>(path, { method: "POST", body: JSON.stringify(body ?? {}) }),
  patch: <T>(path: string, body: unknown) => request<T>(path, { method: "PATCH", body: JSON.stringify(body) }),
  put: <T>(path: string, body: unknown) => request<T>(path, { method: "PUT", body: JSON.stringify(body) }),
  delete: <T>(path: string) => request<T>(path, { method: "DELETE" }),
};

export function setSession(session: ApiSession | null): void { writeSession(session); }

let bootstrapping: Promise<ApiSession> | null = null;

/** This space belongs to one person, so there is no sign-in screen: open the owner's session. */
export async function ensureSession(): Promise<ApiSession> {
  const existing = readSession();
  if (existing?.access_token) return existing;
  if (!bootstrapping) {
    bootstrapping = (async () => {
      const response = await fetch(`${API_BASE}/auth/personal-session`, {
        method: "POST", headers: { "Content-Type": "application/json" }, cache: "no-store",
      });
      if (!response.ok) {
        const body = await response.json().catch(() => null) as { detail?: string } | null;
        throw new Error(body?.detail || "Could not open your personal space.");
      }
      const session = (await response.json()) as ApiSession;
      writeSession(session);
      return session;
    })().finally(() => { bootstrapping = null; });
  }
  return bootstrapping;
}
export const apiBase = API_BASE;
