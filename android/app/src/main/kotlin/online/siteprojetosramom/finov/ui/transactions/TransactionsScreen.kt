package online.siteprojetosramom.finov.ui.transactions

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
import androidx.compose.material.icons.filled.Add
import androidx.compose.material3.Card
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import online.siteprojetosramom.finov.data.FinanceRepository
import online.siteprojetosramom.finov.network.dto.TransactionDto
import online.siteprojetosramom.finov.ui.common.ErrorBanner
import online.siteprojetosramom.finov.ui.common.FullScreenLoading
import online.siteprojetosramom.finov.ui.common.UiState
import online.siteprojetosramom.finov.ui.common.formatDateDisplay
import online.siteprojetosramom.finov.ui.common.formatMoney
import online.siteprojetosramom.finov.ui.common.monthLabel
import online.siteprojetosramom.finov.ui.theme.Green600

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TransactionsScreen(financeRepository: FinanceRepository, onBack: () -> Unit) {
    val viewModel: TransactionsViewModel = viewModel(
        factory = viewModelFactory { initializer { TransactionsViewModel(financeRepository) } },
    )
    val year by viewModel.year.collectAsState()
    val month by viewModel.month.collectAsState()
    val state by viewModel.state.collectAsState()
    val accounts by viewModel.accounts.collectAsState()
    val expenseCategories by viewModel.expenseCategories.collectAsState()
    val incomeCategories by viewModel.incomeCategories.collectAsState()
    val isCreating by viewModel.isCreating.collectAsState()
    val createError by viewModel.createError.collectAsState()

    var sheetOpen by remember { mutableStateOf(false) }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Transações") },
                navigationIcon = { TextButton(onClick = onBack) { Text("‹ Voltar") } },
            )
        },
        floatingActionButton = {
            FloatingActionButton(onClick = { sheetOpen = true }) {
                Icon(Icons.Filled.Add, contentDescription = "Nova transação")
            }
        },
    ) { padding ->
        Column(modifier = Modifier.padding(padding).fillMaxSize()) {
            Row(
                modifier = Modifier.fillMaxWidth().padding(16.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                TextButton(onClick = viewModel::previousMonth) { Text("‹") }
                Text(monthLabel(year, month), style = MaterialTheme.typography.titleMedium)
                TextButton(onClick = viewModel::nextMonth) { Text("›") }
            }

            when (val s = state) {
                is UiState.Loading -> FullScreenLoading()
                is UiState.Error -> ErrorBanner(s.message, modifier = Modifier.padding(16.dp))
                is UiState.Success -> {
                    if (s.data.isEmpty()) {
                        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                            Text(
                                "Nenhuma transação neste mês.",
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                    } else {
                        LazyColumn(
                            contentPadding = PaddingValues(horizontal = 16.dp, vertical = 8.dp),
                            verticalArrangement = Arrangement.spacedBy(8.dp),
                        ) {
                            items(s.data, key = { it.id }) { tx -> TransactionRow(tx) }
                        }
                    }
                }
            }
        }
    }

    if (sheetOpen) {
        AddTransactionSheet(
            accounts = accounts,
            expenseCategories = expenseCategories,
            incomeCategories = incomeCategories,
            isSubmitting = isCreating,
            errorMessage = createError,
            onDismiss = {
                sheetOpen = false
                viewModel.clearCreateError()
            },
            onSubmit = { accountId, categoryId, amount, kind, occurredOn, description ->
                viewModel.createTransaction(accountId, categoryId, amount, kind, occurredOn, description) {
                    sheetOpen = false
                }
            },
        )
    }
}

@Composable
private fun TransactionRow(tx: TransactionDto) {
    val isExpense = tx.kind == "expense"
    Card {
        Row(
            modifier = Modifier.fillMaxWidth().padding(12.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            Column {
                Text(tx.category_name ?: "Sem categoria", fontWeight = FontWeight.Medium)
                Text(
                    "${formatDateDisplay(tx.occurred_on)} · ${tx.account_name}",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                tx.description?.takeIf { it.isNotBlank() }?.let {
                    Text(it, style = MaterialTheme.typography.bodySmall)
                }
            }
            Text(
                (if (isExpense) "-" else "+") + formatMoney(tx.amount),
                color = if (isExpense) MaterialTheme.colorScheme.error else Green600,
                fontWeight = FontWeight.SemiBold,
            )
        }
    }
}
