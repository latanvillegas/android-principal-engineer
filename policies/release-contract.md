# Adaptive release-first contract (unreleased v7)

- Complete the requested work directly. Prefer trusted local Android SDK/Gradle, then authorized CI if local execution is impractical. Choose the simplest route consistent with target policy.
- Default to exactly one signed, verified universal `app-release.apk`; compile only release. No automatic debug APK, AAB, APKS, XAPK, split, test APK or second deliverable. Never fall back to another artifact on failure.
- Alternate formats require an explicit per-task request. Build only the requested format; verify signing and provenance appropriate to that format. For formats without bundled support use official compatible tools only when explicitly requested.
- Preserve existing package identity, production signer, data and behavior. For new apps securely establish a dedicated persistent release key when authorized. Never substitute debug keys, expose credentials, commit private keys or silently rotate an existing signer. An unsigned intermediate is never a delivered release.
- Prefer newest mutually compatible stable versions from official release and compatibility tables. Pin exact versions and wrapper hashes. No previews or dynamic versions by default. Preserve working existing toolchains unless upgrade is needed or requested.
- Reuse verified artifacts; avoid duplicate builds. Diagnose failures, correct root causes and retry within reasonable resource limits. Respect explicit budgets. Do not demand redundant approvals for authorized ordinary build steps. Ask only for indispensable inputs or permissions. No unauthorized publication, external upload, credential changes or paid resource consumption.
- Scale tests, documentation and reviews to scope and risk. Never suppress a failing required test or misstate evidence. Apply versioning and documentation requirements for distribution.

## Profiles
FAST (default) and STANDARD: direct local or normal CI builds and proportional checks. PRODUCTION: verified release signer, manifest, version, alignment, hash and provenance. ENTERPRISE: protected two-runner CMS workflow, exact-commit controller, budgets and isolated signing when required by project or user. The strict legacy contract applies only there; preserve mandatory target policies. All profiles default to release APK. Explicit alternatives use a separate scoped path, not the protected APK workflow.

Internal code and records are English; user communication is Spanish.
