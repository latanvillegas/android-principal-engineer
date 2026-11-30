plugins {
    id("com.android.application") version "8.13.2" apply false
    id("org.jetbrains.kotlin.android") version "2.2.21" apply false
    id("org.jetbrains.kotlin.plugin.compose") version "2.2.21" apply false
}
gradle.taskGraph.whenReady {
    val forbidden = allTasks.filter {
        val n = it.name.lowercase(java.util.Locale.ROOT)
        n.contains("debug") || Regex("bundle(?:[a-z0-9]*release)?").matches(n) || n.contains("androidtest")
    }
    if (forbidden.isNotEmpty()) throw GradleException("Forbidden build tasks: ${forbidden.map { it.path }}")
}
