# Enterprise release in any explicitly selected environment

ENTERPRISE is a security and evidence profile, not a CI provider. LOCAL, GITHUB ACTIONS and named OTHER CI/CLOUD are supported. Do not automatically change the user's environment. The protected GitHub Actions workflow and SQLite dispatch controller remain GitHub-specific implementations, not prerequisites for local or other CI.

## Mandatory controls on every route

Review the exact source commit/tree and clean checkout, stable pinned toolchain and dependencies, required tests and lint, runtime dependency inventory, applicable security and supply-chain reviews, authorization and bounded execution. Retain evidence of source identity, tool versions, task results, build and signing identities, transfer digest, artifact hash, manifest, signer, alignment, and version. Reuse verified artifacts and retain sign-only recovery when possible. Never claim evidence not obtained.

Compile with no production or transport-private signing credentials accessible to the build identity. Use a separate trusted signer identity and isolated workspace (separate OS account/VM or protected independent runner; separate steps in one ordinary runner do not constitute isolation). Use an approved secret store and existing persistent signing identity. Transfer only reviewed unsigned APK bytes, authenticated CMS and independently authenticated digest. Never run project Gradle or execute payload code on the signing host. If required separation or actual permissions are unavailable, report that concrete blocker; do not switch provider or downgrade silently. No new paid resources, uploads or publication without applicable authorization.

## Routes
- LOCAL: run the release build on the selected trusted local build identity and sign under a separately protected local identity or isolated local VM; no GitHub workflow or dispatch controller is required.
- GITHUB ACTIONS: use the existing protected two-runner android-release.yml, CMS, exact-commit controller and runner-minute budget according to github-actions.md and operational-v4.md.
- OTHER CI/CLOUD: use the named authorized provider's isolated build and signing workers, protected credentials, artifact handoff, authenticated provenance and concurrency/budget controls. Existing trusted pipelines may be adapted; the skill does not bundle workflows for every provider.

## Portable starter procedure (LOCAL or OTHER CI/CLOUD)

Use a clean reviewed generated project, a verified pinned wrapper or installed pinned Gradle, and the documented SDK. On the build identity, set APE_RELEASE_INVENTORY to a fresh absolute file path in a protected evidence directory outside the checkout. Do not expose production secrets or the transport private key. Run once:

```sh
gradle --no-daemon --no-configuration-cache --build-cache -PapeArtifact=release --init-script .github/release-tools/release-only.init.gradle --init-script .github/release-tools/release-inventory.init.gradle :app:releaseDependencyInventory :app:testReleaseUnitTest :app:lintRelease :app:assembleRelease
python3 .github/release-tools/transfer.py encrypt app/build/outputs/apk/release/app-release-unsigned.apk "$TRANSPORT_CERT" "$CMS_FILE" --portable
```

Use the actual verified wrapper command instead of installed Gradle where applicable. Record the printed SHA-256 via an authenticated independent evidence channel and transfer the CMS to the isolated signer; the public certificate must be independently trusted. The signer uses a trusted copy of release tools, not executable code from the build payload. Configure TRANSPORT_PRIVATE_KEY securely only on the signer (PEM contents), plus the documented production signing inputs. With a fresh private unsigned directory and output directory, execute:

```sh
python3 .github/release-tools/transfer.py decrypt "$CMS_FILE" "$TRANSPORT_CERT" "$UNSIGNED_DIR/app-release-unsigned.apk" --sha256 "$EXPECTED_SHA256" --portable
python3 .github/release-tools/release_apk.py --input-dir "$UNSIGNED_DIR" --output-dir "$OUTPUT_DIR" --sdk "$ANDROID_HOME" --application-id "$APP_ID" --build-tools 36.0.0 --local
```

Here --local explicitly permits the trusted non-GitHub signing execution, including another CI signer; it is not proof of isolation. Supply the actual installed stable compatible SDK/build-tools for existing projects. Verify expected signer and exact source/artifact linkage independently; deliver only app-release.apk. Securely clean temporary secret material. Preserve evidence outside the project. Record provider-specific job IDs where available. Use applicable project policy and portable equivalent controls, never fabricate GitHub IDs or set fake GitHub environment variables.

The protected release path remains APK-only. Explicit alternate formats require a separately reviewed compatible path under the same enterprise controls; do not generate any automatically. The portable scripts support APK transfer/signing, not a turnkey multi-provider orchestrator. No claim of real Android compilation or isolation is made by Python tests.

The repository's manual-only Portable release validation workflow exercises the portable path with separate Linux UIDs, isolated homes, no CI environment in build/sign commands, real inventory, CMS transfer and disposable keys. It never provisions or runs an emulator. This is a smoke test of the portable procedure, not production isolation certification; check actual job results. The protected GitHub release environment and external CI remain independently authorized requirements.
