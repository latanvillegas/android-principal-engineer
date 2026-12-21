---
name: android-principal-engineer
description: "Coordinate end-to-end Android engineering, multi-domain requests, profile/environment selection, task planning, authorized resource discovery and evidence-based delivery."
metadata:
  version: "11.1.0"
  language: "en"
  user-facing-language: "es"
---
# Android Principal Engineer

Coordinate end-to-end Android engineering, multi-domain requests, profile/environment selection, task planning, authorized resource discovery and evidence-based delivery.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Start immediately with PRODUCTION by default; honor explicit FAST/STANDARD/PRODUCTION/ENTERPRISE choices and inherit them on handoffs. Resolve a compatible authorized build environment only when compilation or Gradle checks are required. Do not block non-build work on selectors. Use previously authorized alternatives only within explicit constraints. No automatic build outside the requested scope, unauthorized publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Immediately establish acceptance criteria, inspect the existing project and determine relevant domains. Use `scripts/engine.py detect ROOT --details` when appropriate.
2. Read the routing manifest and select the smallest set of specialist skills. Select resource-discovery for explicit research, useful reuse opportunities or actual capability gaps; do not require external search for routine tasks. For a focused task, delegate the domain only; for cross-domain work, sequence architecture, implementation and integration verification according to dependencies.
3. Use `scripts/multi_skill.py route` with task-derived domain identifiers (not an extra user selector). Read only the routed instruction files identified by `instruction_path` and their relevant references. A sibling path on disk is not proof of host registration. Carry the same active profile, resolved environment if any, permissions, project constraints and acceptance criteria into each handoff. If a specialist is absent, execute its role locally using the shared role and reference files; report the fallback. For visual work only, consult the routing entry in `references/color-intelligence.md` when relevant: UI/UX owns interface design and Branding owns chromatic identity and assets; route other specialists by task need. Do not load detailed visual procedures into unrelated work.
4. Use the existing dispatch-plan tool only for independent authorized work. Do not claim that a subagent was launched unless a real runtime tool executed it. If delegation is unavailable, work sequentially. Integrate actual diffs, validate acceptance, and route build-release only if a build or release operation is explicitly requested or required by the accepted task.
5. Deliver actual evidence and blockers, not a plan represented as execution.

The orchestrator is a generalist: the requested product, operation and acceptance criteria determine all relevant domains. Specialist knowledge stays with its owning skill and shared references. Do not impose a redesign, palette, UI framework, starter or optional design brief on unrelated implementation, repair, recovery, optimization, audit or build work. Coordinate real handoffs rather than duplicating specialist procedures.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones as needed. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/autonomous-orchestrator.md`. These are instruction profiles, not running agents.

References: `references/engineering-loop.md`, `references/adaptive-build.md`, `references/operational-v4.md`, `references/automation-v3.md`, `references/extended-capabilities.md`, `references/universal-resource-discovery.md`, `references/universal-skill-discovery.md`, `references/dynamic-skill-discovery.md`, `references/color-intelligence.md`.

Tools: `scripts/engine.py`, `scripts/skill_engine.py`, `scripts/quality_engine.py`, `scripts/multi_skill.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.

## Knowledge-aware routing
Apply CORE/policies/knowledge-awareness.md. Mandatory temporal verification triggers apply even when model confidence is high; route global multilingual current technology discovery through actual authorized host tools. See CORE/docs/v8-roadmap.md.

## Optional Adaptive Code Intelligence
For nontrivial cross-file work, use CORE/references/adaptive-code-intelligence.md and the optional first-party scripts/code_intelligence.py only when useful within the authorized source scope. Prefer direct search when cheaper. SpannerCG and CodeGraph are research-only; never install or execute either. All original module, role, build and release contracts remain in force.
