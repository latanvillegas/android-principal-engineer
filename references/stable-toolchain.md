# Stable compatible toolchain selection

Checked 2026-12-01 using official releases and compatibility tables. Proposed starter pins: AGP 9.3.1, Gradle 9.7.0, Kotlin 2.4.21 with built-in Kotlin, JDK 17, compile/target SDK 36, min SDK 24, Build Tools 36.0.0. Compose BOM 2026.06.01 (stable Compose 1.11.4), compiler plugin 2.4.21 and Activity 1.12.4. This baseline is under real integration validation. The initial API 37 starter failed actual SDK provisioning on GitHub Actions (run 46678116901: sdkmanager could not find platforms;android-37). API 36 is the explicit revised stable starter target pending real build evidence, not an automatic downgrade of existing user projects. Recheck available stable SDK packages before changing the starter pin.

Gradle 9.9.3 and AGP 9.5.3 are newer stable versions, but Kotlin 2.4.21's published fully supported range ends at Gradle 9.7.0 and AGP 9.3.1. Choose a mutually compatible baseline over mixing newest independent releases. JDK 17 and Build Tools 36.0.0 are documented AGP defaults.

- https://kotlinlang.org/docs/gradle-configure-project.html
- https://developer.android.com/build/releases/agp-9-3-0-release-notes
- https://developer.android.com/build/releases/gradle-plugin
- https://developer.android.com/build/migrate-to-built-in-kotlin
- https://gradle.org/releases/
- https://gradle.org/release-checksums/
- https://developer.android.com/blog/posts/jetpack-compose-november-2026-release
- https://developer.android.com/jetpack/androidx/releases/activity
- https://developer.android.com/about/versions/16/setup-sdk

Before new projects and deliberate upgrades, recheck current stable releases, compatibility (including Compose/KSP/NDK as needed), official wrapper hashes, SDK availability, target API changes and actual build results. Pin exact versions, update both templates and workflows together. Preserve compatible existing tooling; never use previews or dynamic versions by default.

The separate Real integration validation workflow executes real release APK smoke builds for native and Compose using the pinned toolchain. Check completed workflow logs for actual results; do not infer a successful build from version documentation or unit tests.

AGP 9 changes android.onlyEnableUnitTestForTheTestedBuildType to true by default; explicitly set false in both starter gradle.properties to enable release unit tests while leaving debug variants disabled unless explicitly selected. Official release notes: https://developer.android.com/build/releases/agp-9-0-0-release-notes. Run 46678624002 confirmed API 36 installation and actual Gradle configuration, but exposed the missing release unit-test task; the following smoke build must verify the correction.

The live AGP 9 task graph includes stripReleaseDebugSymbols and mergeReleaseNativeDebugMetadata in release builds. Exact release metadata task exceptions must not permit debug variants or test APK artifacts.

Run 46679553657 native release completed real Gradle build, signing and independent verification. Compose AAR metadata rejected newer libraries requiring API 37, unavailable in the runner. Select stable June 2026 BOM and Activity 1.12.4 for API 36 pending actual smoke evidence. Do not suppress AAR checks. Official sources: https://developer.android.com/blog/posts/what-s-new-in-the-jetpack-compose-august-26-release and https://developer.android.com/jetpack/androidx/releases/activity. Upgrade only after the stable SDK is actually available and compatibility verified.

## Compose plugin resolution (dev, 2026-12-07)
Run 47897509974 failed at the Compose plugin marker `org.jetbrains.kotlin.plugin.compose:org.jetbrains.kotlin.plugin.compose.gradle.plugin:2.4.21`, before compilation. The official Gradle Plugin Portal lists 2.4.21 (https://plugins.gradle.org/plugin/org.jetbrains.kotlin.plugin.compose/2.4.21), and the same pins passed earlier real smoke builds (run 47895456353). Keep the exact Kotlin and Compose versions; no evidence requires a downgrade. The Compose-only settings overlay maps the exact plugin ID to its implementation module `org.jetbrains.kotlin:compose-compiler-gradle-plugin` using the requested version and Gradle's documented `pluginManagement.resolutionStrategy.eachPlugin/useModule` (https://docs.gradle.org/current/userguide/plugins_intermediate.html). No new repositories, credentials, dynamic versions or disabled checks. This removes the separate marker lookup; actual dependency availability and APK compilation still require real CI evidence. Native settings remain unchanged.

## Stable compatible candidate refresh — 2026-12-07
Official Kotlin compatibility table now lists stable Kotlin 2.5.0 (released 2026-12-02), Gradle through 9.8.1 and AGP through 9.4.1: https://kotlinlang.org/docs/gradle-configure-project.html and https://kotlinlang.org/docs/releases.html. AGP 9.4 requires at least Gradle 9.6.0 (https://developer.android.com/build/releases/about-agp). Select Kotlin and Compose compiler 2.5.0, Gradle 9.8.1, AGP 9.4.1 as the new dev starter candidate. Gradle 9.9.3 and AGP 9.5.3 exceed the published fully supported maximum for Kotlin 2.5.0. Retain SDK 36, Build Tools 36.0.0, JDK 17, BOM 2026.06.01 and Activity 1.12.4 until an upgraded SDK and library matrix is verified. Direct compiler resolution remains enabled. Official wrapper and distribution SHA-256 pins from https://gradle.org/release-checksums/ are added without removing prior approved wrapper versions. Exact native and Compose release, signing, branch smoke and Python tests must establish the new baseline; publication is not authorized. No previews are needed. Use beta versions only for an explicit justified need after actual isolated compatibility validation, never as a fallback for network restrictions.
