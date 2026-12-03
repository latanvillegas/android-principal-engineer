---
name: android-cross-platform
description: "Maintain Android targets of Flutter, React Native, Capacitor and existing cross-platform stacks, JNI, NDK, C/C++ and native ABI or ELF compatibility."
metadata:
  version: "7.0.0-draft"
  language: "en"
  user-facing-language: "es"
---
# Android Cross Platform

Maintain Android targets of Flutter, React Native, Capacitor and existing cross-platform stacks, JNI, NDK, C/C++ and native ABI or ELF compatibility.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Obtain both explicit conversation selections (FAST/STANDARD/PRODUCTION/ENTERPRISE and LOCAL/GITHUB ACTIONS/named OTHER CI/CLOUD) only if not already valid. Never infer them or repeat valid choices. Keep the same selections on all handoffs. If unavailable or conflicting, stop and resolve per policy. No automatic build, environment change, publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Detect the actual framework, pinned SDK, lockfiles, Gradle integration and native dependencies; preserve existing stack and shared APIs.
2. Apply the relevant role guidance, including restrictions on Flutter scaffolding/local build, React Native release tasks, JNI ownership, ABI, ELF alignment and memory safety. If a role conflicts with the selected environment or required policy, report the conflict rather than bypassing it.
3. Implement the requested compatible change, verify real dependency and native compatibility, and separate static ABI evidence from device behavior.
4. Coordinate build-release for required authorized Android release work and testing for regressions. Do not substitute a debug APK or Metro build.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones after the entry gate. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/cross-platform-engineer.md`, `agents/flutter-engineer.md`, `agents/react-native-engineer.md`, `agents/native-systems-engineer.md`. These are instruction profiles, not running agents.

References: `references/cross-platform-v4.md`, `references/compatibility-patch.md`, `references/advanced-engineering.md`, `references/stable-toolchain.md`, `references/security.md`.

Tools: `scripts/engine.py`, `scripts/dependency_graph.py`, `scripts/audit.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
