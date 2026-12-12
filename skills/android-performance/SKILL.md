---
name: android-performance
description: "Measure and optimize Android startup, rendering, jank, memory, CPU, battery, concurrency, APK size and performance regressions with comparable evidence."
metadata:
  version: "10.1.0"
  language: "en"
  user-facing-language: "es"
---
# Android Performance

Measure and optimize Android startup, rendering, jank, memory, CPU, battery, concurrency, APK size and performance regressions with comparable evidence.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Start immediately with PRODUCTION by default; honor explicit FAST/STANDARD/PRODUCTION/ENTERPRISE choices and inherit them on handoffs. Resolve a compatible authorized build environment only when compilation or Gradle checks are required. Do not block non-build work on selectors. Use previously authorized alternatives only within explicit constraints. No automatic build outside the requested scope, unauthorized publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Define a measurable baseline, budget and representative workload. Inspect lifecycle, allocations, blocking I/O, scheduling and rendering bottlenecks before optimization.
2. Make the smallest justified change, preserve behavior and compare equivalent conditions. Avoid claiming improvements from unrelated or synthetic metrics.
3. Use offline APK size/frame data tools as relevant. Device metrics require an expressly requested, already available authorized device; do not provision emulators.
4. Report baseline, after measurement, conditions, uncertainty and remaining bottlenecks. Route testing and build-release only as required.

For justified blur/shader effects, apply `references/surface-rendering-intelligence.md`; measure comparable frame timing, memory and overdraw on authorized devices if requested. Prefer bounded effects and fallback over unmeasured complexity.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones as needed. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/performance-engineer.md`. These are instruction profiles, not running agents.

References: `references/performance.md`, `references/quality-v5.md`, `references/advanced-engineering.md`.

Tools: `scripts/performance.py`, `scripts/quality_engine.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.

## Default build intelligence
Apply CORE/policies/build-intelligence.md: Apply build intelligence by default for new and resumed projects. Reuse matching existing evidence; prefer Build Scan for eligible authorized branch builds (stored project consent or per-run consent, with explicit opt-out). Otherwise profile the necessary existing Gradle invocation locally without external publication. No rebuild merely for diagnostics. Preserve one APK, selected variant, no extra builds and no production signing data.
