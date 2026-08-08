"use client";

import { Suspense } from "react";

import { BudgetAlertsBanner } from "@/components/dashboard/budget-alerts-banner";
import { BudgetChart } from "@/components/dashboard/budget-chart";
import { DailyNetChart } from "@/components/dashboard/daily-net-chart";
import { ExpensePieChart } from "@/components/dashboard/expense-pie-chart";
import { HistoryChart } from "@/components/dashboard/history-chart";
import { IncomeBarChart } from "@/components/dashboard/income-bar-chart";
import { InstallmentsTable } from "@/components/dashboard/installments-table";
import { KpiCards } from "@/components/dashboard/kpi-cards";
import { RecentTransactionsTable } from "@/components/dashboard/recent-transactions-table";
import { Skeleton } from "@/components/ui/skeleton";
import { useDashboard } from "@/lib/use-dashboard";
import { usePeriod } from "@/lib/use-period";

function DashboardContent() {
  const { year, month } = usePeriod();
  const { summary, history, loading, error } = useDashboard(year, month);

  if (error) {
    return (
      <div className="rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">
        Erro ao carregar o dashboard: {error}. Verifique se a API Django está rodando em{" "}
        <code>{process.env.NEXT_PUBLIC_API_URL}</code>.
      </div>
    );
  }

  if (loading || !summary) {
    return (
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <Skeleton key={i} className="h-24" />
        ))}
        <Skeleton className="h-72 sm:col-span-2 lg:col-span-2" />
        <Skeleton className="h-72 sm:col-span-2 lg:col-span-2" />
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6">
      <BudgetAlertsBanner data={summary.alertas} />

      <KpiCards kpis={summary.kpis} />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <ExpensePieChart data={summary.despesas_por_categoria} />
        <IncomeBarChart data={summary.receitas_por_categoria} />
      </div>

      <DailyNetChart data={summary.serie_diaria} />

      <HistoryChart data={history} />

      <BudgetChart data={summary.orcamento_vs_realizado} />

      <InstallmentsTable data={summary.parcelamentos_no_mes} />

      <RecentTransactionsTable data={summary.ultimas_transacoes} />
    </div>
  );
}

export default function Home() {
  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-2xl font-semibold">Dashboard</h1>
      <Suspense fallback={<Skeleton className="h-24" />}>
        <DashboardContent />
      </Suspense>
    </div>
  );
}
