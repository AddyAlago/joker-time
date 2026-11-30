plugins { id("com.android.application") }

android {
    namespace = "dev.addyalago.jokertime"
    compileSdk = 36
    defaultConfig {
        applicationId = "dev.addyalago.jokertime"
        minSdk = 34
        targetSdk = 36
        versionCode = 1
        versionName = "0.1.0"
    }
    buildTypes {
        release { isMinifyEnabled = false }
    }
}
