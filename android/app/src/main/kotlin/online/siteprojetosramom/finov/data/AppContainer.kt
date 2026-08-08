package online.siteprojetosramom.finov.data

import android.content.Context
import online.siteprojetosramom.finov.network.ApiClient
import online.siteprojetosramom.finov.network.TokenStore

/** DI manual simples: uma instância por processo, criada na Application. */
class AppContainer(context: Context) {
    private val tokenStore = TokenStore()
    private val apiClientBundle = ApiClient.create(context, tokenStore)

    val authRepository = AuthRepository(apiClientBundle.apiService, tokenStore, apiClientBundle.cookieJar)
    val financeRepository = FinanceRepository(apiClientBundle.apiService)
}
