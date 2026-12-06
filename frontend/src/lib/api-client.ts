export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const BASE = `${API_URL}/api/v1`;

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export interface Item { name: string; quantity: number; price: number }
export interface Receipt {
  id: string; status: "PROCESSING" | "COMPLETED" | "FAILED"; original_filename: string | null;
  merchant_name: string | null; receipt_date: string | null; total_amount: number | null; currency: string;
  category: string | null; error_message: string | null; is_demo: boolean; created_at: string; items: Item[];
}
export interface Summary { month_total: number; prev_month_total: number; receipt_count: number; processing_count: number; top_category: string | null }
export interface CategoryStat { category: string; total: number; count: number }
export interface MonthStat { month: string; total: number; count: number }
export interface Notification { id: string; title: string; message: string; is_read: boolean; created_at: string; receipt_id: string | null }
export interface ChatSource { receipt_id: string; merchant_name: string | null; receipt_date: string | null; total_amount: number | null }
export interface ChatResponse { answer: string; sources: ChatSource[]; facts: Record<string, unknown> }
export interface User { id: string; email: string; full_name: string }

const store = {
  get access() { return typeof window === "undefined" ? null : localStorage.getItem("fs_access"); },
  get refresh() { return typeof window === "undefined" ? null : localStorage.getItem("fs_refresh"); },
  set(a: string, r: string) { localStorage.setItem("fs_access", a); localStorage.setItem("fs_refresh", r); },
  clear() { localStorage.removeItem("fs_access"); localStorage.removeItem("fs_refresh"); },
};
export const hasSession = () => !!store.access;
export const clearSession = () => store.clear();

let refreshing: Promise<boolean> | null = null;
async function tryRefresh(): Promise<boolean> {
  if (!store.refresh) return false;
  refreshing ??= fetch(`${BASE}/auth/refresh`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: store.refresh }),
  })
    .then(async (r) => { if (!r.ok) return false; const t = await r.json(); store.set(t.access_token, t.refresh_token); return true; })
    .catch(() => false)
    .finally(() => { refreshing = null; });
  return refreshing;
}

async function parseError(res: Response): Promise<ApiError> {
  let msg = `Beklenmeyen hata (${res.status})`;
  try {
    const body = await res.json();
    if (typeof body.detail === "string") msg = body.detail;
    else if (Array.isArray(body.detail)) msg = body.detail.map((d: { msg: string }) => d.msg).join(", ");
  } catch { /* gövde JSON değil */ }
  return new ApiError(res.status, msg);
}

export async function api<T>(path: string, init: RequestInit = {}, auth = true): Promise<T> {
  const build = () => {
    const headers = new Headers(init.headers);
    if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
    if (auth && store.access) headers.set("Authorization", `Bearer ${store.access}`);
    return { ...init, headers };
  };
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, build());
    if (res.status === 401 && auth && (await tryRefresh())) res = await fetch(`${BASE}${path}`, build());
  } catch {
    throw new ApiError(0, "Sunucuya ulaşılamıyor. Backend çalışıyor mu?");
  }
  if (res.status === 401 && auth) { store.clear(); if (typeof window !== "undefined") window.location.href = "/login"; }
  if (!res.ok) throw await parseError(res);
  return res.status === 204 ? (undefined as T) : res.json();
}

export const authApi = {
  async login(email: string, password: string) {
    const t = await api<{ access_token: string; refresh_token: string }>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }, false);
    store.set(t.access_token, t.refresh_token);
  },
  async register(email: string, password: string, full_name: string) {
    const t = await api<{ access_token: string; refresh_token: string }>("/auth/register", { method: "POST", body: JSON.stringify({ email, password, full_name }) }, false);
    store.set(t.access_token, t.refresh_token);
  },
  me: () => api<User>("/auth/me"),
};

export const receiptsApi = {
  list: (limit = 50) => api<Receipt[]>(`/receipts?limit=${limit}`),
  get: (id: string) => api<Receipt>(`/receipts/${id}`),
  remove: (id: string) => api<void>(`/receipts/${id}`, { method: "DELETE" }),
  upload(file: File) {
    const fd = new FormData();
    fd.append("file", file);
    return api<{ id: string; status: string }>("/receipts/upload", { method: "POST", body: fd });
  },
  seedDemo: () => api<{ created: number }>("/receipts/demo/seed", { method: "POST" }),
  ocrSample: () => api<{ id: string; status: string }>("/receipts/demo/ocr-sample", { method: "POST" }),
};

export const analyticsApi = {
  summary: () => api<Summary>("/analytics/summary"),
  categories: () => api<CategoryStat[]>("/analytics/categories"),
  monthly: (months = 6) => api<MonthStat[]>(`/analytics/monthly?months=${months}`),
  notifications: () => api<Notification[]>("/analytics/notifications"),
  readAll: () => api<void>("/analytics/notifications/read-all", { method: "POST" }),
};

export const chatApi = { ask: (question: string) => api<ChatResponse>("/chat", { method: "POST", body: JSON.stringify({ question }) }) };
