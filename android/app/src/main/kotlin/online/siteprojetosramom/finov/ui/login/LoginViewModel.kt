package online.siteprojetosramom.finov.ui.login

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.launch
import online.siteprojetosramom.finov.data.AuthRepository
import online.siteprojetosramom.finov.data.AuthResult

class LoginViewModel(private val authRepository: AuthRepository) : ViewModel() {
    var username by mutableStateOf("")
        private set
    var password by mutableStateOf("")
        private set
    var isSubmitting by mutableStateOf(false)
        private set
    var errorMessage by mutableStateOf<String?>(null)
        private set

    fun onUsernameChange(value: String) {
        username = value
    }

    fun onPasswordChange(value: String) {
        password = value
    }

    fun submit(onSuccess: () -> Unit) {
        if (username.isBlank() || password.isBlank() || isSubmitting) return
        isSubmitting = true
        errorMessage = null
        viewModelScope.launch {
            when (val result = authRepository.login(username.trim(), password)) {
                is AuthResult.Success -> onSuccess()
                is AuthResult.Failure -> errorMessage = result.message
            }
            isSubmitting = false
        }
    }
}
