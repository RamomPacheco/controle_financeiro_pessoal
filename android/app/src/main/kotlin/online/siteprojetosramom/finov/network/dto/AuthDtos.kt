package online.siteprojetosramom.finov.network.dto

import kotlinx.serialization.Serializable

@Serializable
data class LoginRequest(val username: String, val password: String)

@Serializable
data class TokenResponse(val access: String)

@Serializable
data class MeResponse(val username: String)

@Serializable
data class MessageResponse(val detail: String = "")
