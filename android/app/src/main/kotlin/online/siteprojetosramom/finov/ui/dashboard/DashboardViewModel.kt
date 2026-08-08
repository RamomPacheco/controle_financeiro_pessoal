package online.siteprojetosramom.finov.ui.dashboard

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import java.time.LocalDate
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import online.siteprojetosramom.finov.data.FinanceRepository
import online.siteprojetosramom.finov.network.dto.DashboardSummaryDto
import online.siteprojetosramom.finov.ui.common.UiState

class DashboardViewModel(private val financeRepository: FinanceRepository) : ViewModel() {

    private val today = LocalDate.now()
    private val _year = MutableStateFlow(today.year)
    private val _month = MutableStateFlow(today.monthValue)
    val year: StateFlow<Int> = _year.asStateFlow()
    val month: StateFlow<Int> = _month.asStateFlow()

    private val _state = MutableStateFlow<UiState<DashboardSummaryDto>>(UiState.Loading)
    val state: StateFlow<UiState<DashboardSummaryDto>> = _state.asStateFlow()

    init {
        load()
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
                UiState.Success(financeRepository.dashboardSummary(_year.value, _month.value))
            } catch (e: Exception) {
                UiState.Error(e.message ?: "Erro ao carregar o dashboard.")
            }
        }
    }
}
