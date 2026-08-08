package online.siteprojetosramom.finov.ui.navigation

import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.navigation.NavHostController
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import online.siteprojetosramom.finov.data.AppContainer
import online.siteprojetosramom.finov.data.AuthRepository
import online.siteprojetosramom.finov.ui.common.FullScreenLoading
import online.siteprojetosramom.finov.ui.dashboard.DashboardScreen
import online.siteprojetosramom.finov.ui.login.LoginScreen
import online.siteprojetosramom.finov.ui.transactions.TransactionsScreen

private object Routes {
    const val SPLASH = "splash"
    const val LOGIN = "login"
    const val DASHBOARD = "dashboard"
    const val TRANSACTIONS = "transactions"
}

@Composable
fun FinovNavHost(container: AppContainer, navController: NavHostController = rememberNavController()) {
    NavHost(navController = navController, startDestination = Routes.SPLASH) {
        composable(Routes.SPLASH) {
            SplashScreen(
                authRepository = container.authRepository,
                onResolved = { loggedIn ->
                    val target = if (loggedIn) Routes.DASHBOARD else Routes.LOGIN
                    navController.navigate(target) { popUpTo(Routes.SPLASH) { inclusive = true } }
                },
            )
        }
        composable(Routes.LOGIN) {
            LoginScreen(
                authRepository = container.authRepository,
                onLoggedIn = {
                    navController.navigate(Routes.DASHBOARD) { popUpTo(Routes.LOGIN) { inclusive = true } }
                },
            )
        }
        composable(Routes.DASHBOARD) {
            DashboardScreen(
                financeRepository = container.financeRepository,
                authRepository = container.authRepository,
                onLoggedOut = {
                    navController.navigate(Routes.LOGIN) { popUpTo(0) { inclusive = true } }
                },
                onOpenTransactions = { navController.navigate(Routes.TRANSACTIONS) },
            )
        }
        composable(Routes.TRANSACTIONS) {
            TransactionsScreen(
                financeRepository = container.financeRepository,
                onBack = { navController.popBackStack() },
            )
        }
    }
}

/** Tenta renovar a sessão a partir do cookie de refresh salvo antes de decidir a tela inicial. */
@Composable
private fun SplashScreen(authRepository: AuthRepository, onResolved: (loggedIn: Boolean) -> Unit) {
    LaunchedEffect(Unit) {
        onResolved(authRepository.bootstrap())
    }
    FullScreenLoading()
}
