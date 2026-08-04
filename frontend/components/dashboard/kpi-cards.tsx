import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { formatMoney } from "@/lib/format";
import type { DashboardSummary } from "@/lib/types";

export function KpiCards({ kpis }: { kpis: DashboardSummary["kpis"] }) {
  const items = [
    { label: "Saldo consolidado", value: kpis.saldo_consolidado },
    { label: "Receitas no mês", value: kpis.receitas_mes },
    { label: "Despesas no mês", value: kpis.despesas_mes },
    { label: "Resultado no mês", value: kpis.resultado_mes },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {items.map((item) => (
        <Card key={item.label}>
          <CardHeader>
            <CardDescription>{item.label}</CardDescription>
            <CardTitle
              className={
                "text-2xl " +
                (Number(item.value) < 0 ? "text-destructive" : "")
              }
            >
              {formatMoney(item.value)}
            </CardTitle>
          </CardHeader>
        </Card>
      ))}
    </div>
  );
}
