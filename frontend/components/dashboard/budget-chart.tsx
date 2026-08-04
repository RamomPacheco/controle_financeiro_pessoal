"use client";

import { Bar, BarChart, CartesianGrid, XAxis } from "recharts";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ChartContainer, ChartLegend, ChartLegendContent, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart";
import { formatMoney } from "@/lib/format";
import type { BudgetVsActual } from "@/lib/types";

const config = {
  limite: { label: "Limite", color: "#3b82f6" },
  gasto: { label: "Gasto", color: "#ef4444" },
} satisfies ChartConfig;

export function BudgetChart({ data }: { data: BudgetVsActual[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Orçamento x realizado</CardTitle>
      </CardHeader>
      <CardContent>
        {data.length === 0 ? (
          <p className="text-sm text-muted-foreground">Nenhum orçamento cadastrado para este mês.</p>
        ) : (
          <ChartContainer config={config} className="max-h-72 w-full">
            <BarChart data={data}>
              <CartesianGrid vertical={false} />
              <XAxis dataKey="categoria" tickLine={false} axisLine={false} />
              <ChartTooltip content={<ChartTooltipContent formatter={(value) => formatMoney(Number(value))} />} />
              <ChartLegend content={<ChartLegendContent />} />
              <Bar dataKey="limite" fill="var(--color-limite)" radius={4} />
              <Bar dataKey="gasto" fill="var(--color-gasto)" radius={4} />
            </BarChart>
          </ChartContainer>
        )}
      </CardContent>
    </Card>
  );
}
