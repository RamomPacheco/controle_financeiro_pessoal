"use client";

import { Bar, BarChart, CartesianGrid, Cell, XAxis } from "recharts";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ChartContainer, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart";
import { formatMoney } from "@/lib/format";
import type { CategoryTotal } from "@/lib/types";

const config = {
  total: { label: "Total" },
} satisfies ChartConfig;

export function IncomeBarChart({ data }: { data: CategoryTotal[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Receitas por categoria</CardTitle>
      </CardHeader>
      <CardContent>
        {data.length === 0 ? (
          <p className="text-sm text-muted-foreground">Sem receitas neste mês.</p>
        ) : (
          <ChartContainer config={config} className="max-h-72 w-full">
            <BarChart data={data}>
              <CartesianGrid vertical={false} />
              <XAxis dataKey="categoria" tickLine={false} axisLine={false} />
              <ChartTooltip content={<ChartTooltipContent formatter={(value) => formatMoney(Number(value))} />} />
              <Bar dataKey="total" radius={4}>
                {data.map((entry) => (
                  <Cell key={entry.categoria} fill={entry.cor} />
                ))}
              </Bar>
            </BarChart>
          </ChartContainer>
        )}
      </CardContent>
    </Card>
  );
}
