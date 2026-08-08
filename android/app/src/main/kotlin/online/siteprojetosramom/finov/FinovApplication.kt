package online.siteprojetosramom.finov

import android.app.Application
import online.siteprojetosramom.finov.data.AppContainer

class FinovApplication : Application() {
    lateinit var container: AppContainer
        private set

    override fun onCreate() {
        super.onCreate()
        container = AppContainer(this)
    }
}
