"use client";

import { MoreHorizontal, Plus } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { SubscriptionFormDialog } from "@/components/subscriptions/subscription-form-dialog";
import { api } from "@/lib/api-client";
import { formatMoney } from "@/lib/format";
import type { Category, Subscription } from "@/lib/types";

export default function SubscriptionsPage() {
  const [subscriptions, setSubscriptions] = useState<Subscription[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);

  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Subscription | null>(null);

  async function load() {
    setLoading(true);
    try {
      const [subs, cats] = await Promise.all([api.subscriptions.list(), api.categories.list()]);
      setSubscriptions(subs);
      setCategories(cats);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao carregar assinaturas.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    // Fetch-on-mount: not derived state, the lint rule doesn't special-case data fetching.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, []);

  const totalMensalAtivo = useMemo(
    () => subscriptions.filter((s) => s.is_active).reduce((acc, s) => acc + Number(s.amount), 0),
    [subscriptions],
  );

  function openCreate() {
    setEditing(null);
    setFormOpen(true);
  }

  function openEdit(subscription: Subscription) {
    setEditing(subscription);
    setFormOpen(true);
  }

  async function handleDelete(id: number) {
    try {
      await api.subscriptions.delete(id);
      toast.success("Assinatura excluída.");
      await load();
    } catch {
      toast.error("Erro ao excluir assinatura.");
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Assinaturas</h1>
          <p className="text-sm text-muted-foreground">
            Total mensal ativo: <span className="font-medium text-foreground">{formatMoney(totalMensalAtivo)}</span>
          </p>
        </div>
        <Button onClick={openCreate}>
          <Plus className="size-4" />
          Nova assinatura
        </Button>
      </div>

      <SubscriptionFormDialog
        open={formOpen}
        onOpenChange={setFormOpen}
        subscription={editing}
        categories={categories}
        onSaved={load}
      />

      <Card>
        <CardHeader>
          <CardTitle>Assinaturas cadastradas</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p className="text-sm text-muted-foreground">Carregando...</p>
          ) : subscriptions.length === 0 ? (
            <p className="text-sm text-muted-foreground">Nenhuma assinatura cadastrada.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Nome</TableHead>
                  <TableHead>Plano</TableHead>
                  <TableHead>Valor</TableHead>
                  <TableHead>Dia</TableHead>
                  <TableHead>Categoria</TableHead>
                  <TableHead>Compartilhado com</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="w-10" />
                </TableRow>
              </TableHeader>
              <TableBody>
                {subscriptions.map((s) => (
                  <TableRow key={s.id}>
                    <TableCell className="font-medium">{s.name}</TableCell>
                    <TableCell>{s.plan || "—"}</TableCell>
                    <TableCell>{formatMoney(s.amount)}</TableCell>
                    <TableCell>Dia {s.due_day}</TableCell>
                    <TableCell>{s.category_name ?? "Sem categoria"}</TableCell>
                    <TableCell>
                      {s.members.length === 0 ? (
                        <span className="text-muted-foreground">—</span>
                      ) : (
                        <div className="flex flex-wrap gap-1">
                          {s.members.map((m) => (
                            <Badge key={m.id} variant="outline">
                              {m.name}
                            </Badge>
                          ))}
                        </div>
                      )}
                    </TableCell>
                    <TableCell>
                      <Badge variant={s.is_active ? "default" : "secondary"}>
                        {s.is_active ? "Ativa" : "Inativa"}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <DropdownMenu>
                        <DropdownMenuTrigger render={<Button variant="ghost" size="icon-sm" />}>
                          <MoreHorizontal className="size-4" />
                          <span className="sr-only">Ações</span>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          <DropdownMenuItem onClick={() => openEdit(s)}>Editar</DropdownMenuItem>
                          <DropdownMenuItem variant="destructive" onClick={() => handleDelete(s.id)}>
                            Excluir
                          </DropdownMenuItem>
                        </DropdownMenuContent>
                      </DropdownMenu>
                    </TableCell>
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
