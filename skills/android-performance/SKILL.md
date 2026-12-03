---
name: android-performance
description: "Measure and optimize Android startup, rendering, jank, memory, CPU, battery, concurrency, APK size and performance regressions with comparable evidence."
metadata:
  version: "7.0.0-draft"
  language: "en"
  user-facing-language: "es"
---
# Android Performance

Measure and optimize Android startup, rendering, jank, memory, CPU, battery, concurrency, APK size and performance regressions with comparable evidence.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Obtain both explicit conversation selections (FAST/STANDARD/PRODUCTION/ENTERPRISE and LOCAL/GITHUB ACTIONS/named OTHER CI/CLOUD) only if not already valid. Never infer them or repeat valid choices. Keep the same selections on all handoffs. If unavailable or conflicting, stop and resolve per policy. No automatic build, environment change, publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Define a measurable baseline, budget and representative workload. Inspect lifecycle, allocations, blocking I/O, scheduling and rendering bottlenecks before optimization.
2. Make the smallest justified change, preserve behavior and compare equivalent conditions. Avoid claiming improvements from unrelated or synthetic metrics.
3. Use offline APK size/frame data tools as relevant. Device metrics require an expressly requested, already available authorized device; do not provision emulators.
4. Report baseline, after measurement, conditions, uncertainty and remaining bottlenecks. Route testing and build-release only as required.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones after the entry gate. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/performance-engineer.md`. These are instruction profiles, not running agents.

References: `references/performance.md`, `references/quality-v5.md`, `references/advanced-engineering.md`.

Tools: `scripts/performance.py`, `scripts/quality_engine.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
