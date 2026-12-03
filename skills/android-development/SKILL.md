---
name: android-development
description: "Implement and repair native Android applications in Kotlin or Java, Jetpack Compose or XML, lifecycle, Android SDK, compatibility, project scaffolding and modernization."
metadata:
  version: "7.0.0-draft"
  language: "en"
  user-facing-language: "es"
---
# Android Development

Implement and repair native Android applications in Kotlin or Java, Jetpack Compose or XML, lifecycle, Android SDK, compatibility, project scaffolding and modernization.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Obtain both explicit conversation selections (FAST/STANDARD/PRODUCTION/ENTERPRISE and LOCAL/GITHUB ACTIONS/named OTHER CI/CLOUD) only if not already valid. Never infer them or repeat valid choices. Keep the same selections on all handoffs. If unavailable or conflicting, stop and resolve per policy. No automatic build, environment change, publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Detect the existing stack, module/flavor configuration, SDK and language versions. Preserve compatible tooling and user changes. For a genuinely new project use the reviewed native/Compose generator and replace its sample behavior.
2. Implement actual functionality with lifecycle-aware state, correct threading, error states, localization and backward compatibility. Preserve XML screens unless migration is justified.
3. Review dependencies and Android compatibility, including relevant API levels and native ABI requirements. Do not invent APIs or compile in a different environment.
4. Run focused available checks and route testing for changed behavior; route build-release when compilation is required.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones after the entry gate. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/android-engineer.md`, `agents/android-compatibility-engineer.md`, `agents/compose-engineer.md`, `agents/kotlin-java-expert.md`. These are instruction profiles, not running agents.

References: `references/existing-apps.md`, `references/compatibility-patch.md`, `references/stable-toolchain.md`, `references/architecture.md`, `references/ui-data.md`, `references/advanced-engineering.md`.

Tools: `scripts/engine.py`, `scripts/create_project.py`, `scripts/dependency_graph.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
