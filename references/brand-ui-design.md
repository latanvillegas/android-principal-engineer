# Android UI/UX and brand design by operating profile

Apply the active profile (PRODUCTION by default); do not require a build environment for design work. Use this reference for relevant UI creation/redesign, not unrelated maintenance or compilation. Existing product requirements, approved design systems, architecture and brand assets take precedence. Do not invent a corporate identity or impose a fixed upstream brand. For a new app without approved branding, propose a coherent original visual direction as a candidate, not an approved identity.

For new product-specific palettes, use the `creative-palette` brief workflow in [perceptual palettes](perceptual-palettes.md) before exporting tokens. Existing seed-based defaults are utility samples, not a constraint on color choices.

## Shared foundation
- Translate requirements into user flows, screen hierarchy, reusable primitive/component/pattern levels (Atomic Design where appropriate), semantic states (loading, empty, error, success), navigation and responsive behavior.
- Select the appropriate design system using [Creative Design & Visual Intelligence](creative-design-intelligence.md): existing/custom, Material 3 or Expressive, Fluent, One UI, other verified compatible systems and future discoveries. Material is not a mandatory visual identity; respect existing Compose, XML or cross-platform systems. Use semantic light/dark roles, sp typography, dp spacing, shapes, consistent icons, system insets, font scaling, 48dp touch targets, focus and meaningful accessibility semantics.
- Preserve authorized logo proportions, approved fonts and licensing, color roles, copy tone and localization. Do not silently change approved brand colors to fix contrast: use approved alternatives or record the discrepancy and propose an accessible correction. Do not force gradients, glassmorphism, animations or other styles.
- Mockups are optional conceptual aids, not functioning Android interfaces, actual APK screenshots or proof of accessibility. Use local concept previews or authorized image tooling only when useful; no MuAPI, Flux, network access or additional build dependency is required.

| Profile | Applied design scope |
|---|---|
| FAST | Essential flows/states, coherent semantic colors, basic contrast and target-size checks; reuse existing components. No required mockup, brand dossier or separate design audit. |
| STANDARD | Reusable components and design tokens, responsive layouts, both themes, typography/spacing and relevant component states; verify accessible interaction. |
| PRODUCTION | STANDARD plus approved visual identity where provided, token compliance, visual regression and actual release screenshots when available, scaling, TalkBack, motion and performance checks proportionate to the change. |
| ENTERPRISE | PRODUCTION plus versioned approved design system when applicable, traceable decisions/exceptions, evidence and independent review where required by policy. No mandatory external service or provider. |

A higher profile adds review/evidence depth, not extra artifact formats. Do not block an unrelated fix or build on optional design documentation. Actual project-required accessibility or branding requirements remain enforceable. A missing approved brand is pending, not grounds to invent one. Report unexecuted visual/device checks explicitly.

## Offline tooling (optional, all profiles)

```sh
python3 scripts/quality_engine.py design-system templates/quality/brand.json ./brand-output --profile STANDARD
python3 scripts/quality_engine.py brand-audit templates/quality/brand.json ./brand-output/brand-tokens.json --profile STANDARD
```

Use the actual active profile (FAST, STANDARD, PRODUCTION or ENTERPRISE); it is required, never defaulted. The input JSON accepts brand, revision, seed (#RRGGBB), optional themes.light/dark overrides (background, surface, primary, error, success, warning and their on_ roles), typography_sp (title/body/label/caption), spacing_dp (xs/sm/md/lg/xl), shape_dp (small/medium/large). Numeric values are bounded integers. Unspecified values derive from documented local defaults. Explicit color overrides are preserved; when a background is overridden without its foreground, black or white is selected for contrast. For a strict approved baseline, supply every approved role explicitly.

The fresh output directory contains brand-tokens.json, Android values and values-night resources, Kotlin Compose BrandTokens.kt (package-neutral token definitions, not a complete Material theme), preview.html and design-review.json. Incorporate only relevant resources into the actual app, resolve namespace collisions, use the existing theme system and licensed font assets; no automatic project rewrite. The preview is an offline concept, not an Android rendering. Contrast checks all declared opaque semantic pairs at 4.5:1, conservatively treating them as normal text. FAIL indicates a candidate requiring review, not an automatic compilation gate.

brand-audit compares an independently supplied observed token manifest to the normalized baseline, reporting missing, extra or unequal values and baseline contrast. An observed file copied from the export is only a tool demonstration, not proof that the app implements it. Extract/review actual source tokens and obtain device evidence separately. The command does not scan rendered screens, detect logos/fonts, establish brand approval or certify accessibility. Both commands return 1 for FAIL, 2 for invalid input; no APK builds or remote calls.

For source extraction, hierarchical component tokens, explicitly requested industrial styling, interaction review and editable prototype handoff, see [extended capabilities](extended-capabilities.md).

For targeted critique, original logo concepts, launcher assets and optional static SVG review, use [principal refinement](principal-refinement.md).
