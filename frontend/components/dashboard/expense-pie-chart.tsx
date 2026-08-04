"use client";

import { Cell, Pie, PieChart } from "recharts";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ChartContainer, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart";
import { formatMoney } from "@/lib/format";
import type { CategoryTotal } from "@/lib/types";

export function ExpensePieChart({ data }: { data: CategoryTotal[] }) {
  const config: ChartConfig = Object.fromEntries(
    data.map((d) => [d.categoria, { label: d.categoria, color: d.cor }]),
  );

  return (
    <Card>
      <CardHeader>
        <CardTitle>Despesas por categoria</CardTitle>
      </CardHeader>
      <CardContent>
        {data.length === 0 ? (
          <p className="text-sm text-muted-foreground">Sem despesas neste mês.</p>
        ) : (
          <ChartContainer config={config} className="mx-auto aspect-square max-h-72">
            <PieChart>
              <ChartTooltip
                content={<ChartTooltipContent formatter={(value) => formatMoney(Number(value))} />}
              />
              <Pie data={data} dataKey="total" nameKey="categoria" innerRadius={60} outerRadius={100}>
                {data.map((entry) => (
                  <Cell key={entry.categoria} fill={entry.cor} />
                ))}
              </Pie>
            </PieChart>
          </ChartContainer>
        )}
      </CardContent>
    </Card>
  );
}
