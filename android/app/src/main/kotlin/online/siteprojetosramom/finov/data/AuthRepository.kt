package online.siteprojetosramom.finov.data

import kotlinx.serialization.json.Json
import online.siteprojetosramom.finov.network.ApiService
import online.siteprojetosramom.finov.network.PersistentCookieJar
import online.siteprojetosramom.finov.network.TokenStore
import online.siteprojetosramom.finov.network.dto.LoginRequest
import online.siteprojetosramom.finov.network.dto.MessageResponse
import retrofit2.HttpException

sealed interface AuthResult {
    data object Success : AuthResult
    data class Failure(val message: String) : AuthResult
}

/**
 * Espelha frontend/lib/auth-context.tsx: bootstrap tenta refresh silencioso a partir
 * do cookie salvo, login/logout atualizam o access token em memória + username.
 */
class AuthRepository(
    private val api: ApiService,
    private val tokenStore: TokenStore,
    private val cookieJar: PersistentCookieJar,
) {
    private val errorJson = Json { ignoreUnknownKeys = true }

    var username: String? = null
        private set

    suspend fun bootstrap(): Boolean {
        return try {
            tokenStore.accessToken = api.refresh().access
            username = api.me().username
            true
        } catch (e: Exception) {
            tokenStore.accessToken = null
            false
        }
    }

    suspend fun login(user: String, password: String): AuthResult {
        return try {
            tokenStore.accessToken = api.login(LoginRequest(user, password)).access
            username = api.me().username
            AuthResult.Success
        } catch (e: HttpException) {
            AuthResult.Failure(extractDetail(e) ?: "Usuário ou senha inválidos.")
        } catch (e: Exception) {
            AuthResult.Failure("Erro de conexão. Verifique sua internet.")
        }
    }

    suspend fun logout() {
        try {
            api.logout()
        } catch (_: Exception) {
            // best-effort — limpa localmente mesmo se a chamada falhar
        } finally {
            tokenStore.accessToken = null
            username = null
            cookieJar.clear()
        }
    }

    private fun extractDetail(e: HttpException): String? {
        val body = e.response()?.errorBody()?.string() ?: return null
        return try {
            errorJson.decodeFromString(MessageResponse.serializer(), body).detail.ifBlank { null }
        } catch (_: Exception) {
            null
        }
    }
}
