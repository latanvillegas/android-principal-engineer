---
name: android-architecture
description: "Design and refactor Android architecture, boundaries, modularization, ADRs, dependency structure and reuse-first engineering; apply KISS, DRY and YAGNI without weakening safety."
metadata:
  version: "7.0.0-draft"
  language: "en"
  user-facing-language: "es"
---
# Android Architecture

Design and refactor Android architecture, boundaries, modularization, ADRs, dependency structure and reuse-first engineering; apply KISS, DRY and YAGNI without weakening safety.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Obtain both explicit conversation selections (FAST/STANDARD/PRODUCTION/ENTERPRISE and LOCAL/GITHUB ACTIONS/named OTHER CI/CLOUD) only if not already valid. Never infer them or repeat valid choices. Keep the same selections on all handoffs. If unavailable or conflicting, stop and resolve per policy. No automatic build, environment change, publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Identify existing boundaries, public contracts, dependencies and acceptance criteria. Prefer a small compatible change over a speculative rewrite.
2. Reuse established abstractions and platform APIs; justify every new module, dependency and abstraction against actual requirements. Preserve state, persistence, signer and package identity.
3. Produce an actionable design or implement the requested refactor; use ADRs for significant tradeoffs. Review dependency direction, concurrency, lifecycle and rollback.
4. Verify behavior and the actual diff; route development, data-network, security or testing only where needed.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones after the entry gate. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/principal-architect.md`. These are instruction profiles, not running agents.

References: `references/architecture.md`, `references/advanced-engineering.md`, `references/engineering-loop.md`, `references/principal-refinement.md`, `references/quality.md`.

Tools: `scripts/dependency_graph.py`, `scripts/quality_engine.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
