package online.siteprojetosramom.finov.ui.common

import java.text.NumberFormat
import java.time.LocalDate
import java.time.format.DateTimeFormatter
import java.time.format.DateTimeParseException
import java.util.Locale

private val ptBr = Locale.forLanguageTag("pt-BR")
private val currencyFormat: NumberFormat = NumberFormat.getCurrencyInstance(ptBr)

fun formatMoney(value: String): String = formatMoney(value.toDoubleOrNull() ?: 0.0)

fun formatMoney(value: Double): String = currencyFormat.format(value)

private val isoDate: DateTimeFormatter = DateTimeFormatter.ISO_LOCAL_DATE
private val displayDate: DateTimeFormatter = DateTimeFormatter.ofPattern("dd/MM/yyyy", ptBr)

fun formatDateDisplay(iso: String): String = try {
    LocalDate.parse(iso, isoDate).format(displayDate)
} catch (_: DateTimeParseException) {
    iso
}

private val monthNames = listOf(
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
)

fun monthLabel(year: Int, month: Int): String = "${monthNames[month - 1]} $year"
