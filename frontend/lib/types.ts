export type AccountType = "checking" | "savings" | "credit" | "cash" | "investment";
export type TransactionKind = "income" | "expense";

export interface Account {
  id: number;
  name: string;
  account_type: AccountType;
  initial_balance: string;
  institution: string | null;
  created_at: string;
}

export interface Category {
  id: number;
  name: string;
  kind: TransactionKind;
  color: string | null;
}

export interface Transaction {
  id: number;
  account: number;
  account_name: string;
  category: number | null;
  category_name: string | null;
  amount: string;
  kind: TransactionKind;
  occurred_on: string;
  description: string | null;
  created_at: string;
  installment_group_id: string | null;
  installment_n: number | null;
  installment_of: number | null;
}

export interface Budget {
  id: number;
  category: number;
  category_name: string;
  year: number;
  month: number;
  amount_limit: string;
}

export interface CategoryTotal {
  categoria: string;
  cor: string;
  total: number;
}

export interface DailyNetPoint {
  data: string;
  liquido_dia: number;
  liquido_acumulado: number;
}

export interface BudgetVsActual {
  categoria: string;
  limite: number;
  gasto: number;
  restante: number;
  pct: number;
}

export interface InstallmentActivity {
  grupo_id: string;
  resumo: string;
  parcela_este_mes: string;
  valor_este_mes: number;
  total_geral: number;
  n_parcelas: number;
  conta: string;
  categoria: string;
  vencimento: string;
}

export interface DashboardSummary {
  year: number;
  month: number;
  kpis: {
    saldo_consolidado: string;
    receitas_mes: string;
    despesas_mes: string;
    resultado_mes: string;
  };
  despesas_por_categoria: CategoryTotal[];
  receitas_por_categoria: CategoryTotal[];
  serie_diaria: DailyNetPoint[];
  orcamento_vs_realizado: BudgetVsActual[];
  parcelamentos_no_mes: InstallmentActivity[];
  ultimas_transacoes: Transaction[];
}

export interface MonthHistoryPoint {
  periodo: string;
  receitas: number;
  despesas: number;
  resultado: number;
}

export interface Goal {
  id: number;
  name: string;
  target_amount: string;
  current_amount: string;
  target_date: string | null;
  monthly_contribution: string | null;
  pct_complete: number;
  created_at: string;
}

export type JustificationCategory = "necessidade_estrita" | "desejo" | "impulso" | "investimento";
export type PurchaseVerdict = "alinhada" | "atencao" | "risco";
export type ProfileType = "planejador" | "impulsivo" | "poupador_extremo" | "foco_curto_prazo";

export interface PurchaseRequest {
  id: number;
  description: string;
  amount: string;
  category: number | null;
  category_name: string | null;
  justification: string | null;
  justification_category: JustificationCategory;
  goal: number | null;
  goal_name: string | null;
  verdict: PurchaseVerdict;
  impact_text: string;
  profile_reading: string;
  action_recommendation: string;
  created_at: string;
}

export interface BehaviorProfile {
  profile_type: ProfileType;
  summary: string;
  updated_at: string;
}
