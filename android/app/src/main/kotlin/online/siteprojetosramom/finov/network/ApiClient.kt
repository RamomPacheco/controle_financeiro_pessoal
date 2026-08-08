package online.siteprojetosramom.finov.network

import android.content.Context
import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import online.siteprojetosramom.finov.BuildConfig
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory

class ApiClientBundle(val apiService: ApiService, val cookieJar: PersistentCookieJar)

object ApiClient {

    fun create(context: Context, tokenStore: TokenStore): ApiClientBundle {
        val baseUrl = BuildConfig.BASE_URL
        val cookieJar = PersistentCookieJar(context)
        val json = Json {
            ignoreUnknownKeys = true
            encodeDefaults = true
        }

        // Cliente "cru" (sem Authenticator) usado só pelo AuthAuthenticator pra chamar
        // /auth/refresh/ sem entrar em recursão. Compartilha o mesmo CookieJar, então lê
        // e regrava o cookie httpOnly de refresh normalmente.
        val refreshClient = OkHttpClient.Builder()
            .cookieJar(cookieJar)
            .build()

        val loggingInterceptor = HttpLoggingInterceptor().apply {
            level = if (BuildConfig.DEBUG) HttpLoggingInterceptor.Level.BASIC else HttpLoggingInterceptor.Level.NONE
        }

        val mainClient = OkHttpClient.Builder()
            .cookieJar(cookieJar)
            .addInterceptor(AuthInterceptor(tokenStore))
            .addInterceptor(loggingInterceptor)
            .authenticator(AuthAuthenticator(baseUrl, refreshClient, tokenStore, json))
            .build()

        val retrofit = Retrofit.Builder()
            .baseUrl(baseUrl)
            .client(mainClient)
            .addConverterFactory(json.asConverterFactory("application/json; charset=UTF-8".toMediaType()))
            .build()

        return ApiClientBundle(retrofit.create(ApiService::class.java), cookieJar)
    }
}
