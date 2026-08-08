package online.siteprojetosramom.finov.ui.transactions

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import java.time.LocalDate
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import online.siteprojetosramom.finov.data.FinanceRepository
import online.siteprojetosramom.finov.network.dto.AccountDto
import online.siteprojetosramom.finov.network.dto.CategoryDto
import online.siteprojetosramom.finov.network.dto.TransactionDto
import online.siteprojetosramom.finov.ui.common.UiState

class TransactionsViewModel(private val financeRepository: FinanceRepository) : ViewModel() {

    private val today = LocalDate.now()
    private val _year = MutableStateFlow(today.year)
    private val _month = MutableStateFlow(today.monthValue)
    val year: StateFlow<Int> = _year.asStateFlow()
    val month: StateFlow<Int> = _month.asStateFlow()

    private val _state = MutableStateFlow<UiState<List<TransactionDto>>>(UiState.Loading)
    val state: StateFlow<UiState<List<TransactionDto>>> = _state.asStateFlow()

    private val _accounts = MutableStateFlow<List<AccountDto>>(emptyList())
    val accounts: StateFlow<List<AccountDto>> = _accounts.asStateFlow()

    private val _expenseCategories = MutableStateFlow<List<CategoryDto>>(emptyList())
    val expenseCategories: StateFlow<List<CategoryDto>> = _expenseCategories.asStateFlow()

    private val _incomeCategories = MutableStateFlow<List<CategoryDto>>(emptyList())
    val incomeCategories: StateFlow<List<CategoryDto>> = _incomeCategories.asStateFlow()

    private val _isCreating = MutableStateFlow(false)
    val isCreating: StateFlow<Boolean> = _isCreating.asStateFlow()

    private val _createError = MutableStateFlow<String?>(null)
    val createError: StateFlow<String?> = _createError.asStateFlow()

    init {
        load()
        loadFormOptions()
    }

    fun previousMonth() = changeMonth(-1)

    fun nextMonth() = changeMonth(1)

    private fun changeMonth(delta: Int) {
        var y = _year.value
        var m = _month.value + delta
        if (m < 1) {
            m = 12
            y -= 1
        } else if (m > 12) {
            m = 1
            y += 1
        }
        _year.value = y
        _month.value = m
        load()
    }

    fun load() {
        _state.value = UiState.Loading
        viewModelScope.launch {
            _state.value = try {
                UiState.Success(financeRepository.transactions(_year.value, _month.value))
            } catch (e: Exception) {
                UiState.Error(e.message ?: "Erro ao carregar transações.")
            }
        }
    }

    private fun loadFormOptions() {
        viewModelScope.launch {
            try {
                _accounts.value = financeRepository.accounts()
            } catch (_: Exception) {
                // formulário fica sem opções — usuário vê o dropdown vazio, sem travar a tela
            }
        }
        viewModelScope.launch {
            try {
                _expenseCategories.value = financeRepository.categories("expense")
            } catch (_: Exception) {
            }
        }
        viewModelScope.launch {
            try {
                _incomeCategories.value = financeRepository.categories("income")
            } catch (_: Exception) {
            }
        }
    }

    fun clearCreateError() {
        _createError.value = null
    }

    fun createTransaction(
        accountId: Int,
        categoryId: Int?,
        amount: String,
        kind: String,
        occurredOn: String,
        description: String?,
        onSuccess: () -> Unit,
    ) {
        if (_isCreating.value) return
        _isCreating.value = true
        _createError.value = null
        viewModelScope.launch {
            try {
                financeRepository.createTransaction(accountId, categoryId, amount, kind, occurredOn, description)
                load()
                onSuccess()
            } catch (e: Exception) {
                _createError.value = e.message ?: "Erro ao criar transação."
            } finally {
                _isCreating.value = false
            }
        }
    }
}
