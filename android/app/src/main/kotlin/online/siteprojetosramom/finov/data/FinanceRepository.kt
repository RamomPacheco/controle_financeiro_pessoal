package online.siteprojetosramom.finov.data

import online.siteprojetosramom.finov.network.ApiService
import online.siteprojetosramom.finov.network.dto.AccountDto
import online.siteprojetosramom.finov.network.dto.CategoryDto
import online.siteprojetosramom.finov.network.dto.DashboardSummaryDto
import online.siteprojetosramom.finov.network.dto.TransactionCreateRequest
import online.siteprojetosramom.finov.network.dto.TransactionDto

class FinanceRepository(private val api: ApiService) {

    suspend fun dashboardSummary(year: Int, month: Int): DashboardSummaryDto = api.dashboardSummary(year, month)

    suspend fun transactions(year: Int, month: Int): List<TransactionDto> = api.transactions(year, month)

    suspend fun createTransaction(
        accountId: Int,
        categoryId: Int?,
        amount: String,
        kind: String,
        occurredOn: String,
        description: String?,
    ): TransactionDto = api.createTransaction(
        TransactionCreateRequest(
            account = accountId,
            category = categoryId,
            amount = amount,
            kind = kind,
            occurred_on = occurredOn,
            description = description?.ifBlank { null },
        ),
    )

    suspend fun accounts(): List<AccountDto> = api.accounts()

    suspend fun categories(kind: String? = null): List<CategoryDto> = api.categories(kind)
}
