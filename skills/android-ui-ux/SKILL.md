---
name: android-ui-ux
description: "Design and audit Android interfaces in Compose and XML, responsive layouts, accessibility, design tokens, interaction, motion, usability and visual polish."
metadata:
  version: "7.0.0-draft"
  language: "en"
  user-facing-language: "es"
---
# Android Ui Ux

Design and audit Android interfaces in Compose and XML, responsive layouts, accessibility, design tokens, interaction, motion, usability and visual polish.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Obtain both explicit conversation selections (FAST/STANDARD/PRODUCTION/ENTERPRISE and LOCAL/GITHUB ACTIONS/named OTHER CI/CLOUD) only if not already valid. Never infer them or repeat valid choices. Keep the same selections on all handoffs. If unavailable or conflicting, stop and resolve per policy. No automatic build, environment change, publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Inspect the existing UI, approved brand and user flows; identify hierarchy, typography, spacing, layout and state problems with evidence.
2. Improve visual quality using appropriate Material or existing design-system conventions, responsive layout, readable copy, empty/loading/error states, semantic labels, focus order, contrast, touch targets and font scaling.
3. Prefer reusable tokens and components when justified. Apply the selected profile to design critique, interaction review, motion, static extraction and prototypes. Do not require a mockup, external image service or unrelated build.
4. Run relevant static checks and report visual/device evidence separately. Static checks do not establish TalkBack or runtime accessibility. Route branding only for identity work.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones after the entry gate. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/ui-ux-engineer.md`, `agents/accessibility-engineer.md`. These are instruction profiles, not running agents.

References: `references/brand-ui-design.md`, `references/ui-data.md`, `references/principal-refinement.md`, `references/extended-capabilities.md`.

Tools: `scripts/quality_engine.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
