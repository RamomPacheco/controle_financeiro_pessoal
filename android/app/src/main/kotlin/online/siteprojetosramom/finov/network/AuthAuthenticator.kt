package online.siteprojetosramom.finov.network

import kotlinx.serialization.json.Json
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import okhttp3.Route
import online.siteprojetosramom.finov.network.dto.TokenResponse

/**
 * Renova o access token automaticamente quando uma chamada volta 401 — usa o cookie
 * httpOnly de refresh (guardado no CookieJar compartilhado com [refreshClient]), com
 * lock pra não disparar refreshes concorrentes quando várias chamadas falham juntas.
 * Espelha o tryRefresh()/retry de frontend/lib/api-client.ts:49.
 *
 * [refreshClient] é um OkHttpClient separado (sem este Authenticator anexado) só pra
 * evitar recursão ao chamar /auth/refresh/.
 */
class AuthAuthenticator(
    private val baseUrl: String,
    private val refreshClient: OkHttpClient,
    private val tokenStore: TokenStore,
    private val json: Json,
) : okhttp3.Authenticator {

    override fun authenticate(route: Route?, response: Response): Request? {
        if (responseCount(response) > 1) return null

        synchronized(this) {
            val tokenUsedInFailedRequest = response.request.header("Authorization")
            val current = tokenStore.accessToken
            val freshToken = if (current != null && "Bearer $current" != tokenUsedInFailedRequest) {
                // outra chamada concorrente já renovou enquanto esperávamos o lock
                current
            } else {
                doRefresh()
            } ?: return null

            return response.request.newBuilder()
                .header("Authorization", "Bearer $freshToken")
                .build()
        }
    }

    private fun doRefresh(): String? {
        val request = Request.Builder()
            .url(baseUrl + "auth/refresh/")
            .post("".toRequestBody(null))
            .build()
        return try {
            refreshClient.newCall(request).execute().use { resp ->
                if (!resp.isSuccessful) return null
                val body = resp.body.string()
                val token = json.decodeFromString(TokenResponse.serializer(), body).access
                tokenStore.accessToken = token
                token
            }
        } catch (_: Exception) {
            null
        }
    }

    private fun responseCount(response: Response): Int {
        var count = 1
        var prior = response.priorResponse
        while (prior != null) {
            count++
            prior = prior.priorResponse
        }
        return count
    }
}
