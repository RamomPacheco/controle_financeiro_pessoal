package online.siteprojetosramom.finov.network

import okhttp3.Interceptor
import okhttp3.Response

/** Anexa `Authorization: Bearer <token>` em toda chamada, quando há um access token em memória. */
class AuthInterceptor(private val tokenStore: TokenStore) : Interceptor {
    override fun intercept(chain: Interceptor.Chain): Response {
        val token = tokenStore.accessToken
        val request = if (token != null) {
            chain.request().newBuilder().header("Authorization", "Bearer $token").build()
        } else {
            chain.request()
        }
        return chain.proceed(request)
    }
}
