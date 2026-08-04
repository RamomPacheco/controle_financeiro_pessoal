"use client";

import { MoreHorizontal, Plus, Search } from "lucide-react";
import { Suspense, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api, ApiError } from "@/lib/api-client";
import { formatMoney } from "@/lib/format";
import { usePeriod } from "@/lib/use-period";
import type { Account, Category, Transaction, TransactionKind } from "@/lib/types";

const ALL = "__all__";

function todayIso(): string {
  return new Date().toISOString().slice(0, 10);
}

function TransactionsContent() {
  const { year, month } = usePeriod();

  const [accounts, setAccounts] = useState<Account[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);

  // Filtros da lista (client-side, sobre o mês já carregado)
  const [filterAccount, setFilterAccount] = useState(ALL);
  const [filterCategory, setFilterCategory] = useState(ALL);
  const [filterKind, setFilterKind] = useState(ALL);
  const [search, setSearch] = useState("");

  // Formulário de nova transação (dentro do diálogo)
  const [dialogOpen, setDialogOpen] = useState(false);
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

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    return transactions.filter((t) => {
      if (filterAccount !== ALL && String(t.account) !== filterAccount) return false;
      if (filterCategory !== ALL && String(t.category) !== filterCategory) return false;
      if (filterKind !== ALL && t.kind !== filterKind) return false;
      if (term) {
        const desc = (t.description ?? "").toLowerCase();
        const cat = (t.category_name ?? "").toLowerCase();
        if (!desc.includes(term) && !cat.includes(term)) return false;
      }
      return true;
    });
  }, [transactions, filterAccount, filterCategory, filterKind, search]);

  const totals = useMemo(() => {
    let income = 0;
    let expense = 0;
    for (const t of filtered) {
      const v = Number(t.amount);
      if (t.kind === "income") income += v;
      else expense += v;
    }
    return { income, expense, balance: income - expense };
  }, [filtered]);

  const hasActiveFilters = filterAccount !== ALL || filterCategory !== ALL || filterKind !== ALL || search.trim() !== "";

  function clearFilters() {
    setFilterAccount(ALL);
    setFilterCategory(ALL);
    setFilterKind(ALL);
    setSearch("");
  }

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
      setDialogOpen(false);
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

      <div className="flex items-center justify-between">
        <div className="grid grid-cols-3 gap-3 sm:gap-4">
          <div>
            <p className="text-xs text-muted-foreground">Receitas</p>
            <p className="text-lg font-semibold text-emerald-600 dark:text-emerald-400">{formatMoney(totals.income)}</p>
          </div>
          <div>
            <p className="text-xs text-muted-foreground">Despesas</p>
            <p className="text-lg font-semibold text-rose-600 dark:text-rose-400">{formatMoney(totals.expense)}</p>
          </div>
          <div>
            <p className="text-xs text-muted-foreground">Resultado</p>
            <p className={`text-lg font-semibold ${totals.balance < 0 ? "text-rose-600 dark:text-rose-400" : ""}`}>
              {formatMoney(totals.balance)}
            </p>
          </div>
        </div>

        <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
          <DialogTrigger render={<Button disabled={accounts.length === 0} />}>
            <Plus className="size-4" />
            Nova transação
          </DialogTrigger>
          <DialogContent className="sm:max-w-lg">
            <DialogHeader>
              <DialogTitle>Nova transação</DialogTitle>
            </DialogHeader>
            <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-4 sm:grid-cols-2">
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
              <div className="flex flex-col gap-1.5 sm:col-span-2">
                <Label>Categoria</Label>
                <Select value={categoryId} onValueChange={(v) => setCategoryId(v ?? "")}>
                  <SelectTrigger className="w-full">
                    <SelectValue placeholder="Sem categoria">
                      {(v: string) =>
                        v ? (categoriesForKind.find((c) => String(c.id) === v)?.name ?? "") : "Sem categoria"
                      }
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
                <Label htmlFor="tx-valor">{Number(numInstallments) > 1 ? "Valor total" : "Valor"}</Label>
                <Input
                  id="tx-valor"
                  type="number"
                  step="0.01"
                  min="0.01"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                />
              </div>
              <div className="flex flex-col gap-1.5 sm:col-span-2">
                <Label htmlFor="tx-data">1ª data / única</Label>
                <Input id="tx-data" type="date" value={occurredOn} onChange={(e) => setOccurredOn(e.target.value)} />
              </div>
              <div className="flex flex-col gap-1.5 sm:col-span-2">
                <Label htmlFor="tx-desc">Descrição</Label>
                <Input id="tx-desc" value={description} onChange={(e) => setDescription(e.target.value)} />
              </div>
              <div className="sm:col-span-2">
                <Button type="submit" disabled={submitting || !accountId} className="w-full">
                  Salvar
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>
            Transações em {year}-{String(month).padStart(2, "0")}
          </CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                placeholder="Buscar descrição ou categoria..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-56 pl-8"
              />
            </div>
            <Select value={filterKind} onValueChange={(v) => setFilterKind(v ?? ALL)}>
              <SelectTrigger className="w-[140px]" size="sm">
                <SelectValue>
                  {(v: string) => (v === ALL ? "Todos os tipos" : v === "income" ? "Receita" : "Despesa")}
                </SelectValue>
              </SelectTrigger>
              <SelectContent>
                <SelectItem value={ALL}>Todos os tipos</SelectItem>
                <SelectItem value="income">Receita</SelectItem>
                <SelectItem value="expense">Despesa</SelectItem>
              </SelectContent>
            </Select>
            <Select value={filterAccount} onValueChange={(v) => setFilterAccount(v ?? ALL)}>
              <SelectTrigger className="w-[160px]" size="sm">
                <SelectValue>
                  {(v: string) => (v === ALL ? "Todas as contas" : accounts.find((a) => String(a.id) === v)?.name ?? "")}
                </SelectValue>
              </SelectTrigger>
              <SelectContent>
                <SelectItem value={ALL}>Todas as contas</SelectItem>
                {accounts.map((a) => (
                  <SelectItem key={a.id} value={String(a.id)}>
                    {a.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={filterCategory} onValueChange={(v) => setFilterCategory(v ?? ALL)}>
              <SelectTrigger className="w-[160px]" size="sm">
                <SelectValue>
                  {(v: string) =>
                    v === ALL ? "Todas as categorias" : categories.find((c) => String(c.id) === v)?.name ?? ""
                  }
                </SelectValue>
              </SelectTrigger>
              <SelectContent>
                <SelectItem value={ALL}>Todas as categorias</SelectItem>
                {categories.map((c) => (
                  <SelectItem key={c.id} value={String(c.id)}>
                    {c.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {hasActiveFilters && (
              <Button variant="ghost" size="sm" onClick={clearFilters}>
                Limpar filtros
              </Button>
            )}
          </div>

          {loading ? (
            <p className="text-sm text-muted-foreground">Carregando...</p>
          ) : transactions.length === 0 ? (
            <p className="text-sm text-muted-foreground">Nenhuma transação neste mês.</p>
          ) : filtered.length === 0 ? (
            <p className="text-sm text-muted-foreground">Nenhuma transação corresponde aos filtros.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Data</TableHead>
                  <TableHead>Conta</TableHead>
                  <TableHead>Categoria</TableHead>
                  <TableHead>Descrição</TableHead>
                  <TableHead>Parcela</TableHead>
                  <TableHead className="text-right">Valor</TableHead>
                  <TableHead className="w-10" />
                </TableRow>
              </TableHeader>
              <TableBody>
                {filtered.map((t) => {
                  const category = categories.find((c) => c.id === t.category);
                  return (
                    <TableRow key={t.id}>
                      <TableCell className="whitespace-nowrap">{t.occurred_on}</TableCell>
                      <TableCell>{t.account_name}</TableCell>
                      <TableCell>
                        {t.category_name ? (
                          <span className="flex items-center gap-1.5">
                            <span
                              className="inline-block size-2 shrink-0 rounded-full"
                              style={{ backgroundColor: category?.color ?? "#94a3b8" }}
                            />
                            {t.category_name}
                          </span>
                        ) : (
                          <span className="text-muted-foreground">Sem categoria</span>
                        )}
                      </TableCell>
                      <TableCell className="max-w-48 truncate">
                        {(t.description ?? "").split("[Parcela")[0].trim() || "—"}
                      </TableCell>
                      <TableCell>
                        {t.installment_n && t.installment_of ? (
                          <Badge variant="outline">
                            {t.installment_n}/{t.installment_of}
                          </Badge>
                        ) : (
                          <span className="text-muted-foreground">—</span>
                        )}
                      </TableCell>
                      <TableCell
                        className={`text-right font-medium whitespace-nowrap ${
                          t.kind === "income" ? "text-emerald-600 dark:text-emerald-400" : "text-rose-600 dark:text-rose-400"
                        }`}
                      >
                        {t.kind === "income" ? "+" : "−"}
                        {formatMoney(t.amount)}
                      </TableCell>
                      <TableCell>
                        <DropdownMenu>
                          <DropdownMenuTrigger render={<Button variant="ghost" size="icon-sm" />}>
                            <MoreHorizontal className="size-4" />
                            <span className="sr-only">Ações</span>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            <DropdownMenuItem variant="destructive" onClick={() => handleDelete(t.id)}>
                              Excluir
                            </DropdownMenuItem>
                            {t.installment_group_id && (
                              <DropdownMenuItem
                                variant="destructive"
                                onClick={() => handleDeleteGroup(t.installment_group_id!)}
                              >
                                Excluir todas as parcelas
                              </DropdownMenuItem>
                            )}
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          )}

          {!loading && transactions.length > 0 && (
            <p className="text-xs text-muted-foreground">
              Mostrando {filtered.length} de {transactions.length} transação(ões).
            </p>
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
