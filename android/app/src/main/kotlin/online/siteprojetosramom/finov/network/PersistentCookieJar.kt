package online.siteprojetosramom.finov.network

import android.content.Context
import okhttp3.Cookie
import okhttp3.CookieJar
import okhttp3.HttpUrl

/**
 * CookieJar persistido em SharedPreferences — guarda o cookie httpOnly de refresh
 * entre reaberturas do app. `httpOnly` só impede acesso via JS de página web; um
 * cliente HTTP nativo pode guardar e reenviar o cookie normalmente.
 */
class PersistentCookieJar(context: Context) : CookieJar {

    private val prefs = context.applicationContext.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
    private val cookies = mutableListOf<Cookie>()

    init {
        prefs.getStringSet(KEY_COOKIES, emptySet())
            ?.mapNotNull(::deserialize)
            ?.let { cookies.addAll(it) }
    }

    @Synchronized
    override fun saveFromResponse(url: HttpUrl, newCookies: List<Cookie>) {
        val now = System.currentTimeMillis()
        for (cookie in newCookies) {
            cookies.removeAll { it.name == cookie.name && it.domain == cookie.domain && it.path == cookie.path }
            if (cookie.expiresAt > now) cookies.add(cookie)
        }
        persist()
    }

    @Synchronized
    override fun loadForRequest(url: HttpUrl): List<Cookie> {
        val now = System.currentTimeMillis()
        val expired = cookies.filter { it.expiresAt <= now }
        if (expired.isNotEmpty()) {
            cookies.removeAll(expired)
            persist()
        }
        return cookies.filter { it.matches(url) }
    }

    @Synchronized
    fun clear() {
        cookies.clear()
        persist()
    }

    private fun persist() {
        prefs.edit().putStringSet(KEY_COOKIES, cookies.map(::serialize).toSet()).apply()
    }

    private fun serialize(cookie: Cookie): String = listOf(
        cookie.name,
        cookie.value,
        cookie.domain,
        cookie.path,
        cookie.expiresAt.toString(),
        cookie.secure.toString(),
        cookie.httpOnly.toString(),
        cookie.hostOnly.toString(),
    ).joinToString(SEPARATOR)

    private fun deserialize(raw: String): Cookie? {
        val parts = raw.split(SEPARATOR)
        if (parts.size != 8) return null
        return try {
            val builder = Cookie.Builder()
                .name(parts[0])
                .value(parts[1])
                .expiresAt(parts[4].toLong())
                .path(parts[3])
            if (parts[7].toBoolean()) builder.hostOnlyDomain(parts[2]) else builder.domain(parts[2])
            if (parts[5].toBoolean()) builder.secure()
            if (parts[6].toBoolean()) builder.httpOnly()
            builder.build()
        } catch (_: Exception) {
            null
        }
    }

    companion object {
        private const val PREFS_NAME = "finov_cookies"
        private const val KEY_COOKIES = "cookies"
        private const val SEPARATOR = ""
    }
}
