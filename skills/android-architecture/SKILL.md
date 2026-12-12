---
name: android-architecture
description: "Design and refactor Android architecture, boundaries, modularization, ADRs, dependency structure and reuse-first engineering; apply KISS, DRY and YAGNI without weakening safety."
metadata:
  version: "10.1.0"
  language: "en"
  user-facing-language: "es"
---
# Android Architecture

Design and refactor Android architecture, boundaries, modularization, ADRs, dependency structure and reuse-first engineering; apply KISS, DRY and YAGNI without weakening safety.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Start immediately with PRODUCTION by default; honor explicit FAST/STANDARD/PRODUCTION/ENTERPRISE choices and inherit them on handoffs. Resolve a compatible authorized build environment only when compilation or Gradle checks are required. Do not block non-build work on selectors. Use previously authorized alternatives only within explicit constraints. No automatic build outside the requested scope, unauthorized publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Identify existing boundaries, public contracts, dependencies and acceptance criteria. Prefer a small compatible change over a speculative rewrite.
2. Reuse established abstractions and platform APIs; justify every new module, dependency and abstraction against actual requirements. Preserve state, persistence, signer and package identity.
3. Produce an actionable design or implement the requested refactor; use ADRs for significant tradeoffs. Review dependency direction, concurrency, lifecycle and rollback.
4. Verify behavior and the actual diff; route development, data-network, security or testing only where needed. For shared color systems, use `references/color-intelligence.md`; separate semantic roles, resource qualifiers, encodings and runtime rendering. Reuse existing tokens and engines rather than introducing a parallel design system.

For compositing and shared surface tokens, apply `references/surface-rendering-intelligence.md`; use the least complex compatible mechanism, separate effect layers from foreground content and require a fallback contract.

For relevant UI architecture use `references/creative-design-intelligence.md`; preserve compatible existing systems and isolate reusable product-specific tokens/components. Do not add competing systems without justification.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones as needed. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/principal-architect.md`. These are instruction profiles, not running agents.

References: `references/architecture.md`, `references/advanced-engineering.md`, `references/engineering-loop.md`, `references/principal-refinement.md`, `references/quality.md`, `references/color-intelligence.md`.

Tools: `scripts/dependency_graph.py`, `scripts/quality_engine.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
