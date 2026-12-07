buildscript {
    repositories { google(); mavenCentral(); gradlePluginPortal() }
    // Security-maintenance pins for the buildscript classpath only.
    // Do not add these libraries to application runtime dependencies.
    configurations.getByName("classpath").resolutionStrategy.force(
        "com.google.guava:guava:33.8.0-jre",
        "org.apache.commons:commons-lang3:3.22.0",
        "org.bitbucket.b_c:jose4j:0.9.7",
        "org.bouncycastle:bcpkix-jdk18on:1.87",
        "org.bouncycastle:bcprov-jdk18on:1.87",
        "org.bouncycastle:bcutil-jdk18on:1.87",
        "org.jdom:jdom2:2.0.6.1"
    )
    dependencies { classpath("org.jetbrains.kotlin:kotlin-gradle-plugin:2.5.0") }
}
plugins {
    id("com.android.application") version "9.4.1" apply false
    id("org.jetbrains.kotlin.plugin.compose") version "2.5.0" apply false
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
