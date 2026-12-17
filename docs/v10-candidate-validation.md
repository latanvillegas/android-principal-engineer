# v10.0.0 candidate and persistent preview migration

Historical evidence only: the persistent Preview setup below is superseded for new development builds by [the current branch policy](branch-fast-build.md). Do not apply the old prerequisites to new Preview builds.

## Published baseline and scope

The annotated v9.0.0 tag resolves to d3f72d79cb654ceb96e324fae575d1369c3d4850 (stable Release published 2026-12-08). Preserve all published tags and package bytes. The 10.0.0 candidate is a major change because a previously allowed dev Release Preview without persistent preview credentials is now blocked. All thirteen skill identities, 25 role profiles, installer/update backup rules, production signing identity, toolchain pins and Apache-2.0 licensing remain unchanged. No publication or certification is implied.

## Migration for application repositories

1. Review the current project, exact dev commit, application ID, existing preview certificate and production certificate. Back up existing preview identities securely; do not rotate a working signer.
2. If no dedicated preview identity exists, provision a separate PKCS12 key with alias preview and a strong private password, outside the repository. Follow [branch build instructions](branch-fast-build.md#stable-release-preview-on-dev). Never reuse a production key.
3. Configure the protected GitHub environment preview-signing restricted to trusted dev. Store PREVIEW_KEYSTORE_BASE64 and PREVIEW_KEYSTORE_PASSWORD as environment secrets. Set the repository variable PREVIEW_CERT_SHA256 to the independent 64-hex certificate digest. No secrets in source, logs, chat or public artifacts.
4. Preserve the production application ID and signer; the branch Release Preview uses the .preview suffix. Confirm compatibility with existing installed previews, including versionCode and original certificate. A previous ephemeral signer may require explicitly authorized reinstall; do not uninstall or clear data automatically.
5. Generate one Release Preview on dev or reuse a verified same-commit artifact. Missing fingerprint fails before Gradle; missing signing secrets fail at isolated signing. Check exact package, certificate and alignment. Successful scoped cleanup leaves only the final APK. Debug is explicit and uses a test signer; no production release or prerelease is produced.
6. Run real device checks only when authorized. No emulator, FCM, automatic public scan, automatic promotion or production secret exposure.

## Required evidence before stable publication

Maintain the sixteen existing technical gates in scripts/release_readiness.py. Exact candidate Python tests, three verified distribution archives, Native/Compose compilation and signing, four provider checks, named Gitee, Python and Maven SCA, host acceptance for ChatGPT/AntiGem/portable, and license review must be supported by real evidence. Public Build Scan is still a separate explicit-consent gate under the existing preflight; no consent is inferred from a release request. A change to that release gate would require separate owner approval. No model session or public scan is triggered merely by version preparation. Comparative certification is independent and remains NOT_RUN until actual reviewed sessions exist.

The validated preview mechanism at ac028e3202dc66dd2d3f2889338793e4a00aeea5 used a dedicated disposable fixture certificate and one real native APK (run 48791326536). Certificate equality, key cleanup, and the single final artifact invariant were observed. This is historical mechanism evidence, not proof of any application's persistent protected credentials. Revalidate if relevant template or toolchain code changes. Never relabel earlier runs as exact-candidate evidence.

Use full candidate validation and independently inspect the actual logs, advisory dispositions, archive hashes, host behavior and licensing. The exact version transition automatically selects the ordinary full technical CI and all three packages, but not public scans or model evaluations. Use the existing on-demand workflows for separately authorized diagnostics. Do not treat skipped checks as passed. See [CI scope](ci-scope.md), [historical v9 requirements](v9-candidate-validation.md), and the [versioning policy](../policies/versioning.md). Publication requires a reviewed exact candidate, authorized promotion to main and an unused stable annotated tag with verified matching assets. No automatic release, tag or prerelease.
