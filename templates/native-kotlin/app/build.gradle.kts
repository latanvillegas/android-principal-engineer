plugins { id("com.android.application") }
android {
    namespace = "__APP_ID__"
    compileSdk = 37
    buildToolsVersion = "36.0.0"
    defaultConfig {
        applicationId = "__APP_ID__"
        minSdk = 24
        targetSdk = 37
        versionCode = 1
        versionName = "1.0.0"
    }
    buildTypes {
        release {
            isDebuggable = false
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    lint { abortOnError = true; checkReleaseBuilds = true }
}
androidComponents {
    val selected = providers.gradleProperty("apeArtifact").orElse("release").get()
    require(selected in setOf("release", "debug", "aab")) { "Unsupported apeArtifact" }
    beforeVariants(selector().all()) { variant ->
        if (variant.buildType != (if (selected == "debug") "debug" else "release")) variant.enable = false
    }
}
dependencies { testImplementation("junit:junit:4.13.2") }
