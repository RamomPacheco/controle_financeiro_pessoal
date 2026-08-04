"use client";

import { Suspense, useEffect, useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api } from "@/lib/api-client";
import { formatMoney } from "@/lib/format";
import { usePeriod } from "@/lib/use-period";
import type { BudgetVsActual, Category } from "@/lib/types";

function BudgetsContent() {
  const { year, month } = usePeriod();
  const [expenseCategories, setExpenseCategories] = useState<Category[]>([]);
  const [rows, setRows] = useState<BudgetVsActual[]>([]);
  const [loading, setLoading] = useState(true);

  const [categoryId, setCategoryId] = useState<string>("");
  const [limit, setLimit] = useState("500");
  const [submitting, setSubmitting] = useState(false);

  async function load() {
    setLoading(true);
    try {
      const [cats, summary] = await Promise.all([
        api.categories.list("expense"),
        api.dashboard.summary(year, month),
      ]);
      setExpenseCategories(cats);
      setRows(summary.orcamento_vs_realizado);
      if (!categoryId && cats.length > 0) setCategoryId(String(cats[0].id));
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao carregar orçamentos.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    // Fetch-on-deps-change: not derived state, the lint rule doesn't special-case data fetching.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `load` is redefined every render
  }, [year, month]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!categoryId) return;
    setSubmitting(true);
    try {
      await api.budgets.upsert({
        category: Number(categoryId),
        year,
        month,
        amount_limit: limit || "0",
      });
      toast.success("Orçamento salvo.");
      await load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao salvar orçamento.");
    } finally {
      setSubmitting(false);
    }
  }

  if (!loading && expenseCategories.length === 0) {
    return <p className="text-sm text-muted-foreground">Cadastre categorias de despesa antes de definir orçamentos.</p>;
  }

  return (
    <div className="flex flex-col gap-6">
      <Card>
        <CardHeader>
          <CardTitle>
            Limite para {year}-{String(month).padStart(2, "0")}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="flex flex-col gap-1.5">
              <Label>Categoria de despesa</Label>
              <Select value={categoryId} onValueChange={(v) => setCategoryId(v ?? "")}>
                <SelectTrigger className="w-full">
                  <SelectValue>
                    {(v: string) => expenseCategories.find((c) => String(c.id) === v)?.name ?? ""}
                  </SelectValue>
                </SelectTrigger>
                <SelectContent>
                  {expenseCategories.map((c) => (
                    <SelectItem key={c.id} value={String(c.id)}>
                      {c.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="budget-limit">Limite (R$)</Label>
              <Input
                id="budget-limit"
                type="number"
                step="0.01"
                min="0.01"
                value={limit}
                onChange={(e) => setLimit(e.target.value)}
              />
            </div>
            <div className="flex items-end">
              <Button type="submit" disabled={submitting || !categoryId}>
                Salvar orçamento
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Acompanhamento</CardTitle>
        </CardHeader>
        <CardContent>
          {rows.length === 0 ? (
            <p className="text-sm text-muted-foreground">Nenhum orçamento para este mês.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Categoria</TableHead>
                  <TableHead>Limite</TableHead>
                  <TableHead>Gasto</TableHead>
                  <TableHead>Restante</TableHead>
                  <TableHead>%</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {rows.map((r) => (
                  <TableRow key={r.categoria}>
                    <TableCell>{r.categoria}</TableCell>
                    <TableCell>{formatMoney(r.limite)}</TableCell>
                    <TableCell>{formatMoney(r.gasto)}</TableCell>
                    <TableCell className={r.restante < 0 ? "text-destructive" : ""}>
                      {formatMoney(r.restante)}
                    </TableCell>
                    <TableCell>{r.pct.toFixed(0)}%</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export default function BudgetsPage() {
  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-2xl font-semibold">Orçamentos</h1>
      <Suspense fallback={null}>
        <BudgetsContent />
      </Suspense>
    </div>
  );
}
