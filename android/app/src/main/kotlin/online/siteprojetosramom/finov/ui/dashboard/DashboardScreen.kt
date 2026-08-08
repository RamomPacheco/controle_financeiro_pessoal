package online.siteprojetosramom.finov.ui.dashboard

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.List
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExtendedFloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import kotlinx.coroutines.launch
import online.siteprojetosramom.finov.data.AuthRepository
import online.siteprojetosramom.finov.data.FinanceRepository
import online.siteprojetosramom.finov.network.dto.BudgetAlertDto
import online.siteprojetosramom.finov.network.dto.BudgetVsActualDto
import online.siteprojetosramom.finov.network.dto.DashboardSummaryDto
import online.siteprojetosramom.finov.ui.common.ErrorBanner
import online.siteprojetosramom.finov.ui.common.FullScreenLoading
import online.siteprojetosramom.finov.ui.common.UiState
import online.siteprojetosramom.finov.ui.common.formatMoney
import online.siteprojetosramom.finov.ui.common.monthLabel

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DashboardScreen(
    financeRepository: FinanceRepository,
    authRepository: AuthRepository,
    onLoggedOut: () -> Unit,
    onOpenTransactions: () -> Unit,
) {
    val viewModel: DashboardViewModel = viewModel(
        factory = viewModelFactory { initializer { DashboardViewModel(financeRepository) } },
    )
    val year by viewModel.year.collectAsState()
    val month by viewModel.month.collectAsState()
    val state by viewModel.state.collectAsState()
    val scope = rememberCoroutineScope()

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Finov") },
                actions = {
                    TextButton(onClick = { scope.launch { authRepository.logout(); onLoggedOut() } }) {
                        Text("Sair")
                    }
                },
            )
        },
        floatingActionButton = {
            ExtendedFloatingActionButton(
                onClick = onOpenTransactions,
                icon = { Icon(Icons.AutoMirrored.Filled.List, contentDescription = null) },
                text = { Text("Transações") },
            )
        },
    ) { padding ->
        when (val s = state) {
            is UiState.Loading -> FullScreenLoading(modifier = Modifier.padding(padding))
            is UiState.Error -> Box(Modifier.padding(padding).padding(16.dp)) { ErrorBanner(s.message) }
            is UiState.Success -> DashboardContent(
                summary = s.data,
                year = year,
                month = month,
                onPrevMonth = viewModel::previousMonth,
                onNextMonth = viewModel::nextMonth,
                modifier = Modifier.padding(padding),
            )
        }
    }
}

@Composable
private fun DashboardContent(
    summary: DashboardSummaryDto,
    year: Int,
    month: Int,
    onPrevMonth: () -> Unit,
    onNextMonth: () -> Unit,
    modifier: Modifier = Modifier,
) {
    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                TextButton(onClick = onPrevMonth) { Text("‹") }
                Text(monthLabel(year, month), style = MaterialTheme.typography.titleMedium)
                TextButton(onClick = onNextMonth) { Text("›") }
            }
        }

        items(summary.alertas) { alert -> BudgetAlertCard(alert) }

        item {
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp), modifier = Modifier.fillMaxWidth()) {
                KpiCard("Saldo consolidado", summary.kpis.saldo_consolidado, Modifier.weight(1f))
                KpiCard("Resultado do mês", summary.kpis.resultado_mes, Modifier.weight(1f))
            }
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp), modifier = Modifier.fillMaxWidth()) {
                KpiCard("Receitas", summary.kpis.receitas_mes, Modifier.weight(1f))
                KpiCard("Despesas", summary.kpis.despesas_mes, Modifier.weight(1f))
            }
        }

        if (summary.orcamento_vs_realizado.isNotEmpty()) {
            item { Text("Orçamento x realizado", style = MaterialTheme.typography.titleMedium) }
            items(summary.orcamento_vs_realizado) { row -> BudgetRow(row) }
        }
    }
}

@Composable
private fun KpiCard(label: String, value: String, modifier: Modifier = Modifier) {
    Card(modifier = modifier) {
        Column(modifier = Modifier.padding(16.dp)) {
            Text(label, style = MaterialTheme.typography.bodySmall)
            Text(formatMoney(value), style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
        }
    }
}

@Composable
private fun BudgetAlertCard(alert: BudgetAlertDto) {
    val critical = alert.nivel == "estourado"
    val container = if (critical) MaterialTheme.colorScheme.errorContainer else MaterialTheme.colorScheme.tertiaryContainer
    val onContainer = if (critical) MaterialTheme.colorScheme.onErrorContainer else MaterialTheme.colorScheme.onTertiaryContainer
    Card(colors = CardDefaults.cardColors(containerColor = container)) {
        Text(alert.mensagem, color = onContainer, modifier = Modifier.padding(12.dp))
    }
}

@Composable
private fun BudgetRow(row: BudgetVsActualDto) {
    Card {
        Column(modifier = Modifier.padding(12.dp)) {
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Text(row.categoria, fontWeight = FontWeight.Medium)
                Text("${row.pct.toInt()}%")
            }
            Text(
                "${formatMoney(row.gasto)} de ${formatMoney(row.limite)}",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}
