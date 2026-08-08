"use client";

import { Plus, X } from "lucide-react";
import { useEffect, useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { api, ApiError, type SubscriptionPayload } from "@/lib/api-client";
import type { Category, Subscription } from "@/lib/types";

const NO_CATEGORY = "__none__";

interface SubscriptionFormDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  subscription: Subscription | null;
  categories: Category[];
  onSaved: () => void | Promise<void>;
}

export function SubscriptionFormDialog({
  open,
  onOpenChange,
  subscription,
  categories,
  onSaved,
}: SubscriptionFormDialogProps) {
  const isEdit = subscription !== null;

  const [name, setName] = useState("");
  const [plan, setPlan] = useState("");
  const [amount, setAmount] = useState("10");
  const [dueDay, setDueDay] = useState("1");
  const [categoryId, setCategoryId] = useState(NO_CATEGORY);
  const [reason, setReason] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [shared, setShared] = useState(false);
  const [members, setMembers] = useState<string[]>([]);
  const [submitting, setSubmitting] = useState(false);

  function resetForm() {
    if (subscription) {
      setName(subscription.name);
      setPlan(subscription.plan);
      setAmount(subscription.amount);
      setDueDay(String(subscription.due_day));
      setCategoryId(subscription.category ? String(subscription.category) : NO_CATEGORY);
      setReason(subscription.reason);
      setIsActive(subscription.is_active);
      setShared(subscription.members.length > 0);
      setMembers(subscription.members.length > 0 ? subscription.members.map((m) => m.name) : [""]);
    } else {
      setName("");
      setPlan("");
      setAmount("10");
      setDueDay("1");
      setCategoryId(NO_CATEGORY);
      setReason("");
      setIsActive(true);
      setShared(false);
      setMembers([""]);
    }
  }

  useEffect(() => {
    if (!open) return;
    // Sync form state from the `subscription` prop when the dialog opens — not derived
    // state, the lint rule doesn't special-case syncing from a just-changed prop.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    resetForm();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `resetForm` is redefined every render
  }, [open, subscription]);

  function addMemberField() {
    setMembers((prev) => [...prev, ""]);
  }

  function removeMemberField(index: number) {
    setMembers((prev) => prev.filter((_, i) => i !== index));
  }

  function updateMemberField(index: number, value: string) {
    setMembers((prev) => prev.map((m, i) => (i === index ? value : m)));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    setSubmitting(true);
    try {
      const payload: SubscriptionPayload = {
        name: name.trim(),
        plan: plan.trim(),
        amount: amount || "0",
        due_day: Math.max(1, Math.min(Number(dueDay) || 1, 31)),
        category: categoryId === NO_CATEGORY ? null : Number(categoryId),
        reason: reason.trim(),
        is_active: isActive,
        members: shared ? members.filter((m) => m.trim()).map((m) => ({ name: m.trim() })) : [],
      };
      if (isEdit) {
        await api.subscriptions.update(subscription.id, payload);
        toast.success("Assinatura atualizada.");
      } else {
        await api.subscriptions.create(payload);
        toast.success("Assinatura criada.");
      }
      onOpenChange(false);
      await onSaved();
    } catch (err) {
      toast.error(err instanceof ApiError ? JSON.stringify(err.body) : "Erro ao salvar assinatura.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{isEdit ? "Editar assinatura" : "Nova assinatura"}</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="sub-name">Nome</Label>
            <Input id="sub-name" placeholder="Netflix" value={name} onChange={(e) => setName(e.target.value)} required />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="sub-plan">Plano</Label>
            <Input id="sub-plan" placeholder="Premium 4K" value={plan} onChange={(e) => setPlan(e.target.value)} />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="sub-amount">Valor mensal (R$)</Label>
            <Input
              id="sub-amount"
              type="number"
              step="0.01"
              min="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="sub-day">Dia de cobrança</Label>
            <Input
              id="sub-day"
              type="number"
              min={1}
              max={31}
              value={dueDay}
              onChange={(e) => setDueDay(e.target.value)}
            />
          </div>
          <div className="flex flex-col gap-1.5 sm:col-span-2">
            <Label>Categoria</Label>
            <Select value={categoryId} onValueChange={(v) => setCategoryId(v ?? NO_CATEGORY)}>
              <SelectTrigger className="w-full">
                <SelectValue placeholder="Sem categoria">
                  {(v: string) =>
                    v === NO_CATEGORY ? "Sem categoria" : (categories.find((c) => String(c.id) === v)?.name ?? "")
                  }
                </SelectValue>
              </SelectTrigger>
              <SelectContent>
                <SelectItem value={NO_CATEGORY}>Sem categoria</SelectItem>
                {categories.map((c) => (
                  <SelectItem key={c.id} value={String(c.id)}>
                    {c.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="flex flex-col gap-1.5 sm:col-span-2">
            <Label htmlFor="sub-reason">Motivo da compra</Label>
            <Textarea
              id="sub-reason"
              placeholder="Por que assinamos isso?"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label>Assinatura ativa?</Label>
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
          <div className="flex flex-col gap-1.5">
            <Label>Mais alguém tem acesso?</Label>
            <Select
              value={shared ? "true" : "false"}
              onValueChange={(v) => {
                const next = v === "true";
                setShared(next);
                if (next && members.length === 0) setMembers([""]);
              }}
            >
              <SelectTrigger className="w-full">
                <SelectValue>{(v: string) => (v === "true" ? "Sim" : "Não")}</SelectValue>
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="false">Não</SelectItem>
                <SelectItem value="true">Sim</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {shared && (
            <div className="flex flex-col gap-2 sm:col-span-2">
              <Label>Pessoas com acesso</Label>
              {members.map((memberName, index) => (
                <div key={index} className="flex items-center gap-2">
                  <Input
                    placeholder="Nome"
                    value={memberName}
                    onChange={(e) => updateMemberField(index, e.target.value)}
                  />
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    onClick={() => removeMemberField(index)}
                    disabled={members.length === 1}
                  >
                    <X className="size-4" />
                    <span className="sr-only">Remover</span>
                  </Button>
                </div>
              ))}
              <Button type="button" variant="outline" size="sm" className="w-fit" onClick={addMemberField}>
                <Plus className="size-4" />
                Adicionar pessoa
              </Button>
            </div>
          )}

          <div className="sm:col-span-2">
            <Button type="submit" disabled={submitting} className="w-full">
              {isEdit ? "Salvar alterações" : "Criar assinatura"}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
