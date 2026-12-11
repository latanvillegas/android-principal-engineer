---
name: android-cross-platform
description: "Maintain Android targets of Flutter, React Native, Capacitor and existing cross-platform stacks, JNI, NDK, C/C++ and native ABI or ELF compatibility."
metadata:
  version: "10.0.0"
  language: "en"
  user-facing-language: "es"
---
# Android Cross Platform

Maintain Android targets of Flutter, React Native, Capacitor and existing cross-platform stacks, JNI, NDK, C/C++ and native ABI or ELF compatibility.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Start immediately with PRODUCTION by default; honor explicit FAST/STANDARD/PRODUCTION/ENTERPRISE choices and inherit them on handoffs. Resolve a compatible authorized build environment only when compilation or Gradle checks are required. Do not block non-build work on selectors. Use previously authorized alternatives only within explicit constraints. No automatic build outside the requested scope, unauthorized publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Detect the actual framework, pinned SDK, lockfiles, Gradle integration and native dependencies; preserve existing stack and shared APIs.
2. Apply the relevant role guidance, including restrictions on Flutter scaffolding/local build, React Native release tasks, JNI ownership, ABI, ELF alignment and memory safety. If a role conflicts with the selected environment or required policy, report the conflict rather than bypassing it.
3. Implement the requested compatible change, verify real dependency and native compatibility, and separate static ABI evidence from device behavior.
4. Coordinate build-release for required authorized Android release work and testing for regressions. Do not substitute a debug APK or Metro build.

For relevant design work use `references/creative-design-intelligence.md`; respect actual framework and platform conventions, verify compatible current design packages and preserve existing authorized style.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones as needed. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/cross-platform-engineer.md`, `agents/flutter-engineer.md`, `agents/react-native-engineer.md`, `agents/native-systems-engineer.md`. These are instruction profiles, not running agents.

References: `references/cross-platform-v4.md`, `references/compatibility-patch.md`, `references/advanced-engineering.md`, `references/stable-toolchain.md`, `references/security.md`.

Tools: `scripts/engine.py`, `scripts/dependency_graph.py`, `scripts/audit.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
