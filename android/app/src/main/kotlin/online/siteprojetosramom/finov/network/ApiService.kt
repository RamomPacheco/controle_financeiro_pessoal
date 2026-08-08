package online.siteprojetosramom.finov.network

import online.siteprojetosramom.finov.network.dto.AccountDto
import online.siteprojetosramom.finov.network.dto.CategoryDto
import online.siteprojetosramom.finov.network.dto.DashboardSummaryDto
import online.siteprojetosramom.finov.network.dto.LoginRequest
import online.siteprojetosramom.finov.network.dto.MeResponse
import online.siteprojetosramom.finov.network.dto.MessageResponse
import online.siteprojetosramom.finov.network.dto.TokenResponse
import online.siteprojetosramom.finov.network.dto.TransactionCreateRequest
import online.siteprojetosramom.finov.network.dto.TransactionDto
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Query

interface ApiService {

    @POST("auth/login/")
    suspend fun login(@Body body: LoginRequest): TokenResponse

    @POST("auth/refresh/")
    suspend fun refresh(): TokenResponse

    @POST("auth/logout/")
    suspend fun logout(): MessageResponse

    @GET("auth/me/")
    suspend fun me(): MeResponse

    @GET("dashboard/summary/")
    suspend fun dashboardSummary(@Query("year") year: Int, @Query("month") month: Int): DashboardSummaryDto

    @GET("transactions/")
    suspend fun transactions(@Query("year") year: Int, @Query("month") month: Int): List<TransactionDto>

    @POST("transactions/")
    suspend fun createTransaction(@Body body: TransactionCreateRequest): TransactionDto

    @GET("accounts/")
    suspend fun accounts(): List<AccountDto>

    @GET("categories/")
    suspend fun categories(@Query("kind") kind: String? = null): List<CategoryDto>
}
