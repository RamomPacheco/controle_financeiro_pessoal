import { AlertTriangle, TriangleAlert } from "lucide-react";

import { cn } from "@/lib/utils";
import type { BudgetAlert } from "@/lib/types";

export function BudgetAlertsBanner({ data }: { data: BudgetAlert[] }) {
  if (data.length === 0) return null;

  return (
    <div className="flex flex-col gap-2">
      {data.map((alert) => {
        const critical = alert.nivel === "estourado";
        const Icon = critical ? TriangleAlert : AlertTriangle;
        return (
          <div
            key={alert.categoria}
            className={cn(
              "flex items-start gap-3 rounded-lg border p-3 text-sm",
              critical
                ? "border-destructive/30 bg-destructive/10 text-destructive"
                : "border-amber-500/30 bg-amber-500/10 text-amber-600 dark:text-amber-400",
            )}
          >
            <Icon className="mt-0.5 size-4 shrink-0" />
            <p>{alert.mensagem}</p>
          </div>
        );
      })}
    </div>
  );
}
