package online.siteprojetosramom.finov.network.dto

import kotlinx.serialization.Serializable

@Serializable
data class KpisDto(
    val saldo_consolidado: String,
    val receitas_mes: String,
    val despesas_mes: String,
    val resultado_mes: String,
)

@Serializable
data class BudgetVsActualDto(
    val categoria: String,
    val limite: Double,
    val gasto: Double,
    val restante: Double,
    val pct: Double,
)

@Serializable
data class BudgetAlertDto(
    val categoria: String,
    val limite: Double,
    val gasto: Double,
    val restante: Double,
    val pct: Double,
    val nivel: String,
    val meta_nome: String? = null,
    val meta_restante: Double? = null,
    val mensagem: String,
)

/**
 * Só modela os campos usados pelo MVP mobile (KPIs, orçamento x realizado, alertas).
 * O backend manda mais campos (séries diárias, parcelamentos, últimas transações) —
 * ignorados aqui via `ignoreUnknownKeys = true` na configuração do Json (ApiClient.kt).
 */
@Serializable
data class DashboardSummaryDto(
    val year: Int,
    val month: Int,
    val kpis: KpisDto,
    val orcamento_vs_realizado: List<BudgetVsActualDto> = emptyList(),
    val alertas: List<BudgetAlertDto> = emptyList(),
)
