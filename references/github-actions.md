# GitHub Actions release setup (v4)

> **Scope (unreleased v7):** This describes the GitHub Actions implementation of the ENTERPRISE protected APK workflow/controller. For LOCAL or OTHER CI/CLOUD use [portable enterprise release](enterprise-portable.md). Ordinary builds may use [adaptive build](adaptive-build.md); do not apply these hard requirements universally. Enterprise remains release-only.

Use only `.github/workflows/android-release.yml` on a reviewed main commit, with main also the repository default branch and explicit production build authorization. For development use dev and the separate branch workflow after the user's variant choice; see [DEV_FIRST](../policies/git-branch-policy.md). Create protected environment `android-release`, restrict it to that branch, and require approval where supported. Configure environment secrets (not broad repository secrets): `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`, `ANDROID_TRANSPORT_PRIVATE_KEY`. Set environment variable `ANDROID_RELEASE_CERT_SHA256` to the authorized production signing certificate SHA-256, 64 hexadecimal characters. Preserve the production signing key across updates; do not generate, rotate or disclose it without authorization.

## Encrypted internal handoff
The transport key is distinct from the Android signing key. Generate it once on a trusted host, outside the repository, after authorization. This creates no APK and performs no Android compilation. Choose a private directory with restrictive permissions. Example (POSIX shell):

```sh
umask 077
mkdir -m 700 "$HOME/android-release-transport"
openssl req -x509 -newkey rsa:3072 -nodes -sha256 -days 365 \
  -subj '/CN=Android CI transport only' \
  -keyout "$HOME/android-release-transport/transport-key.pem" \
  -out "$HOME/android-release-transport/transport-cert.pem"
```

Commit only the public `transport-cert.pem` at `.github/release-tools/transport-cert.pem`. Store the complete private PEM in the protected environment secret `ANDROID_TRANSPORT_PRIVATE_KEY` through an authorized secure channel. Back up and rotate the transport pair separately from the APK signing key before expiry. Never upload the private PEM. Keep the certificate and private key matched. Do not reuse this pair for another purpose.

The build job checks the expected commit and public certificate before dependency installation. It runs release unit tests, lint, assembly and resolved runtime inventory in one invocation, with no signing secrets. It encrypts the sole unsigned release intermediate using OpenSSL CMS AES-256-GCM, uploads `release-transfer.cms` for one day, and passes the SHA-256 of the plaintext and immutable artifact ID. The fresh signing job downloads that artifact by ID, decrypts and checks SHA-256 before signing, and runs no Gradle tasks. The signing runner selects compatible preinstalled Java 17 or uses pinned setup-java as fallback; it installs only missing pinned Build Tools and cleans its intermediate directories after upload. The signing runner checks the APK's manifest, signer, ZIP/ELF, alignment and hash. Only `app-release.apk` is delivered. The internal encrypted transfer is not a distributable Android package. It remains available only until successful final upload and cleanup, or its one-day expiry when signing fails. A third lightweight job, with Actions write permission but no signing environment or secrets, uses immutable artifact IDs from the current run, verifies final artifact presence, deletes only the encrypted transfer and checks that the final artifact is the sole remaining artifact. Final retention follows repository settings (retention-days: 0). If cleanup fails, report the incomplete workflow and retry only that job after review; do not rebuild or sign again. Do not deliver or upload raw unsigned APKs.

Separate fresh GitHub-hosted runners reduce exposure but do not make malicious trusted workflows safe. Review source, action pins, toolchain, transport public key and signer. The signing job must not use build caches or execute artifact content. Repository/organization-level secrets are not a substitute for protected environment secrets. Treat SDK tools and artifact parsers as trusted dependencies. Protect workflow edits and environment configuration.

## Dispatch
Run static preflight and CI planning via `scripts/controller.py` from the installed skill. With authorization, dispatch the standard workflow on the reviewed default branch and supply `expected_commit` equal to its full 40-character SHA. The CLI controller supplies this input. Manual UI dispatch is possible but bypasses local claims and budget checks; use the same controls manually. Never retry an uncertain dispatch. The build timeout is 40 minutes, sign timeout 15 minutes, and cleanup timeout 3 minutes. These are ceilings, not measured consumption. A signing-only transient failure may be eligible for GitHub's authorized failed-job rerun while the encrypted transfer remains valid; verify original commit, artifacts, budget, current run state and failure cause first. Never rebuild merely for publication.

The starter pins are reviewed in references/starter-toolchain.json; the v9 security-maintenance candidate uses JDK 17, Gradle 9.9.3, API 36 and build-tools 36.0.0. When a committed wrapper is present, its JAR and distribution checksum/properties are validated before invocation. No wrapper binary is bundled. The task graph guard is a defense in depth, not a sandbox. Configuration cache stays disabled for this guard. The runtime inventory covers `:app:releaseRuntimeClasspath`, not every plugin, test, local file or native component. Review missing coverage.

No automatic publication or GitHub prerelease is configured. Additional profiling is opt-in (profile_build=true); FCM is not required. Copy successful evidence and promote the verified APK to a stable approved release without recompiling; follow [distribution](distribution.md). Refer to [operational control](operational-v4.md) and [CI economy](ci-economy.md).

References:
- https://docs.github.com/en/actions/reference/security/secure-use
- https://docs.github.com/en/actions/tutorials/store-and-share-data
- https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs
- https://docs.gradle.org/current/userguide/gradle_wrapper.html
- https://developer.android.com/tools/apksigner
- https://developer.android.com/tools/zipalign
