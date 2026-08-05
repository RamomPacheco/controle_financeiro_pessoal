from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from . import analysis
from .models import (
    BehaviorProfile,
    Budget,
    Category,
    Goal,
    JustificationCategory,
    ProfileType,
    PurchaseRequest,
    PurchaseVerdict,
    TransactionKind,
)


class ClassifyJustificationTests(TestCase):
    def test_need_keyword(self):
        self.assertEqual(
            analysis.classify_justification("Preciso trocar o remédio urgente que acabou."),
            JustificationCategory.NECESSIDADE_ESTRITA,
        )

    def test_investment_keyword(self):
        self.assertEqual(
            analysis.classify_justification("É um investimento que deve render bons retornos."),
            JustificationCategory.INVESTIMENTO,
        )

    def test_impulse_keyword(self):
        self.assertEqual(
            analysis.classify_justification("Vi na loja e não resisti, comprei na hora."),
            JustificationCategory.IMPULSO,
        )

    def test_short_text_is_impulse(self):
        self.assertEqual(analysis.classify_justification("porque sim"), JustificationCategory.IMPULSO)

    def test_desire_keyword(self):
        self.assertEqual(
            analysis.classify_justification("Sempre quis ter esse relógio para usar no dia a dia."),
            JustificationCategory.DESEJO,
        )


class GoalImpactTests(TestCase):
    def test_no_goals_returns_none(self):
        impact = analysis.compute_goal_impact(None, Decimal("100"))
        self.assertIsNone(impact.goal)
        self.assertIsNone(impact.delay_months)
        self.assertIn("Nenhuma meta cadastrada", impact.text)

    def test_delay_months_calculation(self):
        goal = Goal.objects.create(
            name="Viagem",
            target_amount=Decimal("6000"),
            current_amount=Decimal("1000"),
            monthly_contribution=Decimal("250"),
        )
        impact = analysis.compute_goal_impact(goal, Decimal("500"))
        self.assertEqual(impact.delay_months, 2)
        self.assertIn("2 mês(es)", impact.text)

    def test_pct_of_remaining_calculation(self):
        goal = Goal.objects.create(
            name="Reserva",
            target_amount=Decimal("10000"),
            current_amount=Decimal("5000"),
        )
        impact = analysis.compute_goal_impact(goal, Decimal("1000"))
        self.assertAlmostEqual(impact.pct_of_remaining, 20.0)


class VerdictTests(TestCase):
    def test_impulse_is_always_risco(self):
        verdict = analysis.determine_verdict(JustificationCategory.IMPULSO, None, None, None)
        self.assertEqual(verdict, PurchaseVerdict.RISCO)

    def test_necessidade_baixo_impacto_is_alinhada(self):
        verdict = analysis.determine_verdict(JustificationCategory.NECESSIDADE_ESTRITA, None, 5.0, None)
        self.assertEqual(verdict, PurchaseVerdict.ALINHADA)

    def test_desejo_moderado_is_atencao(self):
        verdict = analysis.determine_verdict(JustificationCategory.DESEJO, None, None, None)
        self.assertEqual(verdict, PurchaseVerdict.ATENCAO)

    def test_large_delay_is_risco(self):
        verdict = analysis.determine_verdict(JustificationCategory.NECESSIDADE_ESTRITA, 3, None, None)
        self.assertEqual(verdict, PurchaseVerdict.RISCO)


class ProfileInferenceTests(TestCase):
    def test_insufficient_history_defaults_to_planejador(self):
        profile_type, summary = analysis.infer_profile(JustificationCategory.DESEJO, PurchaseVerdict.ATENCAO)
        self.assertEqual(profile_type, ProfileType.PLANEJADOR)
        self.assertIn("poucas solicitações", summary)

    def test_impulsive_history_flips_profile(self):
        for _ in range(4):
            PurchaseRequest.objects.create(
                description="Compra por impulso",
                amount=Decimal("100"),
                justification_category=JustificationCategory.IMPULSO,
                verdict=PurchaseVerdict.RISCO,
                impact_text="x",
                profile_reading="x",
                action_recommendation="x",
            )
        profile_type, _summary = analysis.infer_profile(JustificationCategory.IMPULSO, PurchaseVerdict.RISCO)
        self.assertEqual(profile_type, ProfileType.IMPULSIVO)


class AnalyzePurchaseIntegrationTests(TestCase):
    def test_analyze_purchase_updates_behavior_profile_singleton(self):
        result = analysis.analyze_purchase(
            description="Notebook novo",
            amount=Decimal("3000"),
            category=None,
            justification="Vi na loja e não resisti.",
            goal=None,
        )
        self.assertEqual(result["verdict"], PurchaseVerdict.RISCO)
        profile = BehaviorProfile.current()
        self.assertEqual(profile.profile_type, ProfileType.PLANEJADOR)  # insufficient history yet

    def test_budget_pressure_pushes_verdict_to_risco(self):
        category = Category.objects.create(name="Lazer", kind=TransactionKind.EXPENSE)
        today = date.today()
        Budget.objects.create(category=category, year=today.year, month=today.month, amount_limit=Decimal("200"))
        result = analysis.analyze_purchase(
            description="Show",
            amount=Decimal("250"),
            category=category,
            justification="Sempre quis ver essa banda ao vivo.",
            goal=None,
            on_date=today,
        )
        self.assertEqual(result["verdict"], PurchaseVerdict.RISCO)
        self.assertIn("orçamento mensal", result["impact_text"])


class PurchaseRequestApiTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username="tester", password="pass1234")
        self.client = APIClient()
        self.client.force_authenticate(user=user)

    def test_create_purchase_request_returns_four_expected_fields(self):
        goal = Goal.objects.create(
            name="Casa própria",
            target_amount=Decimal("50000"),
            current_amount=Decimal("10000"),
            monthly_contribution=Decimal("500"),
        )
        response = self.client.post(
            "/api/purchase-requests/",
            {
                "description": "Celular novo",
                "amount": "2000",
                "justification": "Vi na loja e não resisti, comprei na hora.",
                "goal": goal.id,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        data = response.data
        self.assertIn("verdict", data)
        self.assertIn("impact_text", data)
        self.assertIn("profile_reading", data)
        self.assertIn("action_recommendation", data)
        self.assertEqual(data["verdict"], PurchaseVerdict.RISCO)

    def test_behavior_profile_endpoint(self):
        response = self.client.get("/api/behavior-profile/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("profile_type", response.data)
