# Fast branch APK builds (GitHub Actions)

Main and the default branch keep the full existing ordinary/protected release workflows: release tests, lint, production signing and provenance. Use dev by default; create it from the exact reviewed main commit if missing. No other branch unless requested. A manually requested dev compilation (or explicitly selected eligible development branch) uses BRANCH_FAST unless stricter checks are requested. Follow [DEV_FIRST](../policies/git-branch-policy.md); never promote automatically.

Before each branch build, ask in Spanish: **¿Qué APK quieres compilar en esta rama: Release (predeterminada) o Debug?** Wait for the answer; an explicit variant already supplied for that same build counts as the answer. Recommend Release, never assume Debug, never build both or fall back automatically. The GitHub Actions Run workflow dialog also offers a required format choice, default release.

For Release, assemble the actual non-debuggable release variant with -PapeArtifact=release and -PapeBranchFast=true. For explicit Debug, assemble the actual debug variant with the same branch-only flag. In the starter, this flag disables release minification/resource shrinking and release lint, and sets the release signing configuration to the standard development key. Without the flag, the original production Gradle configuration remains unchanged. Both variants are installable test-signed APKs; a release variant is not equivalent to a production-signed release.

One Gradle invocation, build cache and parallel execution; no clean, automated tests, lint, dependency inventory, security audit, CMS handoff or production signing. Use actual compatible tasks in maintained projects; preserve their mandatory controls. No measured speedup claimed.

Once the workflow exists on the application's default branch and target branch (report missing default-branch workflow as a prerequisite; never modify main automatically), select Actions → Android branch test APK → Run workflow, choose the branch and format. Authorized CLI examples (after the user's choice):

```sh
gh workflow run android-branch-test.yml --ref dev -f format=release
gh workflow run android-branch-test.yml --ref dev -f format=debug
```

Execute only the selected command. Download app-branch-test-apk containing exactly app-release.apk or app-debug.apk. Record the source commit, selected variant and outcome. Manual device tests are pending, not passed. No automatic installation, emulator, promotion or publication. The workflow excludes main, tags and non-dev default branches, uses read-only token permissions and no production secrets or signing environment. Restrict production secrets to a protected default-branch environment; never expose production secrets to branch workflows. Do not use privileged self-hosted runners for untrusted code.

The test signer may differ between hosted runners. Do not install over a production app or automatically uninstall or clear data. Use a separate test device/profile or explicitly authorized test identity when necessary. A production release request must follow the full production route; alternative formats retain their separate policies.

The skill repository's own CI validates these templates, including real native and Compose assembly of both test variants, separately from the user's fast branch workflow.

## Default build intelligence
Apply ../policies/build-intelligence.md: Apply build intelligence by default for new and resumed projects. Reuse matching existing evidence; prefer Build Scan for eligible authorized branch builds (stored project consent or per-run consent, with explicit opt-out). Otherwise profile the necessary existing Gradle invocation locally without external publication. No rebuild merely for diagnostics. Preserve one APK, selected variant, no extra builds and no production signing data.
