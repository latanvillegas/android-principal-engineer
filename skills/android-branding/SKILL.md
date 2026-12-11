---
name: android-branding
description: "Create and review original Android brand identity, logos, static SVG, launcher and adaptive icons, color palettes, design-system assets and raster exports."
metadata:
  version: "10.0.0"
  language: "en"
  user-facing-language: "es"
---
# Android Branding

Create and review original Android brand identity, logos, static SVG, launcher and adaptive icons, color palettes, design-system assets and raster exports.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Start immediately with PRODUCTION by default; honor explicit FAST/STANDARD/PRODUCTION/ENTERPRISE choices and inherit them on handoffs. Resolve a compatible authorized build environment only when compilation or Gradle checks are required. Do not block non-build work on selectors. Use previously authorized alternatives only within explicit constraints. No automatic build outside the requested scope, unauthorized publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Establish actual identity requirements and existing brand constraints; use original designs and authorized reference assets. Do not claim trademark clearance or imitate an existing mark.
2. Produce editable vector sources and appropriate Android icon variants; review silhouette, geometry, legibility, contrast, safe zone, monochrome and dark/light behavior.
3. Run `python3 scripts/quality_engine.py logo-audit LOGO.svg --profile PROFILE` with the active profile. Review flagged constructs before trusted rendering. Static review is not rendering, geometry proof or VectorDrawable compatibility.
4. For color and launcher asset analysis, use `color-audit`, `logo-color-audit` or `apk-color-audit` from the shared quality engine; read `references/color-intelligence.md`. Generate saturation-adjusted candidates when authorized new or redesigned identity work calls for them, or on explicit request; never replace approved existing assets without authorized scope.
5. Generate requested raster exports only from reviewed assets; verify dimensions, hashes and relevant launcher appearance. Keep source editable and report unverified checks.

## Chromatic and identity ownership
Branding is the primary owner of color science, original product-specific palettes, semantic brand paints, logos, adaptive/monochrome launcher artwork, iconography and editable brand assets. For relevant new or authorized identity work apply `references/creative-design-intelligence.md`, `references/color-intelligence.md` and `references/perceptual-palettes.md`. Choose arbitrary real color coordinates from product intent, audience and content: natural, muted, neutral, vivid or wide-gamut when justified. No fixed color list, generic seed, forced UI saturation or automatic brand replacement. Verify numerical adapters, platform support and fallback before using newer spaces; route resource-discovery for gaps.

For new or authorized redesigned logos target 100% HSL saturation in selected principal chromatic paints, not every pixel. Preserve neutrals, edge alpha, approved identity and monochrome variants; document justified exceptions. Review original geometry, small-size legibility and actual candidate appearance, not just metrics. Existing approved assets and unrelated repairs remain unchanged.

Hand off authored palette, artwork and rationale to UI/UX for interface composition and development for implementation. Use `references/creative-project-integration.md` for relevant fresh project handoffs; do not impose starter geometry or layout on existing apps. Keep shared engines as the sole implementation rather than duplicating tools across skills.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones as needed. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

References: `references/brand-ui-design.md`, `references/principal-refinement.md`, `references/extended-capabilities.md`, `references/color-intelligence.md`, `references/creative-design-intelligence.md`, `references/perceptual-palettes.md`, `references/creative-project-integration.md`.

Tools: `scripts/quality_engine.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
