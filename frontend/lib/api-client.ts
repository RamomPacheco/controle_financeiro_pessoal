import type {
  Account,
  Budget,
  Category,
  DashboardSummary,
  MonthHistoryPoint,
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

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!res.ok) {
    let body: unknown = null;
    try {
      body = await res.json();
    } catch {
      body = await res.text();
    }
    throw new ApiError(res.status, body);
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
};
