from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Optional

from . import services
from .models import (
    BehaviorProfile,
    Category,
    Goal,
    JustificationCategory,
    ProfileType,
    PurchaseRequest,
    PurchaseVerdict,
)

NEED_KEYWORDS = [
    "preciso",
    "necess",
    "conserto",
    "consertar",
    "saúde",
    "saude",
    "remédio",
    "remedio",
    "obrigatório",
    "obrigatorio",
    "urgente",
    "quebrou",
    "estragou",
    "essencial",
]
IMPULSE_KEYWORDS = [
    "vi na loja",
    "vitrine",
    "promoção",
    "promocao",
    "desconto",
    "não resisti",
    "nao resisti",
    "hoje mesmo",
    "agora mesmo",
    "impulso",
    "de repente",
]
INVESTMENT_KEYWORDS = [
    "investimento",
    "investir",
    "rende",
    "renda passiva",
    "retorno",
    "valoriza",
    "patrimônio",
    "patrimonio",
    "aposentadoria",
]
DESIRE_KEYWORDS = ["quero", "gostaria", "sempre quis", "desejo", "sonho"]

MIN_JUSTIFICATION_LEN = 12
PROFILE_WINDOW = 20
MIN_HISTORY_FOR_PROFILE = 3


def classify_justification(justification: str) -> str:
    text = (justification or "").strip().lower()
    if len(text) < MIN_JUSTIFICATION_LEN:
        return JustificationCategory.IMPULSO
    if any(k in text for k in NEED_KEYWORDS):
        return JustificationCategory.NECESSIDADE_ESTRITA
    if any(k in text for k in INVESTMENT_KEYWORDS):
        return JustificationCategory.INVESTIMENTO
    if any(k in text for k in IMPULSE_KEYWORDS):
        return JustificationCategory.IMPULSO
    if any(k in text for k in DESIRE_KEYWORDS):
        return JustificationCategory.DESEJO
    return JustificationCategory.DESEJO


@dataclass
class GoalImpact:
    goal: Optional[Goal]
    pct_of_remaining: Optional[float]
    delay_months: Optional[int]
    text: str


def _pick_goal(goal: Optional[Goal]) -> Optional[Goal]:
    if goal is not None:
        return goal
    nearest = Goal.objects.filter(target_date__isnull=False).order_by("target_date").first()
    return nearest or Goal.objects.order_by("created_at").first()


def compute_goal_impact(goal: Optional[Goal], amount: Decimal) -> GoalImpact:
    goal = _pick_goal(goal)
    if goal is None:
        return GoalImpact(
            goal=None,
            pct_of_remaining=None,
            delay_months=None,
            text=(
                "Nenhuma meta cadastrada — não é possível medir o impacto exato desta compra "
                "nos seus objetivos financeiros."
            ),
        )

    remaining = Decimal(goal.target_amount) - Decimal(goal.current_amount)
    pct_of_remaining = float(amount / remaining * 100) if remaining > 0 else None
    delay_months: Optional[int] = None
    if goal.monthly_contribution and goal.monthly_contribution > 0:
        delay_months = math.ceil(amount / goal.monthly_contribution)

    parts: list[str] = []
    if delay_months:
        parts.append(f"Atrasa a meta '{goal.name}' em {delay_months} mês(es) de aporte planejado.")
    if pct_of_remaining is not None:
        parts.append(f"Consome {pct_of_remaining:.1f}% do valor que ainda falta para a meta '{goal.name}'.")
    if not parts:
        parts.append(f"A meta '{goal.name}' já está concluída ou não há valor restante a considerar.")
    return GoalImpact(goal=goal, pct_of_remaining=pct_of_remaining, delay_months=delay_months, text=" ".join(parts))


def category_budget_pressure(category: Optional[Category], amount: Decimal, on_date: date) -> Optional[float]:
    if category is None:
        return None
    rows = services.budgets_vs_actual(on_date.year, on_date.month)
    for r in rows:
        if r["categoria"] == category.name:
            limit = r["limite"]
            if limit <= 0:
                return None
            projected_spent = r["gasto"] + float(amount)
            return projected_spent / limit * 100
    return None


def determine_verdict(
    justification_category: str,
    delay_months: Optional[int],
    pct_of_remaining: Optional[float],
    budget_pressure_pct: Optional[float],
) -> str:
    risco = (
        justification_category == JustificationCategory.IMPULSO
        or (delay_months is not None and delay_months >= 2)
        or (pct_of_remaining is not None and pct_of_remaining >= 30)
        or (budget_pressure_pct is not None and budget_pressure_pct >= 100)
    )
    if risco:
        return PurchaseVerdict.RISCO

    atencao = (
        justification_category == JustificationCategory.DESEJO
        or (delay_months is not None and delay_months >= 1)
        or (pct_of_remaining is not None and pct_of_remaining >= 10)
        or (budget_pressure_pct is not None and budget_pressure_pct >= 80)
    )
    if atencao:
        return PurchaseVerdict.ATENCAO

    return PurchaseVerdict.ALINHADA


def action_for_verdict(verdict: str) -> str:
    if verdict == PurchaseVerdict.RISCO:
        return "Adie a compra por pelo menos 30 dias e procure uma alternativa mais barata antes de decidir."
    if verdict == PurchaseVerdict.ATENCAO:
        return "Espere de 7 a 15 dias e reavalie se a compra continua fazendo sentido antes de prosseguir."
    return "Pode prosseguir com a compra."


def infer_profile(current_category: str, current_verdict: str) -> tuple[str, str]:
    history = list(
        PurchaseRequest.objects.order_by("-created_at").values_list("justification_category", "verdict")[
            : PROFILE_WINDOW - 1
        ]
    )
    history.append((current_category, current_verdict))
    total = len(history)

    if total < MIN_HISTORY_FOR_PROFILE:
        return ProfileType.PLANEJADOR, (
            "Ainda há poucas solicitações registradas para traçar um perfil confiável; continue "
            "registrando suas decisões de compra para refinar essa leitura."
        )

    impulse_ratio = sum(1 for c, _ in history if c == JustificationCategory.IMPULSO) / total
    risk_ratio = sum(1 for _, v in history if v == PurchaseVerdict.RISCO) / total
    need_invest_ratio = sum(
        1 for c, _ in history if c in (JustificationCategory.NECESSIDADE_ESTRITA, JustificationCategory.INVESTIMENTO)
    ) / total
    desire_ratio = sum(1 for c, _ in history if c == JustificationCategory.DESEJO) / total
    aligned_ratio = sum(1 for _, v in history if v == PurchaseVerdict.ALINHADA) / total

    if impulse_ratio >= 0.4:
        return ProfileType.IMPULSIVO, (
            f"{impulse_ratio:.0%} das suas últimas solicitações foram classificadas como compra por "
            "impulso — um padrão de decisões rápidas e pouco planejadas."
        )
    if aligned_ratio >= 0.7 and need_invest_ratio >= 0.5:
        return ProfileType.POUPADOR_EXTREMO, (
            f"{aligned_ratio:.0%} das suas compras recentes estão alinhadas aos objetivos, priorizando "
            "necessidade e investimento — um padrão de forte disciplina de poupança."
        )
    if desire_ratio >= 0.5 and risk_ratio >= 0.3:
        return ProfileType.FOCO_CURTO_PRAZO, (
            f"Boa parte das suas solicitações recentes ({desire_ratio:.0%}) são desejos com risco aos "
            "objetivos de longo prazo — indício de foco no curto prazo."
        )
    return ProfileType.PLANEJADOR, (
        "Seu histórico recente mostra decisões equilibradas entre desejo e necessidade, com risco "
        "controlado aos seus objetivos — um padrão de planejamento consistente."
    )


def analyze_purchase(
    *,
    description: str,
    amount: Decimal,
    category: Optional[Category],
    justification: str,
    goal: Optional[Goal],
    on_date: Optional[date] = None,
) -> dict:
    on_date = on_date or date.today()
    justification_category = classify_justification(justification)
    goal_impact = compute_goal_impact(goal, amount)
    budget_pressure_pct = category_budget_pressure(category, amount, on_date)

    impact_parts = [goal_impact.text]
    if budget_pressure_pct is not None:
        impact_parts.append(
            f"Também compromete {budget_pressure_pct:.0f}% do orçamento mensal da categoria "
            f"'{category.name}' (já somando esta compra)."
        )
    impact_text = " ".join(impact_parts)

    verdict = determine_verdict(
        justification_category, goal_impact.delay_months, goal_impact.pct_of_remaining, budget_pressure_pct
    )
    profile_type, profile_reading = infer_profile(justification_category, verdict)
    action_recommendation = action_for_verdict(verdict)

    BehaviorProfile.objects.update_or_create(
        pk=1, defaults={"profile_type": profile_type, "summary": profile_reading}
    )

    return {
        "justification_category": justification_category,
        "goal": goal_impact.goal,
        "verdict": verdict,
        "impact_text": impact_text,
        "profile_reading": profile_reading,
        "action_recommendation": action_recommendation,
    }
