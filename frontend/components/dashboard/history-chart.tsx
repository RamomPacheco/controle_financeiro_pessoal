"use client";

import { Bar, BarChart, CartesianGrid, Line, LineChart, XAxis } from "recharts";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ChartContainer, ChartLegend, ChartLegendContent, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart";
import { formatMoney } from "@/lib/format";
import type { MonthHistoryPoint } from "@/lib/types";

const barConfig = {
  receitas: { label: "Receitas", color: "#22c55e" },
  despesas: { label: "Despesas", color: "#ef4444" },
} satisfies ChartConfig;

const lineConfig = {
  resultado: { label: "Resultado", color: "#3b82f6" },
} satisfies ChartConfig;

export function HistoryChart({ data }: { data: MonthHistoryPoint[] }) {
  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Receitas x despesas (6 meses)</CardTitle>
        </CardHeader>
        <CardContent>
          <ChartContainer config={barConfig} className="max-h-72 w-full">
            <BarChart data={data}>
              <CartesianGrid vertical={false} />
              <XAxis dataKey="periodo" tickLine={false} axisLine={false} />
              <ChartTooltip content={<ChartTooltipContent formatter={(value) => formatMoney(Number(value))} />} />
              <ChartLegend content={<ChartLegendContent />} />
              <Bar dataKey="receitas" fill="var(--color-receitas)" radius={4} />
              <Bar dataKey="despesas" fill="var(--color-despesas)" radius={4} />
            </BarChart>
          </ChartContainer>
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Resultado mensal</CardTitle>
        </CardHeader>
        <CardContent>
          <ChartContainer config={lineConfig} className="max-h-72 w-full">
            <LineChart data={data}>
              <CartesianGrid vertical={false} />
              <XAxis dataKey="periodo" tickLine={false} axisLine={false} />
              <ChartTooltip content={<ChartTooltipContent formatter={(value) => formatMoney(Number(value))} />} />
              <Line dataKey="resultado" type="monotone" stroke="var(--color-resultado)" strokeWidth={2} dot />
            </LineChart>
          </ChartContainer>
        </CardContent>
      </Card>
    </div>
  );
}
