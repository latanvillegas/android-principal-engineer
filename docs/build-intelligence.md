# Optional build diagnostics

For a requested branch build, first obtain the existing Release/Debug choice. The manual GitHub Actions dialog has an optional unchecked publish_build_scan box. Enable it only if explicitly authorized for that build, after reviewing captured data and Gradle terms. A scan is not an APK and must never replace the selected artifact.

Default: `gh workflow run android-branch-test.yml --ref dev -f format=release`

Only with explicit consent to external publication and terms: `gh workflow run android-branch-test.yml --ref dev -f format=release -F publish_build_scan=true`

The official pinned setup-gradle action configures public Build Scan when enabled. The build script passes --scan only for that opt-in; otherwise --no-scan. Check the actual action summary/log for a published link and disclose failures or absence. No additional APK or workflow dispatch. Never authorize on behalf of the user. The actual workflow must be present on the application's default and target branches; do not modify main automatically.

For an already authorized local compilation of a generated project, `python3 build_android.py --profile-build` profiles the selected release build using Gradle, without an external scan. For an explicitly selected branch-test variant, `bash build_branch_apk.sh release --profile` produces the local HTML report in build/reports/profile. These are real builds, not preflight commands; no extra builds solely for metrics. Reports are local, not automatically uploaded or included in dist. On GitHub Actions use existing job logs/summary for routine analysis; do not create extra retained artifacts to satisfy profiling. Existing projects may need separate review. Private Develocity is not configured or assumed; use the shared policy before any integration.
