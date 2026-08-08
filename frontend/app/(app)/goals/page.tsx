"use client";

import { MoreHorizontal, Plus } from "lucide-react";
import { useEffect, useState } from "react";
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
import { GoalFormDialog } from "@/components/goals/goal-form-dialog";
import { api } from "@/lib/api-client";
import { formatMoney } from "@/lib/format";
import type { Goal } from "@/lib/types";

export default function GoalsPage() {
  const [goals, setGoals] = useState<Goal[]>([]);
  const [loading, setLoading] = useState(true);

  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Goal | null>(null);

  async function load() {
    setLoading(true);
    try {
      setGoals(await api.goals.list());
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao carregar metas.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    // Fetch-on-mount: not derived state, the lint rule doesn't special-case data fetching.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, []);

  function openCreate() {
    setEditing(null);
    setFormOpen(true);
  }

  function openEdit(goal: Goal) {
    setEditing(goal);
    setFormOpen(true);
  }

  async function handleDelete(id: number) {
    try {
      await api.goals.delete(id);
      toast.success("Meta excluída.");
      await load();
    } catch {
      toast.error("Erro ao excluir meta.");
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Metas</h1>
          <p className="text-sm text-muted-foreground">
            Seus sonhos e objetivos financeiros. Quando um orçamento estourar, o app avisa o impacto na sua meta de maior prioridade.
          </p>
        </div>
        <Button onClick={openCreate}>
          <Plus className="size-4" />
          Nova meta
        </Button>
      </div>

      <GoalFormDialog open={formOpen} onOpenChange={setFormOpen} goal={editing} onSaved={load} />

      {loading ? (
        <p className="text-sm text-muted-foreground">Carregando...</p>
      ) : goals.length === 0 ? (
        <p className="text-sm text-muted-foreground">Nenhuma meta cadastrada ainda.</p>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {goals.map((g) => {
            const pct = Math.min(g.progresso_pct, 100);
            return (
              <Card key={g.id}>
                <CardHeader className="flex flex-row items-start justify-between gap-2">
                  <div>
                    <CardTitle>{g.name}</CardTitle>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {g.target_date ? `Prazo: ${g.target_date}` : "Sem prazo definido"}
                    </p>
                  </div>
                  <DropdownMenu>
                    <DropdownMenuTrigger render={<Button variant="ghost" size="icon-sm" />}>
                      <MoreHorizontal className="size-4" />
                      <span className="sr-only">Ações</span>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                      <DropdownMenuItem onClick={() => openEdit(g)}>Editar</DropdownMenuItem>
                      <DropdownMenuItem variant="destructive" onClick={() => handleDelete(g.id)}>
                        Excluir
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </CardHeader>
                <CardContent className="flex flex-col gap-2">
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium">{formatMoney(g.current_amount)}</span>
                    <span className="text-muted-foreground">de {formatMoney(g.target_amount)}</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
                    <div className="h-full rounded-full bg-primary" style={{ width: `${pct}%` }} />
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-muted-foreground">{pct.toFixed(0)}% guardado</span>
                    <Badge variant={g.is_active ? "default" : "secondary"}>{g.is_active ? "Ativa" : "Inativa"}</Badge>
                  </div>
                  {g.notes && <p className="text-xs text-muted-foreground">{g.notes}</p>}
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
