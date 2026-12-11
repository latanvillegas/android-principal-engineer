---
name: android-ui-ux
description: "Design and audit Android interfaces in Compose and XML, responsive layouts, accessibility, design tokens, interaction, motion, usability and visual polish."
metadata:
  version: "10.0.0"
  language: "en"
  user-facing-language: "es"
---
# Android Ui Ux

Design and audit Android interfaces in Compose and XML, responsive layouts, accessibility, design tokens, interaction, motion, usability and visual polish.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Start immediately with PRODUCTION by default; honor explicit FAST/STANDARD/PRODUCTION/ENTERPRISE choices and inherit them on handoffs. Resolve a compatible authorized build environment only when compilation or Gradle checks are required. Do not block non-build work on selectors. Use previously authorized alternatives only within explicit constraints. No automatic build outside the requested scope, unauthorized publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Inspect the existing UI, approved brand and user flows; identify hierarchy, typography, spacing, layout and state problems with evidence.
2. Improve visual quality using appropriate Material or existing design-system conventions, responsive layout, readable copy, empty/loading/error states, semantic labels, focus order, contrast, touch targets and font scaling.
3. Prefer reusable tokens and components when justified. Apply the selected profile to design critique, interaction review, motion, static extraction and prototypes. Do not require a mockup, external image service or unrelated build.
4. Run relevant static checks and report visual/device evidence separately. Static checks do not establish TalkBack or runtime accessibility. Route branding only for identity work. For color and theme tasks, apply `references/color-intelligence.md`; inspect alpha, contrast, state/qualifier variants, dynamic colors and target spaces. Static tokens and saturation do not establish rendered accessibility.

Apply `references/surface-rendering-intelligence.md` only when appropriate to the actual app. Preserve approved identity; validate readable fallback, contrast, focus and layer hierarchy; never force glassmorphism.

Apply `references/creative-design-intelligence.md` for relevant UI work: purposeful hierarchy, original product-specific palettes, contextual saturation, no unnecessary clutter and adaptive use of space. Select a verified system, not a fixed Material appearance.

For relevant original palettes, use the creative-palette brief workflow in `references/creative-design-intelligence.md` and its perceptual palette reference. Choose arbitrary color coordinates from product intent, not a fixed palette or blanket saturation; verify new space adapters before use.

Use `references/creative-project-integration.md` for relevant fresh project design: materialize an authored palette, launcher and layout via the existing generator; preserve existing applications and verify actual resource use. A generic scaffold is not a completed visual design.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones as needed. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/ui-ux-engineer.md`, `agents/accessibility-engineer.md`. These are instruction profiles, not running agents.

References: `references/brand-ui-design.md`, `references/ui-data.md`, `references/principal-refinement.md`, `references/extended-capabilities.md`, `references/color-intelligence.md`.

Tools: `scripts/quality_engine.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
