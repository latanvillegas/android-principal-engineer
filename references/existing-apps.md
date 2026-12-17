# Existing Android applications
## Discovery and baseline
Identify Git status, default branch, modules, build system, actual variant and application ID, language, architecture, SDK/NDK versions, dependencies, persistence and migration history. Read project conventions and existing ADRs. Do not run Gradle merely to discover the project locally. Do not overwrite dirty files, rebase shared branches, discard work, or synchronize upstream without a reason and authority. Preserve existing Git history and fork patches. Use the existing `github-fork-principal-engineer` skill for fork-specific workflows if installed; this skill's release-only and language contracts take precedence when stricter.

Record current package ID, versionCode/versionName, expected signing certificate, storage schema, supported APIs/ABIs, features and known bugs. Obtain the previous signed APK and CI evidence where authorized. A previous APK can provide identity/size evidence, but not proof of current behavior. Capture an inventory into a directory outside the source tree:

```sh
python scripts/audit.py inventory /path/to/repo --output /path/to/reports/before.json
```

## Toolchain and workflow compatibility
Use [existing project compatibility](compatibility-patch.md) and `python3 scripts/engine.py detect ROOT --details` before choosing a build configuration. Starter pins are not mandatory for existing apps. Keep the actual compatible toolchain, distinguish Java source target from CI JDK, and review existing workflow policy conflicts before dispatch. Do not downgrade or replace the architecture simply to match a starter.

## Change strategy
Choose the smallest vertical improvement: defect, feature, UI refresh, dependency migration, architecture refactor or performance fix. Keep upgrades independent from unrelated features. Preserve API compatibility and permissions, especially FileProvider authorities, deep links, background work and account state. When changing persistence, provide tested migrations and avoid destructive fallback. Keep the app ID and authorized signing identity unchanged for an in-place upgrade. If the signing identity is unavailable, do not promise install-over compatibility; stop and report alternatives. Increase versionCode for a distributed upgrade as required, retaining the existing version policy.

## Validation
After changes, capture a new inventory and compare it with the baseline using `audit.py compare`. Review changes outside the intended scope. Run relevant release tests, lint, APK generation and signing when required in the compatible authorized build environment (LOCAL, GITHUB ACTIONS or named OTHER CI/CLOUD). Use the existing trusted module/flavor tasks and signer. Adapt a CI workflow only when CI is the chosen route; do not overwrite working workflows or assume build output names. For code-only work use relevant static/non-build checks and report remaining build verification. Inspect the final merged manifest and verify the certificate, version, APK hash and release provenance. Test an upgrade from an authorized previous release with dummy data in an approved CI/device environment when possible; preserve data and verify migrations. Report missing tests explicitly. Do not use an unsigned, debug, split or AAB artifact as a fallback.

## Documentation and credits
Apply [application documentation and attribution policy](../policies/app-documentation.md). Preserve original authors, contributor records, fork provenance, license notices and existing About/Credits UI. Improve README and public documentation without rebuilding. Integrate missing in-app credits into the existing UI only within authorized binary changes; defer them to the next authorized release when the task is documentation-only. Do not claim an APK was modified by a README edit.

For a development APK from existing source, use Release Preview by default. Inspect the existing module, flavors, application IDs, signing and providers. Reuse a compatible test-signed release variant or adapt the existing build with a preview-only application ID suffix so it can coexist with production. Preserve existing production identifiers, signing and mandatory checks. Check integrations bound to the package name or certificate. If only an APK is available, obtain the matching source project before rebuilding.

Before dispatching a dev Release Preview for new or resumed apps, follow the ephemeral preview signing and reuse procedure in the skill’s docs/branch-fast-build.md. Use the installed skill’s scripts/reuse_preview.py for compatible workflows. Deliver a verified match, wait for an active matching run, or build on a confirmed miss. Never retain the temporary Preview key or use production signing credentials.
