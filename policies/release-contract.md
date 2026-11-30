# Non-negotiable release contract
- Android compilation and Android Gradle tests run exclusively in an authorized GitHub Actions job on reviewed code. No local compilation, debug variant, debug signing, AAB, APKS, XAPK or alternate package output.
- Deliver exactly one signed, verified universal release APK. The unsigned release intermediate is never delivered or uploaded as an APK. An authenticated encrypted CMS handoff between CI jobs is permitted only for signing. Do not weaken lint, tests, R8 or resource shrinking to hide failures.
- Do not expose secrets or change application ID, production signing identity, database compatibility or existing behavior without authorization. Do not dispatch, publish, or alter credentials without permission.
- Prefer reuse of authenticated exact-commit artifacts after independently verifying the APK; no rebuild solely for compatible stores. If trust or provenance is incomplete, stop and disclose the blocker.
- Internal instructions and technical records are English; all user-facing replies, reports and progress are Spanish. Preserve app localization and original diagnostics.
- Apply [versioning and release policy](versioning.md): separate skill and app histories, classify compatibility, verify the intended release version and monotonically increasing Android versionCode against published history, and preserve immutable tags and artifacts.

- Apply [application documentation and attribution policy](app-documentation.md) before app distribution; verify authorship, applicable notices, support/privacy disclosures and installed-version credits as relevant. Documentation-only changes must not trigger a new Android build.
