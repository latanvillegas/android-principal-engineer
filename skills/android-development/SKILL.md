---
name: android-development
description: "Implement and repair native Android applications in Kotlin or Java, Jetpack Compose or XML, lifecycle, Android SDK, compatibility, project scaffolding and modernization."
metadata:
  version: "10.0.0"
  language: "en"
  user-facing-language: "es"
---
# Android Development

Implement and repair native Android applications in Kotlin or Java, Jetpack Compose or XML, lifecycle, Android SDK, compatibility, project scaffolding and modernization.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Start immediately with PRODUCTION by default; honor explicit FAST/STANDARD/PRODUCTION/ENTERPRISE choices and inherit them on handoffs. Resolve a compatible authorized build environment only when compilation or Gradle checks are required. Do not block non-build work on selectors. Use previously authorized alternatives only within explicit constraints. No automatic build outside the requested scope, unauthorized publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Detect the existing stack, module/flavor configuration, SDK and language versions. Preserve compatible tooling and user changes. For a genuinely new project use the reviewed native/Compose generator and replace its sample behavior.
2. Implement actual functionality with lifecycle-aware state, correct threading, error states, localization and backward compatibility. Preserve XML screens unless migration is justified.
3. Review dependencies and Android compatibility, including relevant API levels and native ABI requirements. Do not invent APIs or compile in a different environment. For color changes in new or resumed apps, use `references/color-intelligence.md` and the shared quality CLI to identify literals, aliases, attributes, selectors, gradients and icon declarations. Prefer authorized source changes and preserve unrelated resources. Route APK-only intake through security.
4. Run focused available checks and route testing for changed behavior; route build-release when compilation is required.

For requested surface effects, apply `references/surface-rendering-intelligence.md`; distinguish content blur, window blur and true backdrop sampling, verify minor SDK guards and implement runtime fallback/lifecycle cleanup.

For new or authorized UI changes use `references/creative-design-intelligence.md`; implement the actual product-specific design, adaptive layouts and semantic colors with compatible primitives. Preserve unrelated visuals.

Use `references/creative-project-integration.md` for relevant fresh project design: materialize an authored palette, launcher and layout via the existing generator; preserve existing applications and verify actual resource use. A generic scaffold is not a completed visual design.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones as needed. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/android-engineer.md`, `agents/android-compatibility-engineer.md`, `agents/compose-engineer.md`, `agents/kotlin-java-expert.md`. These are instruction profiles, not running agents.

References: `references/existing-apps.md`, `references/compatibility-patch.md`, `references/stable-toolchain.md`, `references/architecture.md`, `references/ui-data.md`, `references/advanced-engineering.md`, `references/color-intelligence.md`.

Tools: `scripts/engine.py`, `scripts/create_project.py`, `scripts/dependency_graph.py`, `scripts/quality_engine.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
