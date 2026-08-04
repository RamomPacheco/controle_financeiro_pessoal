"use client";

import { Area, AreaChart, CartesianGrid, XAxis } from "recharts";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ChartContainer, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart";
import { formatMoney } from "@/lib/format";
import type { DailyNetPoint } from "@/lib/types";

const config = {
  liquido_acumulado: { label: "Acumulado", color: "#3b82f6" },
} satisfies ChartConfig;

export function DailyNetChart({ data }: { data: DailyNetPoint[] }) {
  const hasMovement = data.some((d) => d.liquido_acumulado !== 0);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Fluxo diário (líquido acumulado)</CardTitle>
      </CardHeader>
      <CardContent>
        {!hasMovement ? (
          <p className="text-sm text-muted-foreground">Sem movimentação suficiente para a linha acumulada.</p>
        ) : (
          <ChartContainer config={config} className="max-h-72 w-full">
            <AreaChart data={data}>
              <CartesianGrid vertical={false} />
              <XAxis
                dataKey="data"
                tickLine={false}
                axisLine={false}
                tickFormatter={(v: string) => v.slice(8, 10)}
              />
              <ChartTooltip content={<ChartTooltipContent formatter={(value) => formatMoney(Number(value))} />} />
              <Area
                dataKey="liquido_acumulado"
                type="monotone"
                fill="var(--color-liquido_acumulado)"
                stroke="var(--color-liquido_acumulado)"
                fillOpacity={0.2}
              />
            </AreaChart>
          </ChartContainer>
        )}
      </CardContent>
    </Card>
  );
}
