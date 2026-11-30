pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }
dependencyResolutionManagement { repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS); repositories { google(); mavenCentral() } }
rootProject.name = "AndroidApplication"
include(":app")
if (System.getenv("GITHUB_ACTIONS") != "true" || System.getenv("CI") != "true") {
    throw GradleException("Android builds are allowed only in GitHub Actions")
}
