package online.siteprojetosramom.finov.network.dto

import kotlinx.serialization.Serializable

@Serializable
data class AccountDto(
    val id: Int,
    val name: String,
    val account_type: String,
    val initial_balance: String,
    val institution: String? = null,
    val created_at: String,
)

@Serializable
data class CategoryDto(
    val id: Int,
    val name: String,
    val kind: String,
    val color: String? = null,
)

@Serializable
data class TransactionDto(
    val id: Int,
    val account: Int,
    val account_name: String,
    val category: Int? = null,
    val category_name: String? = null,
    val amount: String,
    val kind: String,
    val occurred_on: String,
    val description: String? = null,
    val created_at: String,
)

@Serializable
data class TransactionCreateRequest(
    val account: Int,
    val category: Int? = null,
    val amount: String,
    val kind: String,
    val occurred_on: String,
    val description: String? = null,
)
