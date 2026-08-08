package online.siteprojetosramom.finov.network

/** Access token em memória, nunca persistido em disco — mesma decisão do front web. */
class TokenStore {
    @Volatile
    var accessToken: String? = null
}
