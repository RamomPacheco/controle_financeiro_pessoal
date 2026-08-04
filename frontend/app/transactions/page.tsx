"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { api, ApiError } from "@/lib/api-client";
import { formatMoney } from "@/lib/format";
import { usePeriod } from "@/lib/use-period";
import type { Account, Category, Transaction, TransactionKind } from "@/lib/types";

function todayIso(): string {
  return new Date().toISOString().slice(0, 10);
}

function TransactionsContent() {
  const { year, month } = usePeriod();

  const [accounts, setAccounts] = useState<Account[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);

  const [accountId, setAccountId] = useState("");
  const [kind, setKind] = useState<TransactionKind>("expense");
  const [categoryId, setCategoryId] = useState("");
  const [numInstallments, setNumInstallments] = useState("1");
  const [amount, setAmount] = useState("10");
  const [occurredOn, setOccurredOn] = useState(todayIso());
  const [description, setDescription] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const categoriesForKind = useMemo(() => categories.filter((c) => c.kind === kind), [categories, kind]);

  async function load() {
    setLoading(true);
    try {
      const [accs, cats, txs] = await Promise.all([
        api.accounts.list(),
        api.categories.list(),
        api.transactions.list({ year, month }),
      ]);
      setAccounts(accs);
      setCategories(cats);
      setTransactions(txs);
      if (!accountId && accs.length > 0) setAccountId(String(accs[0].id));
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao carregar transações.");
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
    if (!accountId) return;
    const n = Math.max(1, Math.min(Number(numInstallments) || 1, 60));
    setSubmitting(true);
    try {
      if (n <= 1) {
        await api.transactions.create({
          account: Number(accountId),
          category: categoryId ? Number(categoryId) : null,
          amount: amount || "0",
          kind,
          occurred_on: occurredOn,
          description: description || undefined,
        });
        toast.success("Transação registrada.");
      } else {
        await api.transactions.createInstallments({
          account: Number(accountId),
          category: categoryId ? Number(categoryId) : null,
          total_amount: amount || "0",
          kind,
          first_date: occurredOn,
          num_installments: n,
          description: description || undefined,
        });
        toast.success(`${n} parcelas registradas (total ${formatMoney(amount || "0")}).`);
      }
      setDescription("");
      setNumInstallments("1");
      await load();
    } catch (err) {
      toast.error(err instanceof ApiError ? JSON.stringify(err.body) : "Erro ao registrar transação.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDelete(id: number) {
    try {
      await api.transactions.delete(id);
      toast.success("Transação excluída.");
      await load();
    } catch {
      toast.error("Erro ao excluir transação.");
    }
  }

  async function handleDeleteGroup(groupId: string) {
    try {
      const res = await api.transactions.deleteInstallmentGroup(groupId);
      toast.success(`${res.removed} parcelas excluídas.`);
      await load();
    } catch {
      toast.error("Erro ao excluir parcelamento.");
    }
  }

  return (
    <div className="flex flex-col gap-6">
      {accounts.length === 0 && !loading && (
        <p className="text-sm text-amber-600">Cadastre ao menos uma conta na aba Contas.</p>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Nova transação</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="flex flex-col gap-1.5">
              <Label>Conta</Label>
              <Select value={accountId} onValueChange={(v) => setAccountId(v ?? "")}>
                <SelectTrigger className="w-full">
                  <SelectValue placeholder="Selecione">
                    {(v: string) => accounts.find((a) => String(a.id) === v)?.name ?? ""}
                  </SelectValue>
                </SelectTrigger>
                <SelectContent>
                  {accounts.map((a) => (
                    <SelectItem key={a.id} value={String(a.id)}>
                      {a.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="flex flex-col gap-1.5">
              <Label>Tipo</Label>
              <Select
                value={kind}
                onValueChange={(v) => {
                  setKind(v as TransactionKind);
                  setCategoryId("");
                }}
              >
                <SelectTrigger className="w-full">
                  <SelectValue>{(v: TransactionKind) => (v === "income" ? "Receita" : "Despesa")}</SelectValue>
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="income">Receita</SelectItem>
                  <SelectItem value="expense">Despesa</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="flex flex-col gap-1.5">
              <Label>Categoria</Label>
              <Select value={categoryId} onValueChange={(v) => setCategoryId(v ?? "")}>
                <SelectTrigger className="w-full">
                  <SelectValue placeholder="Sem categoria">
                    {(v: string) => (v ? (categoriesForKind.find((c) => String(c.id) === v)?.name ?? "") : "Sem categoria")}
                  </SelectValue>
                </SelectTrigger>
                <SelectContent>
                  {categoriesForKind.map((c) => (
                    <SelectItem key={c.id} value={String(c.id)}>
                      {c.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {categoriesForKind.length === 0 && (
                <p className="text-xs text-muted-foreground">
                  Não há categoria para este tipo. Cadastre em Categorias.
                </p>
              )}
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="tx-parcelas">Parcelas</Label>
              <Input
                id="tx-parcelas"
                type="number"
                min={1}
                max={60}
                value={numInstallments}
                onChange={(e) => setNumInstallments(e.target.value)}
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="tx-valor">{Number(numInstallments) > 1 ? "Valor (total se parcelado)" : "Valor"}</Label>
              <Input
                id="tx-valor"
                type="number"
                step="0.01"
                min="0.01"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="tx-data">1ª data / única</Label>
              <Input id="tx-data" type="date" value={occurredOn} onChange={(e) => setOccurredOn(e.target.value)} />
            </div>
            <div className="flex flex-col gap-1.5 sm:col-span-2">
              <Label htmlFor="tx-desc">Descrição</Label>
              <Input id="tx-desc" value={description} onChange={(e) => setDescription(e.target.value)} />
            </div>
            <div className="flex items-end">
              <Button type="submit" disabled={submitting || !accountId}>
                Salvar
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>
            Transações em {year}-{String(month).padStart(2, "0")}
          </CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p className="text-sm text-muted-foreground">Carregando...</p>
          ) : transactions.length === 0 ? (
            <p className="text-sm text-muted-foreground">Nenhuma transação neste mês.</p>
          ) : (
            <div className="flex flex-col divide-y">
              {transactions.map((t) => (
                <div key={t.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                  <div className="flex flex-wrap items-center gap-2 text-sm">
                    <span className="font-medium">{t.occurred_on}</span>
                    <span className="text-muted-foreground">{t.account_name}</span>
                    <Badge variant={t.kind === "income" ? "default" : "destructive"}>
                      {t.kind === "income" ? "Receita" : "Despesa"}
                    </Badge>
                    <span>{t.category_name ?? "—"}</span>
                    {t.installment_n && t.installment_of && (
                      <Badge variant="outline">
                        {t.installment_n}/{t.installment_of}
                      </Badge>
                    )}
                    <span className="font-semibold">{formatMoney(t.amount)}</span>
                    <span className="text-muted-foreground">
                      {(t.description ?? "").split("[Parcela")[0].trim()}
                    </span>
                  </div>
                  <div className="flex gap-2">
                    <Button variant="outline" size="sm" onClick={() => handleDelete(t.id)}>
                      Excluir
                    </Button>
                    {t.installment_group_id && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleDeleteGroup(t.installment_group_id!)}
                      >
                        Excluir todas
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export default function TransactionsPage() {
  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-2xl font-semibold">Transações</h1>
      <Suspense fallback={null}>
        <TransactionsContent />
      </Suspense>
    </div>
  );
}
