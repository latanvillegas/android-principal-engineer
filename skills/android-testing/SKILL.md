---
name: android-testing
description: "Debug Android failures, review code diffs and technical debt, create focused tests, perform QA, regression and acceptance verification, and evaluate evidence."
metadata:
  version: "7.0.0-draft"
  language: "en"
  user-facing-language: "es"
---
# Android Testing

Debug Android failures, review code diffs and technical debt, create focused tests, perform QA, regression and acceptance verification, and evaluate evidence.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Obtain both explicit conversation selections (FAST/STANDARD/PRODUCTION/ENTERPRISE and LOCAL/GITHUB ACTIONS/named OTHER CI/CLOUD) only if not already valid. Never infer them or repeat valid choices. Keep the same selections on all handoffs. If unavailable or conflicting, stop and resolve per policy. No automatic build, environment change, publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Reproduce the failure or define behavioral acceptance criteria. Inspect actual diffs, logs and project tests; prioritize root causes, security and correctness.
2. Add or run proportionate unit, integration and static checks in the selected environment. Never suppress required failing tests or count unexecuted checks as passed.
3. Review duplication, unnecessary dependencies, concurrency, compatibility, test quality and regressions. Preserve existing behavior and required controls; document debt with impact and a concrete next action.
4. Separate fixtures, static evidence, real integrations and actual device evidence. Device tests require explicit request and an already available authorized device. If an Android build is necessary, coordinate build-release.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones after the entry gate. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/qa-engineer.md`. These are instruction profiles, not running agents.

References: `references/quality.md`, `references/quality-v5.md`, `references/engineering-loop.md`, `references/principal-refinement.md`, `references/verification-policy.md`, `references/compatibility-patch.md`.

Tools: `scripts/audit.py`, `scripts/quality_engine.py`, `scripts/engine.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
