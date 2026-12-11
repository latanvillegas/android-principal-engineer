# Fast branch APK builds (GitHub Actions)

Main and the default branch keep the full existing ordinary/protected release workflows: release tests, lint, production signing and provenance. Use dev by default; create it from the exact reviewed main commit if missing. No other branch unless requested. A manually requested dev compilation (or explicitly selected eligible development branch) uses BRANCH_FAST unless stricter checks are requested. Follow [DEV_FIRST](../policies/git-branch-policy.md); never promote automatically.

Use Release Preview by default for an authorized development APK build. Select Debug only on explicit request.

For Release, assemble the actual non-debuggable release variant with -PapeArtifact=release and -PapeBranchFast=true. For explicit Debug, assemble the actual debug variant with the same branch-only flag. In the starter, this flag adds the .preview application ID suffix to Release, keeps R8 and resource shrinking enabled, skips release lint, and selects the development signing key. Without the flag, the original production Gradle configuration remains unchanged. The dev Release Preview final APK must be signed by the dedicated preview key in the protected signing job; the Gradle test-signed input is not the final preview. Debug is explicitly selected and test-signed. Neither is a production release.

One Gradle invocation, build cache and parallel execution; no clean, automated tests, lint, dependency inventory, security audit, CMS handoff or production signing. Use actual compatible tasks in maintained projects; preserve their mandatory controls. No measured speedup claimed.

Once the workflow exists on the application's default branch and target branch (report missing default-branch workflow as a prerequisite; never modify main automatically), select Actions → Android branch test APK → Run workflow, choose the branch and format. Authorized CLI examples (after authorization):

```sh
gh workflow run android-branch-test.yml --ref dev -f format=release
gh workflow run android-branch-test.yml --ref dev -f format=debug
```

Execute only the selected command. Download app-branch-test-apk containing exactly app-release.apk or app-debug.apk. Record the source commit, selected variant and outcome. Manual device tests are pending, not passed. No automatic installation, emulator, promotion, GitHub prerelease or publication. FCM is not part of the build. The workflow excludes main, tags and non-dev default branches, uses read-only permissions for compilation and signing; only the scoped cleanup job has Actions write permission. The isolated preview-signing job uses dedicated preview credentials, never production secrets. Restrict production secrets to a protected default-branch environment; never expose production secrets to branch workflows. Do not use privileged self-hosted runners for untrusted code.

The Debug test signer may differ between hosted runners; the Release Preview signer must remain persistent. Do not install over a production app or automatically uninstall or clear data. Use a separate test device/profile or explicitly authorized test identity when necessary. A production release request must follow the full production route; alternative formats retain their separate policies.

The skill repository's own CI validates these templates, including real native and Compose assembly of both test variants, separately from the user's fast branch workflow.

## Default build intelligence
Apply ../policies/build-intelligence.md: Reuse matching build evidence and normal CI logs by default. Additional Gradle profiling and Build Scan are on demand only; opt in to local profiling or explicitly authorized public scans for the same necessary build, never automatically from stored consent. No rebuild merely for diagnostics. Preserve one APK, selected variant, no extra builds and no production signing data.

### Stable Release Preview on dev

Set up each application once. Generate a dedicated PKCS12 key with alias `preview`, a distinct certificate subject, and the same strong password for the store and key. For example, run `keytool -genkeypair -storetype PKCS12 -keystore preview.p12 -alias preview -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=App Preview"` outside the checkout and enter the password interactively. Back up the key and password privately. Use the certificate SHA-256 from `keytool -list -v -keystore preview.p12 -alias preview` without colons.

Create the GitHub environment `preview-signing`, restrict its deployment branches to trusted `dev`, protect changes to that branch and review workflow changes. Store the base64-encoded keystore in environment secret `PREVIEW_KEYSTORE_BASE64` and its password in `PREVIEW_KEYSTORE_PASSWORD`. Set the **repository variable** `PREVIEW_CERT_SHA256` to the 64 hexadecimal digits after the environment is ready. Never use the production key. Gradle runs without signing secrets. A separate hosted runner signs the dev Release Preview and checks its certificate before uploading the final artifact. The intermediate signing input expires after one day. Without a valid repository fingerprint the dev Release Preview workflow fails before Gradle; there is no temporary-signer fallback. Missing environment credentials block signing. The final APK is verified for certificate, package identity and alignment. After successful final upload, a separate scoped cleanup job removes only the current signing input by its immutable artifact ID; on signing failure the input expires after one day. Updating an installed preview requires its original signer and a compatible version code.

### Reuse before dispatch

For new and resumed projects using the shared workflow, first confirm the reviewed clean commit, workflow and pinned build inputs still match the requested configuration. If external inputs changed or a fresh build or diagnostic was requested, compile as requested. Otherwise, for a stable dev Release Preview run the following from the installed skill, with an authenticated read-only GitHub CLI and Android SDK Build Tools 36.0.0 available:

```sh
python3 scripts/reuse_preview.py OWNER/APP COMMIT_SHA PREVIEW_CERT_SHA256 com.example.app.preview "$ANDROID_HOME" /existing/output/directory/app-release.apk
```

Supply the trusted certificate fingerprint independently of the downloaded artifact. REUSED delivers the verified APK locally. WAIT means follow the existing run and repeat the lookup after it finishes. BUILD_CANDIDATE permits the already authorized build. A verification or API error requires investigation before dispatch. Use the actual preview ID, task, toolchain and signing configuration in maintained apps. A prior ephemeral signer may require a one-time reinstall with the new identity; preserve user data and obtain consent before uninstalling.
