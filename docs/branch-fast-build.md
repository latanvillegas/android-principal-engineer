# Fast branch APK builds (GitHub Actions)

Main and the default branch keep the full existing ordinary/protected release workflows: release tests, lint, production signing and provenance. Use dev by default; create it from the exact reviewed main commit if missing. No other branch unless requested. A manually requested dev compilation (or explicitly selected eligible development branch) uses BRANCH_FAST unless stricter checks are requested. Follow [DEV_FIRST](../policies/git-branch-policy.md); never promote automatically.

Use Release Preview by default for an authorized development APK build. Select Debug only on explicit request.

For Release, assemble the actual non-debuggable release variant with -PapeArtifact=release and -PapeBranchFast=true. For explicit Debug, assemble the actual debug variant with the same branch-only flag. In the starter, this flag adds the .preview application ID suffix to Release, keeps R8 and resource shrinking enabled, skips release lint, and selects the development signing key. Without the flag, the original production Gradle configuration remains unchanged. Every Release Preview final APK must be signed with a new ephemeral key; the Gradle test-signed input is not the final preview. Debug is explicitly selected and test-signed. Neither is a production release.

One Gradle invocation, build cache and parallel execution; no clean, automated tests, lint, dependency inventory, security audit, CMS handoff or production signing. Use actual compatible tasks in maintained projects; preserve their mandatory controls. No measured speedup claimed.

Once the workflow exists on the application's default branch and target branch (report missing default-branch workflow as a prerequisite; never modify main automatically), select Actions → Android branch test APK → Run workflow, choose the branch and format. Authorized CLI examples (after authorization):

```sh
gh workflow run android-branch-test.yml --ref dev -f format=release
gh workflow run android-branch-test.yml --ref dev -f format=debug
```

Execute only the selected command. Download app-branch-test-apk containing exactly app-release.apk or app-debug.apk. Record the source commit, selected variant and outcome. Manual device tests are pending, not passed. No automatic installation, emulator, promotion, GitHub prerelease or publication. FCM is not part of the build. The workflow excludes main, tags and non-dev default branches, uses read-only permissions for compilation and signing; only the scoped cleanup job has Actions write permission. The isolated sign-preview job generates credentials locally, never using production or persistent Preview secrets. Restrict production secrets to a protected default-branch environment; never expose production secrets to branch workflows. Do not use privileged self-hosted runners for untrusted code.

The Debug test signer may differ between hosted runners; the Release Preview signer changes on every new signing run. Do not install over a production app or automatically uninstall or clear data. Use a separate test device/profile or explicitly authorized test identity when necessary. A production release request must follow the full production route; alternative formats retain their separate policies.

The skill repository's own CI validates these templates, including real native and Compose assembly of both test variants, separately from the user's fast branch workflow.

## Default build intelligence
Apply ../policies/build-intelligence.md: Reuse matching build evidence and normal CI logs by default. Additional Gradle profiling and Build Scan are on demand only; opt in to local profiling or explicitly authorized public scans for the same necessary build, never automatically from stored consent. No rebuild merely for diagnostics. Preserve one APK, selected variant, no extra builds and no production signing data.

### Ephemeral Release Preview on development branches

Every authorized new Release Preview on dev or an explicitly selected eligible feature branch uses a unique temporary RSA 3072 PKCS12 key and cryptographically random password. No persistent Preview secrets, environment, backup or certificate variable are prerequisites. Never read production credentials. Generate the key in private runner/OS temporary storage outside the checkout and caches, verify the independently exported certificate SHA-256 against the signed APK, verify manifest identity/version, APK SHA-256, ZIP and applicable ELF alignment, then delete the key. Never upload private material. Hard termination cannot guarantee physical erasure.

The separate signing runner verifies and uploads only the final APK; the scoped cleanup job deletes only this run's intermediate artifact. On failure, the intermediate expires after one day. For LOCAL, run `bash build_branch_apk.sh release` from the generated project with the trusted SDK and tools; final verified output is `dist-preview/app-release.apk` (new output required). For named OTHER CI/CLOUD use the same trusted signing helper and equivalent isolation; explicitly run `python3 .github/release-tools/preview_apk.py INPUT OUTPUT SDK APP_ID.preview` after the single authorized Gradle assembly. Never use the production builder or its persistent key for Preview.

The same .preview package can coexist with production. New signing identities normally require uninstalling the old Preview and may lose its local data; never uninstall or clear data without authorization. The production package, certificate, alias and keystore are unchanged. Test certificate-bound features and migrations separately where needed. Existing historical credentials are not deleted automatically.

### Reuse before dispatch

For new and resumed projects using the shared workflow, first confirm the reviewed clean commit, workflow and pinned build inputs still match the requested configuration. If external inputs changed or a fresh build or diagnostic was requested, compile as requested. Otherwise, for an ephemeral development Release Preview run the following from the installed skill, with an authenticated read-only GitHub CLI and Android SDK Build Tools 36.0.0 available:

```sh
python3 scripts/reuse_preview.py OWNER/APP COMMIT_SHA com.example.app.preview "$ANDROID_HOME" /existing/output/directory/app-release.apk --branch dev
```

The tool checks the exact reviewed commit/branch, successful signing and cleanup jobs for the run attempt, authenticated signing-job evidence (certificate and APK digest), and the GitHub artifact digest independently of the downloaded APK. Missing or ambiguous evidence fails closed; do not infer trust from the APK itself. REUSED delivers the verified APK locally. WAIT means follow the existing run and repeat the lookup after it finishes. BUILD_CANDIDATE permits the already authorized build. A verification or API error requires investigation before dispatch. Use the actual preview ID, task, toolchain and signing configuration in maintained apps. A fresh compilation may require reinstalling the Preview; preserve user data and obtain consent before uninstalling.
