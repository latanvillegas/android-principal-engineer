---
name: android-build-release
description: "Handle Android Gradle, JDK, SDK, local or authorized CI builds, GitHub Actions, enterprise protected signing, APK verification, artifact recovery and release engineering."
metadata:
  version: "10.1.0"
  language: "en"
  user-facing-language: "es"
---
# Android Build Release

Handle Android Gradle, JDK, SDK, local or authorized CI builds, GitHub Actions, enterprise protected signing, APK verification, artifact recovery and release engineering.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Start immediately with PRODUCTION by default; honor explicit FAST/STANDARD/PRODUCTION/ENTERPRISE choices and inherit them on handoffs. Resolve a compatible authorized build environment only when compilation or Gradle checks are required. Do not block non-build work on selectors. Use previously authorized alternatives only within explicit constraints. No automatic build outside the requested scope, unauthorized publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Default development branch
Follow `policies/git-branch-policy.md`: reuse dev or create it from reviewed main if absent; no other branch unless explicitly requested. Recommend promotion only and wait for explicit authorization.

## Branch test APK
For an authorized GitHub Actions compilation of a dev (or explicitly selected eligible development branch), follow BRANCH_FAST in the shared contract and `docs/branch-fast-build.md`: Use Release Preview by default for an authorized development APK build. Select Debug only on explicit request. Assemble one real selected variant; every new development Release Preview requires an ephemeral RSA 3072 PKCS12 signer, while explicitly requested Debug uses a test signer. Perform essential APK verification without additional automated test/lint/security gates. Main/default branch and production requests follow the full workflow below. Never use production keys for branch tests.

## Workflow
1. Verify the active explicit environment, source identity, compatible pinned toolchain, authorized credentials and artifact format. Do not change host automatically. Preserve application ID, signer and version history.
2. Reuse a matching verified artifact or build only the required variant. For ordinary builds use existing trusted commands or the generated `build_android.py`; for ENTERPRISE apply the isolated build/signing path and evidence controls for the chosen environment.
3. Verify signer, package, version, alignment, SHA-256 and provenance on the actual artifact. Default to one signed universal `app-release.apk`. Do not emit extra formats; ENTERPRISE remains APK-only.
4. For protected CI, recover signing or cleanup without redundant builds; delete only the verified current run handoff by immutable ID after final upload. Verify exactly one final artifact and report cleanup failures honestly.
5. Publication requires explicit authorization. Never provision emulators or reveal signing material.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones as needed. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/ci-cd-engineer.md`, `agents/ci-economy-engineer.md`, `agents/store-release-engineer.md`. These are instruction profiles, not running agents.

References: `references/adaptive-build.md`, `references/stable-toolchain.md`, `references/enterprise-portable.md`, `references/github-actions.md`, `references/operational-v4.md`, `references/ci-economy.md`, `references/automation-v3.md`, `references/compatibility-patch.md`, `references/distribution.md`.

Tools: `scripts/engine.py`, `scripts/controller.py`, `scripts/release_manager.py`, `scripts/check_wrapper.py`, `scripts/verify_portable_release.sh`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.

## Default build intelligence
Apply CORE/policies/build-intelligence.md: Reuse matching build evidence and normal CI logs by default. Additional Gradle profiling and Build Scan are on demand only; opt in to local profiling or explicitly authorized public scans for the same necessary build, never automatically from stored consent. No rebuild merely for diagnostics. Preserve one APK, selected variant, no extra builds and no production signing data.

## Build Security Intelligence
Apply CORE/policies/build-security-intelligence.md for new and resumed projects. Keep CI private signing files in RUNNER_TEMP, enforce known credential isolation and cleanup, and never rely on log masking or Build Scan redaction alone. Preserve signer identity and existing release/authorization policies.

Before dispatching a dev Release Preview for new or resumed apps, follow the ephemeral preview signing and reuse procedure in the skill’s docs/branch-fast-build.md. Use the installed skill’s scripts/reuse_preview.py for compatible workflows. Deliver a verified match, wait for an active matching run, or build on a confirmed miss. Never retain the temporary Preview key or use production signing credentials.
