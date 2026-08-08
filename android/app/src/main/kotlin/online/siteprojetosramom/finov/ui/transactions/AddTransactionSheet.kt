package online.siteprojetosramom.finov.ui.transactions

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import java.time.LocalDate
import java.time.format.DateTimeFormatter
import online.siteprojetosramom.finov.network.dto.AccountDto
import online.siteprojetosramom.finov.network.dto.CategoryDto
import online.siteprojetosramom.finov.ui.common.ErrorBanner
import online.siteprojetosramom.finov.ui.common.formatDateDisplay

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AddTransactionSheet(
    accounts: List<AccountDto>,
    expenseCategories: List<CategoryDto>,
    incomeCategories: List<CategoryDto>,
    isSubmitting: Boolean,
    errorMessage: String?,
    onDismiss: () -> Unit,
    onSubmit: (accountId: Int, categoryId: Int?, amount: String, kind: String, occurredOn: String, description: String?) -> Unit,
) {
    val sheetState = rememberModalBottomSheetState()

    var kind by remember { mutableStateOf("expense") }
    var selectedAccount by remember { mutableStateOf<AccountDto?>(null) }
    var selectedCategory by remember { mutableStateOf<CategoryDto?>(null) }
    var amount by remember { mutableStateOf("") }
    var description by remember { mutableStateOf("") }
    var occurredOn by remember { mutableStateOf(LocalDate.now()) }

    LaunchedEffect(accounts) {
        if (selectedAccount == null) selectedAccount = accounts.firstOrNull()
    }
    LaunchedEffect(kind, expenseCategories, incomeCategories) {
        selectedCategory = null
    }

    val categoryOptions = if (kind == "expense") expenseCategories else incomeCategories

    ModalBottomSheet(onDismissRequest = onDismiss, sheetState = sheetState) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp)
                .padding(bottom = 24.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text("Nova transação", style = MaterialTheme.typography.titleLarge)

            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                KindOption("Despesa", selected = kind == "expense", modifier = Modifier.weight(1f)) { kind = "expense" }
                KindOption("Receita", selected = kind == "income", modifier = Modifier.weight(1f)) { kind = "income" }
            }

            DropdownField(
                label = "Conta",
                selectedLabel = selectedAccount?.name ?: "Selecione uma conta",
                options = accounts,
                optionLabel = { it.name },
                onSelected = { selectedAccount = it },
            )

            DropdownField(
                label = "Categoria",
                selectedLabel = selectedCategory?.name ?: "Sem categoria",
                options = categoryOptions,
                optionLabel = { it.name },
                onSelected = { selectedCategory = it },
                allowNone = true,
                onNoneSelected = { selectedCategory = null },
            )

            OutlinedTextField(
                value = amount,
                onValueChange = { amount = it },
                label = { Text("Valor (R$)") },
                singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                modifier = Modifier.fillMaxWidth(),
            )

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                OutlinedButton(onClick = { occurredOn = occurredOn.minusDays(1) }) { Text("‹ dia") }
                Text(formatDateDisplay(occurredOn.format(DateTimeFormatter.ISO_LOCAL_DATE)), style = MaterialTheme.typography.bodyLarge)
                OutlinedButton(onClick = { occurredOn = occurredOn.plusDays(1) }) { Text("dia ›") }
            }

            OutlinedTextField(
                value = description,
                onValueChange = { description = it },
                label = { Text("Descrição (opcional)") },
                modifier = Modifier.fillMaxWidth(),
            )

            errorMessage?.let { ErrorBanner(it) }

            Button(
                onClick = {
                    val account = selectedAccount ?: return@Button
                    onSubmit(
                        account.id,
                        selectedCategory?.id,
                        amount.replace(",", "."),
                        kind,
                        occurredOn.format(DateTimeFormatter.ISO_LOCAL_DATE),
                        description.takeIf { it.isNotBlank() },
                    )
                },
                enabled = !isSubmitting && selectedAccount != null && amount.isNotBlank(),
                modifier = Modifier.fillMaxWidth(),
            ) {
                if (isSubmitting) {
                    CircularProgressIndicator(modifier = Modifier.padding(2.dp), strokeWidth = 2.dp)
                } else {
                    Text("Salvar")
                }
            }
        }
    }
}

@Composable
private fun KindOption(label: String, selected: Boolean, modifier: Modifier = Modifier, onClick: () -> Unit) {
    if (selected) {
        Button(onClick = onClick, modifier = modifier) { Text(label) }
    } else {
        OutlinedButton(onClick = onClick, modifier = modifier) { Text(label) }
    }
}

@Composable
private fun <T> DropdownField(
    label: String,
    selectedLabel: String,
    options: List<T>,
    optionLabel: (T) -> String,
    onSelected: (T) -> Unit,
    modifier: Modifier = Modifier,
    allowNone: Boolean = false,
    onNoneSelected: () -> Unit = {},
) {
    var expanded by remember { mutableStateOf(false) }
    Column(modifier = modifier) {
        Text(label, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Box {
            OutlinedButton(onClick = { expanded = true }, modifier = Modifier.fillMaxWidth()) {
                Text(selectedLabel)
            }
            DropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
                if (allowNone) {
                    DropdownMenuItem(text = { Text("Sem categoria") }, onClick = { onNoneSelected(); expanded = false })
                }
                options.forEach { option ->
                    DropdownMenuItem(text = { Text(optionLabel(option)) }, onClick = { onSelected(option); expanded = false })
                }
            }
        }
    }
}
