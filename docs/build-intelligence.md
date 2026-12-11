# Build intelligence on demand

Reuse matching prior logs and verified artifacts. Ordinary builds use cache and no additional profiling or public Build Scan. Inspect actual project settings before changing an existing project; never compile merely to collect metrics.

- Local branch build: `bash build_branch_apk.sh release --profile` opts in to local profiling; the ordinary command does not profile.
- Local production build: `python3 build_android.py --profile-build` opts in.
- GitHub Actions: set `profile_build=true` on the authorized build for a local report, including production. No new retained artifact or extra compilation.
- Public branch Build Scan: only after reviewing disclosure and accepting applicable terms, explicitly set `publish_build_scan=true` for the same authorized run; `disable_build_scan=true` overrides it. Stored consent alone does not activate it. Production and signing never publish public scans.

Preserve source identity, variant, signer isolation and one APK. Report actual diagnostic evidence and limitations. See [build intelligence policy](../policies/build-intelligence.md) and [build security](../policies/build-security-intelligence.md).
