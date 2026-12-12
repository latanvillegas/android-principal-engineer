---
name: android-testing
description: "Debug Android failures, review code diffs and technical debt, create focused tests, perform QA, regression and acceptance verification, and evaluate evidence."
metadata:
  version: "10.1.0"
  language: "en"
  user-facing-language: "es"
---
# Android Testing

Debug Android failures, review code diffs and technical debt, create focused tests, perform QA, regression and acceptance verification, and evaluate evidence.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Start immediately with PRODUCTION by default; honor explicit FAST/STANDARD/PRODUCTION/ENTERPRISE choices and inherit them on handoffs. Resolve a compatible authorized build environment only when compilation or Gradle checks are required. Do not block non-build work on selectors. Use previously authorized alternatives only within explicit constraints. No automatic build outside the requested scope, unauthorized publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Reproduce the failure or define behavioral acceptance criteria. Inspect actual diffs, logs and project tests; prioritize root causes, security and correctness.
2. Add or run proportionate unit, integration and static checks in the selected environment. Never suppress required failing tests or count unexecuted checks as passed.
3. Review duplication, unnecessary dependencies, concurrency, compatibility, test quality and regressions. Preserve existing behavior and required controls; document debt with impact and a concrete next action.
4. Separate fixtures, static evidence, real integrations and actual device evidence. Device tests require explicit request and an already available authorized device. If an Android build is necessary, coordinate build-release. For color changes test encodings, qualifiers, aliases, alpha/contrast, icon layers, malformed resources and stable/preview/unknown policy as applicable. Follow `references/color-intelligence.md`; independently verify APK/runtime behavior before claiming it.

For changed surface behavior, apply `references/surface-rendering-intelligence.md`; test minor SDK boundaries, fallback and lifecycle transitions, contrast and performance evidence as applicable; separate fixture results from runtime.

For changed design behavior use `references/creative-design-intelligence.md`; review selected paint evidence, contrast, adaptive layout, hierarchy, existing identity and runtime limitations proportionately. Do not claim creativity or accessibility from static metrics.

Use `references/creative-project-integration.md` for relevant fresh project design: materialize an authored palette, launcher and layout via the existing generator; preserve existing applications and verify actual resource use. A generic scaffold is not a completed visual design.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones as needed. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/qa-engineer.md`. These are instruction profiles, not running agents.

References: `references/quality.md`, `references/quality-v5.md`, `references/engineering-loop.md`, `references/principal-refinement.md`, `references/verification-policy.md`, `references/compatibility-patch.md`, `references/color-intelligence.md`.

Tools: `scripts/audit.py`, `scripts/quality_engine.py`, `scripts/engine.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
