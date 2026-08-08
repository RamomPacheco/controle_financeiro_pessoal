"use client";

import { useEffect, useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { api, ApiError, type GoalPayload } from "@/lib/api-client";
import type { Goal } from "@/lib/types";

interface GoalFormDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  goal: Goal | null;
  onSaved: () => void | Promise<void>;
}

export function GoalFormDialog({ open, onOpenChange, goal, onSaved }: GoalFormDialogProps) {
  const isEdit = goal !== null;

  const [name, setName] = useState("");
  const [targetAmount, setTargetAmount] = useState("1000");
  const [currentAmount, setCurrentAmount] = useState("0");
  const [targetDate, setTargetDate] = useState("");
  const [priority, setPriority] = useState("0");
  const [isActive, setIsActive] = useState(true);
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function resetForm() {
    if (goal) {
      setName(goal.name);
      setTargetAmount(goal.target_amount);
      setCurrentAmount(goal.current_amount);
      setTargetDate(goal.target_date ?? "");
      setPriority(String(goal.priority));
      setIsActive(goal.is_active);
      setNotes(goal.notes);
    } else {
      setName("");
      setTargetAmount("1000");
      setCurrentAmount("0");
      setTargetDate("");
      setPriority("0");
      setIsActive(true);
      setNotes("");
    }
  }

  useEffect(() => {
    if (!open) return;
    // Sync form state from the `goal` prop when the dialog opens — not derived
    // state, the lint rule doesn't special-case syncing from a just-changed prop.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    resetForm();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `resetForm` is redefined every render
  }, [open, goal]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    setSubmitting(true);
    try {
      const payload: GoalPayload = {
        name: name.trim(),
        target_amount: targetAmount || "0",
        current_amount: currentAmount || "0",
        target_date: targetDate || null,
        priority: Number(priority) || 0,
        is_active: isActive,
        notes: notes.trim(),
      };
      if (isEdit) {
        await api.goals.update(goal.id, payload);
        toast.success("Meta atualizada.");
      } else {
        await api.goals.create(payload);
        toast.success("Meta criada.");
      }
      onOpenChange(false);
      await onSaved();
    } catch (err) {
      toast.error(err instanceof ApiError ? JSON.stringify(err.body) : "Erro ao salvar meta.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{isEdit ? "Editar meta" : "Nova meta"}</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="flex flex-col gap-1.5 sm:col-span-2">
            <Label htmlFor="goal-name">Nome da meta</Label>
            <Input
              id="goal-name"
              placeholder="Viagem para Europa"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="goal-target">Valor alvo (R$)</Label>
            <Input
              id="goal-target"
              type="number"
              step="0.01"
              min="0.01"
              value={targetAmount}
              onChange={(e) => setTargetAmount(e.target.value)}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="goal-current">Já guardado (R$)</Label>
            <Input
              id="goal-current"
              type="number"
              step="0.01"
              min="0"
              value={currentAmount}
              onChange={(e) => setCurrentAmount(e.target.value)}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="goal-date">Prazo (opcional)</Label>
            <Input id="goal-date" type="date" value={targetDate} onChange={(e) => setTargetDate(e.target.value)} />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="goal-priority">Prioridade</Label>
            <Input
              id="goal-priority"
              type="number"
              min={0}
              value={priority}
              onChange={(e) => setPriority(e.target.value)}
            />
          </div>
          <div className="flex flex-col gap-1.5 sm:col-span-2">
            <Label htmlFor="goal-notes">Notas</Label>
            <Textarea id="goal-notes" placeholder="Detalhes sobre o sonho" value={notes} onChange={(e) => setNotes(e.target.value)} />
          </div>
          <div className="flex flex-col gap-1.5 sm:col-span-2">
            <Label>Meta ativa?</Label>
            <Select value={isActive ? "true" : "false"} onValueChange={(v) => setIsActive(v === "true")}>
              <SelectTrigger className="w-full">
                <SelectValue>{(v: string) => (v === "true" ? "Ativa" : "Inativa")}</SelectValue>
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="true">Ativa</SelectItem>
                <SelectItem value="false">Inativa</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="sm:col-span-2">
            <Button type="submit" disabled={submitting} className="w-full">
              {isEdit ? "Salvar alterações" : "Criar meta"}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
