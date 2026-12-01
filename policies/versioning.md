# Versioning and release policy

This policy applies to the skill and every Android application created or maintained with it. Follow [Semantic Versioning 2.0.0](https://semver.org/), [Android versioning](https://developer.android.com/studio/publish/versioning), [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) and [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## 1. Independent version streams

The skill and each application have independent release histories. Never copy the skill version into an application's version. The skill's canonical released version is `metadata.version` in SKILL.md. Each application's canonical version is its effective release `versionName` and `versionCode` in its existing build configuration. Do not introduce duplicate version sources without an explicit migration. On main, unreleased changes are tracked separately from the last released version. A Git tag names an exact release commit; it is not a floating channel.

## 2. Select a version by compatibility

For a stable public contract, use MAJOR.MINOR.PATCH (non-negative integers, no leading zeros). PATCH fixes compatible defects, security issues or regressions. MINOR adds backward-compatible functionality or marks a public capability deprecated. MAJOR is reserved for incompatible public changes. Reset lower components when increasing a higher component. The size of a feature, number of tests, time spent, security severity, or marketing name does not determine a major bump. Pure internal refactors or documentation changes need not be released; if packaged as a compatible corrective release, a patch is appropriate. Classify by actual consumer impact, not just commit type. If changes include more than one class, use the highest required bump.

For this skill, the public compatibility contract includes installation paths and layout, documented CLI commands, arguments and exit codes, documented machine-readable report schemas, project-generation interfaces, persisted state formats, and documented release and safety behavior. Add optional commands or fields only when existing consumers remain compatible. For an Android app, define the supported user-visible features, integrations, public APIs, data and migration compatibility, supported devices and documented behavior. Removing a supported capability or introducing an incompatible integration or data change requires review and, if authorized, a major bump; a major bump never authorizes loss of data or a change of application ID or signer.

Before development, inspect the most recent actual published release and supported contracts. Before release, record baseline version, proposed version, rationale, compatibility impact, migration notes if applicable, and test evidence. Do not infer a breaking change merely from an internal rewrite. Use 0.y.z only for a new unstable product with an explicit unstable contract; use 1.0.0 for a new stable initial release. Do not reset an established product's version history.

Examples from skill 6.0.0: compatible bug fix -> 6.0.1; compatible feature -> 6.1.0; incompatible public interface -> 7.0.0. These examples are alternatives from the same baseline, not predetermined milestones.

## 3. Android-specific rules

- `versionName`: stable SemVer without a leading v, e.g. 1.2.3. If an existing app has a non-SemVer scheme, document a safe transition rather than silently rewriting its history.
- `versionCode`: positive integer, separate from SemVer. For a new app start at 1. For an update, inspect the highest previously issued code across all channels and reserved builds. Allocate a new unused integer strictly greater than that high-water mark; never reset the counter when MAJOR or MINOR changes. A simple next-integer allocation is preferred for new apps; preserve an established compatible allocation scheme if one exists. Coordinate concurrent reservations. Use 2,100,000,000 as a conservative upper bound and check destination-specific requirements. Do not wrap around or reuse codes.
- Preserve application ID, production signing identity, upgrade compatibility, and data. Verify actual manifest version, signer and hash of the signed APK against the intended release and previous distributed versions. Check versionCode as a number and versionName using SemVer ordering, not lexical comparison. Fail closed if the prior release history or allocated versionCode cannot be established.
- Distribute the exact same verified APK with the same versionCode, versionName and hash across compatible stores. Listing-only edits do not require a new APK, versionCode or build. A failed unpublished attempt may retry the same reserved version for the same intended release under existing CI controls, but never overwrite a published artifact or reuse a code already issued for different delivered bytes. Record abandoned reservations. Rollback via a new forward-versioned corrective release, not a lower code.
- Android releases default to one signed verified `app-release.apk`, built with trusted local tooling or authorized CI. Alternative formats require explicit per-task request; ENTERPRISE remains APK-only. Do not add CI jobs solely for version calculation.

Example app history (independent of skill): 1.0.0 / code 1 -> 1.0.1 / code 2 -> 1.1.0 / code 3 -> 2.0.0 / code 4. Existing apps can start from a higher observed code.

## 4. Pre-release and build metadata

Use SemVer pre-release identifiers only when deliberately publishing an unstable channel, e.g. `6.1.0-alpha.1`, `6.1.0-beta.1`, `6.1.0-rc.1`. A pre-release sorts below the corresponding stable version. GitHub pre-releases must be marked accordingly and not promoted as latest stable. Build metadata such as `+build.42` does not affect SemVer precedence; never use it instead of incrementing a version or Android versionCode. Keep exact commit and CI run identity in evidence. For Android pre-releases, reserve increasing versionCodes and default to signed release; explicitly requested debug APKs are development-only and never stable releases.

## 5. Git, packaging and release

- Use Conventional Commits: `fix(scope): ...`, `feat(scope): ...`, `docs(scope): ...`, `refactor(scope): ...`, `test(scope): ...`, `chore(scope): ...`; declare incompatible changes with `!` or a `BREAKING CHANGE:` footer. Review real compatibility before choosing a release number.
- Maintain CHANGELOG.md with an Unreleased section and dated releases grouped under Added, Changed, Deprecated, Removed, Fixed and Security as relevant. Keep historical records accurate; do not invent missing dates.
- Use versions without v in metadata and Android versionName; use annotated Git tags `vMAJOR.MINOR.PATCH` for release commits. Use exact stable versions in ZIP names, e.g. `android-principal-engineer-v6.0.1.zip`. Do not use moving main archives as versioned deliverables. Preserve the single APK filename `app-release.apk`.
- Before tagging, review changes and synchronize the skill metadata, README version badges, changelog and release notes; for Android, synchronize effective versionName/versionCode and release notes. Check that the target version and tag are unused and newer than the relevant published baseline, that the version decision is documented, and that tests cover the actual release commit.
- Package from the exact reviewed commit, verify file inventory and SHA-256. For a skill release, attach the ZIP and matching checksum file. For Android, authenticate the successful CI artifact and verify its signature, version, SHA-256 and provenance. Evidence and release notes must match the real artifact, not a previous version's test results.
- Obtain authorization to publish. Create the release with its approved assets and verified tag; prefer immutable GitHub Releases when available. Never move a published tag, overwrite a published asset, or silently rename a released version. Fix errors in a new version and document them. Tagging or documentation work alone does not authorize dispatching GitHub Actions.
- The existing v5.0.0 and v6.0.0 releases are historical. Preserve them even if earlier bump decisions were not rigorously justified. The next release must follow this policy; do not retroactively claim historical compliance.

This is an operational policy, not an automated enforcement tool. Until a verified version gate is implemented, perform the checks explicitly and record evidence. Existing release verification and authorization requirements remain in force.
