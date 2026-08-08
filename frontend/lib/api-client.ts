import type {
  Account,
  Budget,
  Category,
  DashboardSummary,
  Goal,
  MonthHistoryPoint,
  Subscription,
  Transaction,
} from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api";

class ApiError extends Error {
  constructor(
    public status: number,
    public body: unknown,
  ) {
    super(typeof body === "string" ? body : JSON.stringify(body));
  }
}

// Access token vive só em memória (nunca localStorage) — setado pelo AuthProvider.
let accessToken: string | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

function authHeaders(): Record<string, string> {
  return accessToken ? { Authorization: `Bearer ${accessToken}` } : {};
}

async function parseErrorBody(res: Response): Promise<unknown> {
  try {
    return await res.json();
  } catch {
    return res.statusText;
  }
}

async function rawFetch(path: string, init?: RequestInit): Promise<Response> {
  return fetch(`${API_URL}${path}`, {
    ...init,
    credentials: "include",
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
}

let refreshInFlight: Promise<boolean> | null = null;

async function tryRefresh(): Promise<boolean> {
  if (!refreshInFlight) {
    refreshInFlight = rawFetch("/auth/refresh/", { method: "POST" })
      .then(async (res) => {
        if (!res.ok) return false;
        const data = (await res.json()) as { access: string };
        setAccessToken(data.access);
        return true;
      })
      .catch(() => false)
      .finally(() => {
        refreshInFlight = null;
      });
  }
  return refreshInFlight;
}

async function request<T>(path: string, init?: RequestInit, _retried = false): Promise<T> {
  const res = await rawFetch(path, { ...init, headers: { ...authHeaders(), ...init?.headers } });

  if (res.status === 401 && !_retried) {
    const refreshed = await tryRefresh();
    if (refreshed) return request<T>(path, init, true);
    setAccessToken(null);
    if (typeof window !== "undefined") {
      window.dispatchEvent(new CustomEvent("auth:unauthenticated"));
    }
  }

  if (!res.ok) {
    throw new ApiError(res.status, await parseErrorBody(res));
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

function qs(params: Record<string, string | number | undefined | null>): string {
  const usp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== "") usp.set(k, String(v));
  }
  const s = usp.toString();
  return s ? `?${s}` : "";
}

export { ApiError };

export const authApi = {
  login: async (username: string, password: string) => {
    const res = await rawFetch("/auth/login/", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    if (!res.ok) {
      const body = await parseErrorBody(res);
      const message = typeof body === "object" && body && "detail" in body ? String((body as { detail: unknown }).detail) : "Erro ao entrar.";
      throw new Error(message);
    }
    return res.json() as Promise<{ access: string }>;
  },
  refresh: async () => {
    const res = await rawFetch("/auth/refresh/", { method: "POST" });
    if (!res.ok) throw new Error("Sem sessão ativa.");
    return res.json() as Promise<{ access: string }>;
  },
  logout: async () => {
    await rawFetch("/auth/logout/", { method: "POST" });
  },
  me: async () => {
    const res = await rawFetch("/auth/me/", { headers: authHeaders() });
    if (!res.ok) throw new Error("Não autenticado.");
    return res.json() as Promise<{ username: string }>;
  },
};

export const api = {
  dashboard: {
    summary: (year: number, month: number) =>
      request<DashboardSummary>(`/dashboard/summary/${qs({ year, month })}`),
    history: (months = 6) =>
      request<MonthHistoryPoint[]>(`/dashboard/history/${qs({ months })}`),
  },

  accounts: {
    list: () => request<Account[]>("/accounts/"),
    balance: (id: number) => request<{ account_id: number; balance: string }>(`/accounts/${id}/balance/`),
    create: (data: Partial<Account>) =>
      request<Account>("/accounts/", { method: "POST", body: JSON.stringify(data) }),
    delete: (id: number) => request<void>(`/accounts/${id}/`, { method: "DELETE" }),
  },

  categories: {
    list: (kind?: "income" | "expense") => request<Category[]>(`/categories/${qs({ kind })}`),
    create: (data: Partial<Category>) =>
      request<Category>("/categories/", { method: "POST", body: JSON.stringify(data) }),
    delete: (id: number) => request<void>(`/categories/${id}/`, { method: "DELETE" }),
  },

  transactions: {
    list: (params: { year?: number; month?: number; account_id?: number }) =>
      request<Transaction[]>(`/transactions/${qs(params)}`),
    recent: (limit = 15) => request<Transaction[]>(`/transactions/recent/${qs({ limit })}`),
    create: (data: {
      account: number;
      category?: number | null;
      amount: string;
      kind: "income" | "expense";
      occurred_on: string;
      description?: string;
    }) => request<Transaction>("/transactions/", { method: "POST", body: JSON.stringify(data) }),
    delete: (id: number) => request<void>(`/transactions/${id}/`, { method: "DELETE" }),
    createInstallments: (data: {
      account: number;
      category?: number | null;
      total_amount: string;
      kind: "income" | "expense";
      first_date: string;
      num_installments: number;
      description?: string;
    }) =>
      request<{ installment_group_id: string; transactions: Transaction[] }>(
        "/transactions/installments/",
        { method: "POST", body: JSON.stringify(data) },
      ),
    deleteInstallmentGroup: (groupId: string) =>
      request<{ removed: number }>(`/transactions/installments/${groupId}/`, { method: "DELETE" }),
  },

  budgets: {
    list: (params: { year?: number; month?: number }) => request<Budget[]>(`/budgets/${qs(params)}`),
    upsert: (data: { category: number; year: number; month: number; amount_limit: string }) =>
      request<Budget>("/budgets/", { method: "POST", body: JSON.stringify(data) }),
  },

  subscriptions: {
    list: (active?: boolean) =>
      request<Subscription[]>(`/subscriptions/${qs({ active: active === undefined ? undefined : String(active) })}`),
    create: (data: SubscriptionPayload) =>
      request<Subscription>("/subscriptions/", { method: "POST", body: JSON.stringify(data) }),
    update: (id: number, data: SubscriptionPayload) =>
      request<Subscription>(`/subscriptions/${id}/`, { method: "PUT", body: JSON.stringify(data) }),
    delete: (id: number) => request<void>(`/subscriptions/${id}/`, { method: "DELETE" }),
  },

  goals: {
    list: (active?: boolean) =>
      request<Goal[]>(`/goals/${qs({ active: active === undefined ? undefined : String(active) })}`),
    create: (data: GoalPayload) => request<Goal>("/goals/", { method: "POST", body: JSON.stringify(data) }),
    update: (id: number, data: GoalPayload) =>
      request<Goal>(`/goals/${id}/`, { method: "PUT", body: JSON.stringify(data) }),
    delete: (id: number) => request<void>(`/goals/${id}/`, { method: "DELETE" }),
  },
};

export interface SubscriptionPayload {
  name: string;
  plan?: string;
  amount: string;
  due_day: number;
  category?: number | null;
  reason?: string;
  is_active: boolean;
  members: { name: string }[];
}

export interface GoalPayload {
  name: string;
  target_amount: string;
  current_amount: string;
  target_date?: string | null;
  priority: number;
  is_active: boolean;
  notes?: string;
}
