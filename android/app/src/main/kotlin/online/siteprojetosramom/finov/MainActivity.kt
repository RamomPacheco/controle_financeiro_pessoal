package online.siteprojetosramom.finov

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import online.siteprojetosramom.finov.ui.navigation.FinovNavHost
import online.siteprojetosramom.finov.ui.theme.FinovTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val container = (application as FinovApplication).container
        setContent {
            FinovTheme {
                FinovNavHost(container = container)
            }
        }
    }
}
