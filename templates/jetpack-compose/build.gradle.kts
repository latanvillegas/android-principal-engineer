buildscript {
    repositories { google(); mavenCentral(); gradlePluginPortal() }
    dependencies { classpath("org.jetbrains.kotlin:kotlin-gradle-plugin:2.4.21") }
}
plugins {
    id("com.android.application") version "9.3.1" apply false
    id("org.jetbrains.kotlin.plugin.compose") version "2.4.21" apply false
}

// Only one artifact family per invocation; debug/AAB are per-task opt-ins.
val apeArtifact = providers.gradleProperty("apeArtifact").orElse("release").get()
require(apeArtifact in setOf("release", "debug", "aab")) { "Unsupported apeArtifact" }
gradle.taskGraph.whenReady {
    val forbidden = allTasks.filter { task ->
        val n = task.name.lowercase(java.util.Locale.ROOT)
        // Release-native metadata tasks are not debug variants.
        val releaseMetadata = n in setOf("stripreleasedebugsymbols", "mergereleasenativedebugmetadata")
        val debugTask = (n.contains("debug") && !releaseMetadata) || n.contains("androidtest")
        val bundleTask = Regex("bundle(?:[a-z0-9]*release)?").matches(n)
        val apkTask = Regex("(assemble|package)[a-z0-9]*release").matches(n)
        (apeArtifact != "debug" && debugTask) ||
            (apeArtifact != "aab" && bundleTask) ||
            (apeArtifact != "release" && apkTask)
    }
    if (forbidden.isNotEmpty()) throw GradleException("Forbidden build tasks: ${forbidden.map { it.path }}")
}
