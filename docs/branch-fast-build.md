# Fast branch APK builds (GitHub Actions)

For generated Android application repositories, main and the default branch keep the existing ordinary/protected release workflows, including release tests, lint, signing and provenance checks. A manually requested compilation on another branch uses the separate Android branch test APK workflow by default unless stricter checks are requested. It does not change the conversation profile, application identity or existing release credentials.

The template uses one actual Gradle :app:assembleDebug call with -PapeArtifact=debug, build cache and parallel execution. No clean, automated tests, lint, dependency inventory, R8 release optimization, security audit, CMS handoff or production signing step. The APK is debug-signed by normal Android tooling and intended only for manual testing. The job uses the same stable compatible SDK/JDK/Gradle pins as the starter. A warm cache can be read; no branch writes to the shared build cache are required. No measured speedup is claimed. Existing projects may use their actual module/flavor tasks and compatible toolchain instead of the starter pins.

Once the workflow is present on the application's default branch and target branch, select Actions → Android branch test APK → Run workflow → choose a non-main, non-default branch. Or, with authorized GitHub CLI:

```sh
gh workflow run android-branch-test.yml --ref feature/my-change
```

Download app-branch-test-apk from that run; it contains only app-debug.apk. Record the exact commit and result. No automatic device installation, emulator, promotion, publication or repeated build. The branch workflow is manual and refuses main, the default branch and tags. The job does not use production credentials, signing environment or write token permissions. Store production secrets in a protected release environment restricted to the reviewed default branch; never expose repository-wide production secrets to untrusted branch workflows. Do not run untrusted code on a privileged self-hosted runner. Mandatory organization/project policies still apply.

The debug signer is not a production signer and may differ between fresh hosted runs. Installing over a release or a differently signed test APK may fail; do not uninstall or clear user data automatically. Use a separate test device/profile if needed and handle any application identity changes explicitly. Tests omitted in this route remain unexecuted, not passed. Release requests continue to use the full release route; explicit alternative format requests retain their existing contract.

The skill repository's CI is separate from an application's branch build. It still validates the policy and starter implementation, including real smoke builds; it is not the end user's fast branch workflow.
