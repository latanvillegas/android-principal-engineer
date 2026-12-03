---
name: android-branding
description: "Create and review original Android brand identity, logos, static SVG, launcher and adaptive icons, color palettes, design-system assets and raster exports."
metadata:
  version: "7.0.0-draft"
  language: "en"
  user-facing-language: "es"
---
# Android Branding

Create and review original Android brand identity, logos, static SVG, launcher and adaptive icons, color palettes, design-system assets and raster exports.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Obtain both explicit conversation selections (FAST/STANDARD/PRODUCTION/ENTERPRISE and LOCAL/GITHUB ACTIONS/named OTHER CI/CLOUD) only if not already valid. Never infer them or repeat valid choices. Keep the same selections on all handoffs. If unavailable or conflicting, stop and resolve per policy. No automatic build, environment change, publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Establish actual identity requirements and existing brand constraints; use original designs and authorized reference assets. Do not claim trademark clearance or imitate an existing mark.
2. Produce editable vector sources and appropriate Android icon variants; review silhouette, geometry, legibility, contrast, safe zone, monochrome and dark/light behavior.
3. Run `python3 scripts/quality_engine.py logo-audit LOGO.svg --profile PROFILE` with the active profile. Review flagged constructs before trusted rendering. Static review is not rendering, geometry proof or VectorDrawable compatibility.
4. Generate requested raster exports only from reviewed assets; verify dimensions, hashes and relevant launcher appearance. Keep source editable and report unverified checks.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones after the entry gate. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

References: `references/brand-ui-design.md`, `references/principal-refinement.md`, `references/extended-capabilities.md`.

Tools: `scripts/quality_engine.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
