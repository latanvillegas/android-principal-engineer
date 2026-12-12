---
name: android-ui-ux
description: "Design and audit Android interfaces in Compose and XML, responsive layouts, accessibility, design tokens, interaction, motion, usability and visual polish."
metadata:
  version: "10.1.0"
  language: "en"
  user-facing-language: "es"
---
# Android Ui Ux

Design and audit Android interfaces in Compose and XML, responsive layouts, accessibility, design tokens, interaction, motion, usability and visual polish.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Start immediately with PRODUCTION by default; honor explicit FAST/STANDARD/PRODUCTION/ENTERPRISE choices and inherit them on handoffs. Resolve a compatible authorized build environment only when compilation or Gradle checks are required. Do not block non-build work on selectors. Use previously authorized alternatives only within explicit constraints. No automatic build outside the requested scope, unauthorized publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Inspect the existing UI, approved brand and user flows; identify hierarchy, typography, spacing, layout and state problems with evidence.
2. Improve visual quality using the appropriate verified existing, custom or compatible current/future design system (Material is optional), responsive layout, readable copy, empty/loading/error states, semantic labels, focus order, contrast, touch targets and font scaling.
3. Prefer reusable tokens and components when justified. Apply the selected profile to design critique, interaction review, motion, static extraction and prototypes. Do not require a mockup, external image service or unrelated build.
4. Run relevant static checks and report visual/device evidence separately. Static checks do not establish TalkBack or runtime accessibility. Route branding for actual identity or palette-authoring work, not routine layout or accessibility changes. For color and theme tasks, apply `references/color-intelligence.md`; inspect alpha, contrast, state/qualifier variants, dynamic colors and target spaces. Static tokens and saturation do not establish rendered accessibility.

## Visual design ownership
UI/UX is the primary owner of interaction, screen composition, adaptive layouts, typography, spacing, component states, themes, motion, accessibility, design-system selection and visual critique. Apply `references/creative-design-intelligence.md` and `references/brand-ui-design.md` only to relevant new or authorized visual work. Derive choices from actual product requirements; avoid generic templates, gratuitous decoration and redundant containers. Use purposeful neutral space, readable hierarchy and context-dependent saturation. Do not assume Material, glassmorphism or any other fixed appearance. Preserve approved existing identity.

For color use in interfaces, coordinate with Branding when original palettes or identity changes are required. Consume semantic tokens, verify contrast in context, theme variants and accessibility; consult `references/perceptual-palettes.md` for continuous palette evidence. Do not force saturation across UI surfaces or override approved colors. For requested or justified rendering effects use `references/surface-rendering-intelligence.md` with development/performance as needed; require compatible APIs and fallback.

For relevant fresh project work, hand off authored layout and semantic roles to development using `references/creative-project-integration.md`. The optional brief is a source integration path, not a mandatory product architecture. A generic scaffold is not a completed visual design.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones as needed. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/ui-ux-engineer.md`, `agents/accessibility-engineer.md`. These are instruction profiles, not running agents.

References: `references/brand-ui-design.md`, `references/ui-data.md`, `references/principal-refinement.md`, `references/extended-capabilities.md`, `references/color-intelligence.md`, `references/creative-design-intelligence.md`, `references/perceptual-palettes.md`, `references/surface-rendering-intelligence.md`, `references/creative-project-integration.md`.

Tools: `scripts/quality_engine.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
