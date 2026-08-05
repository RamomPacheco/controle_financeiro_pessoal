"use client";

import { useEffect, useState } from "react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import { api, ApiError } from "@/lib/api-client";
import { formatMoney } from "@/lib/format";
import type { BehaviorProfile, Category, Goal, JustificationCategory, ProfileType, PurchaseRequest, PurchaseVerdict } from "@/lib/types";

const JUSTIFICATION_LABELS: Record<JustificationCategory, string> = {
  necessidade_estrita: "Necessidade Estrita",
  desejo: "Desejo",
  impulso: "Impulso",
  investimento: "Investimento",
};

const VERDICT_LABELS: Record<PurchaseVerdict, string> = {
  alinhada: "Compra Alinhada",
  atencao: "Requer Atenção",
  risco: "Risco aos Objetivos",
};

const VERDICT_BADGE_CLASS: Record<PurchaseVerdict, string> = {
  alinhada: "bg-emerald-600 text-white dark:bg-emerald-500",
  atencao: "bg-amber-500 text-white dark:bg-amber-500",
  risco: "",
};

const PROFILE_LABELS: Record<ProfileType, string> = {
  planejador: "Planejador",
  impulsivo: "Impulsivo",
  poupador_extremo: "Poupador Extremo",
  foco_curto_prazo: "Focado no Curto Prazo",
};

function VerdictBadge({ verdict }: { verdict: PurchaseVerdict }) {
  return (
    <Badge variant={verdict === "risco" ? "destructive" : "default"} className={VERDICT_BADGE_CLASS[verdict]}>
      {VERDICT_LABELS[verdict]}
    </Badge>
  );
}

export default function PurchaseAnalysisPage() {
  const [categories, setCategories] = useState<Category[]>([]);
  const [goals, setGoals] = useState<Goal[]>([]);
  const [profile, setProfile] = useState<BehaviorProfile | null>(null);
  const [history, setHistory] = useState<PurchaseRequest[]>([]);
  const [loading, setLoading] = useState(true);

  const [description, setDescription] = useState("");
  const [amount, setAmount] = useState("");
  const [categoryId, setCategoryId] = useState<string>("");
  const [goalId, setGoalId] = useState<string>("");
  const [justification, setJustification] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<PurchaseRequest | null>(null);

  async function load() {
    setLoading(true);
    try {
      const [cats, goalList, prof, hist] = await Promise.all([
        api.categories.list("expense"),
        api.goals.list(),
        api.behaviorProfile.get(),
        api.purchaseRequests.list(),
      ]);
      setCategories(cats);
      setGoals(goalList);
      setProfile(prof);
      setHistory(hist);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao carregar dados.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    // Fetch-on-mount: not derived state, the lint rule doesn't special-case data fetching.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!description.trim() || !amount) return;
    setSubmitting(true);
    try {
      const created = await api.purchaseRequests.create({
        description: description.trim(),
        amount,
        category: categoryId ? Number(categoryId) : null,
        justification: justification.trim(),
        goal: goalId ? Number(goalId) : null,
      });
      setResult(created);
      setDescription("");
      setAmount("");
      setJustification("");
      const prof = await api.behaviorProfile.get();
      setProfile(prof);
      setHistory((prev) => [created, ...prev]);
    } catch (err) {
      toast.error(err instanceof ApiError ? JSON.stringify(err.body) : "Erro ao analisar a compra.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">Solicitação de Compra</h1>
        {profile && (
          <div className="text-right text-sm">
            <p className="text-muted-foreground">Perfil atual</p>
            <p className="font-medium">{PROFILE_LABELS[profile.profile_type]}</p>
          </div>
        )}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Antes de comprar, analise</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1.5 sm:col-span-2">
              <Label htmlFor="pr-description">O que você quer comprar?</Label>
              <Input
                id="pr-description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                required
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="pr-amount">Valor (R$)</Label>
              <Input
                id="pr-amount"
                type="number"
                step="0.01"
                min="0.01"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                required
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label>Categoria (opcional)</Label>
              <Select value={categoryId} onValueChange={(v) => setCategoryId(v ?? "")}>
                <SelectTrigger className="w-full">
                  <SelectValue>{(v: string) => categories.find((c) => String(c.id) === v)?.name ?? "Nenhuma"}</SelectValue>
                </SelectTrigger>
                <SelectContent>
                  {categories.map((c) => (
                    <SelectItem key={c.id} value={String(c.id)}>
                      {c.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="flex flex-col gap-1.5 sm:col-span-2">
              <Label>Meta relacionada (opcional — se vazio, o sistema escolhe a mais relevante)</Label>
              <Select value={goalId} onValueChange={(v) => setGoalId(v ?? "")}>
                <SelectTrigger className="w-full">
                  <SelectValue>{(v: string) => goals.find((g) => String(g.id) === v)?.name ?? "Automático"}</SelectValue>
                </SelectTrigger>
                <SelectContent>
                  {goals.map((g) => (
                    <SelectItem key={g.id} value={String(g.id)}>
                      {g.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="flex flex-col gap-1.5 sm:col-span-2">
              <Label htmlFor="pr-justification">Por que você quer comprar isso agora?</Label>
              <Textarea
                id="pr-justification"
                rows={3}
                value={justification}
                onChange={(e) => setJustification(e.target.value)}
                placeholder="Explique o motivo com o máximo de detalhe possível."
              />
            </div>
            <div className="sm:col-span-2">
              <Button type="submit" disabled={submitting}>
                Analisar compra
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {result && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              Resultado da análise
              <VerdictBadge verdict={result.verdict} />
            </CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-4 text-sm">
            <div>
              <p className="font-medium">Veredito/Status</p>
              <p className="text-muted-foreground">{VERDICT_LABELS[result.verdict]}</p>
            </div>
            <div>
              <p className="font-medium">Impacto Direto</p>
              <p className="text-muted-foreground">{result.impact_text}</p>
            </div>
            <div>
              <p className="font-medium">Leitura de Perfil</p>
              <p className="text-muted-foreground">{result.profile_reading}</p>
            </div>
            <div>
              <p className="font-medium">Ação Prática</p>
              <p className="text-muted-foreground">{result.action_recommendation}</p>
            </div>
            <p className="text-xs text-muted-foreground">
              Justificativa classificada como <strong>{JUSTIFICATION_LABELS[result.justification_category]}</strong>.
            </p>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Histórico de solicitações</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p className="text-sm text-muted-foreground">Carregando...</p>
          ) : history.length === 0 ? (
            <p className="text-sm text-muted-foreground">Nenhuma solicitação registrada ainda.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Data</TableHead>
                  <TableHead>Descrição</TableHead>
                  <TableHead>Valor</TableHead>
                  <TableHead>Justificativa</TableHead>
                  <TableHead>Veredito</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {history.map((h) => (
                  <TableRow key={h.id}>
                    <TableCell className="whitespace-nowrap">{new Date(h.created_at).toLocaleDateString("pt-BR")}</TableCell>
                    <TableCell className="max-w-48 truncate">{h.description}</TableCell>
                    <TableCell>{formatMoney(h.amount)}</TableCell>
                    <TableCell>{JUSTIFICATION_LABELS[h.justification_category]}</TableCell>
                    <TableCell>
                      <VerdictBadge verdict={h.verdict} />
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
