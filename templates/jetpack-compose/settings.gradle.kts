pluginManagement {
    repositories { google(); mavenCentral(); gradlePluginPortal() }
    // Resolve the published implementation directly, without the separate marker POM.
    // Keep the requested version aligned with the Kotlin pin in build.gradle.kts.
    resolutionStrategy {
        eachPlugin {
            if (requested.id.id == "org.jetbrains.kotlin.plugin.compose") {
                requested.version?.let { version ->
                    useModule("org.jetbrains.kotlin:compose-compiler-gradle-plugin:$version")
                }
            }
        }
    }
}
dependencyResolutionManagement { repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS); repositories { google(); mavenCentral() } }
rootProject.name = "AndroidApplication"
include(":app")
