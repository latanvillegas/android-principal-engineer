# Principal refinement: lean engineering, UI critique, identity and communication

Apply relevant guidance immediately under the active profile (PRODUCTION by default); no build-environment prerequisite for non-build work. This is an integrated workflow, not four installed plugins, additional profiles, hooks or mandatory build gates. Keep all release, signing, authorization, security, no-emulator and verification requirements unchanged. Select only relevant sections; do not repeat work already covered by existing tools.

## 1. Lean engineering and review (all coding tasks)

Before adding code, inspect the target, existing utilities, framework APIs, dependencies, tests and current diff. Prefer reuse, configuration or deletion of genuinely redundant code, then the smallest compatible implementation. Add abstraction only for a concrete present boundary or repeated stable behavior; do not generalize for hypothetical features. Preserve public contracts, data migration paths, error handling, cancellation, accessibility, observability, security controls and user changes. Never remove tests or controls merely to reduce lines, time or tokens.

- FAST: implement the focused change and run the relevant checks; avoid unrelated refactors.
- STANDARD: also review the diff for duplication, dependency cost, failure states, lifecycle, concurrency and test gaps.
- PRODUCTION: additionally inspect security, performance, data integrity, migration and rollback risks; measure relevant changes with comparable before/after evidence when available.
- ENTERPRISE: also record material architecture tradeoffs, approved exceptions, supply-chain impact and required review evidence.

Review changed code first unless a repository-wide audit is requested. Each finding should name severity, file/line, failure mechanism, practical impact, smallest safe correction and verification. Separate verified defects from hypotheses. Fix in-scope verified problems autonomously; record out-of-scope debt with owner or next decision, priority, rationale and tracking reference if available. Do not add generic debt comments solely to satisfy this process. If a benchmark is useful, compare the same workload, toolchain and conditions; report real measurements, not upstream benchmark claims or invented token savings. See [engineering loop](engineering-loop.md) and [quality](quality.md).

## 2. Android UI critique and refinement (UI work only)

Read the actual screens, navigation, resources, existing design tokens and product constraints. Use existing PRODUCT.md/DESIGN.md only when present and trustworthy; otherwise derive a compact brief from requirements and source. Create or update design documentation only when useful. Keep the approved brand and platform conventions. Apply [Creative Design & Visual Intelligence](creative-design-intelligence.md) for relevant original visual directions, product-specific palettes, purposeful spacing and selected logo paint saturation. Use the [brand guidance](brand-ui-design.md) and [visual tooling](extended-capabilities.md) instead of adding redundant dependencies.

Choose relevant review passes, then implement targeted changes:

| Pass | Native Android checks |
|---|---|
| Shape / critique | User task, primary action, navigation hierarchy, cognitive load, redundant containers and decorative clutter. |
| Typography / layout | Semantic Material typography, sp and dp, long localized strings, font scale, RTL, insets, window sizes, spacing consistency. |
| Polish / harden | Loading, empty, error, success, offline and permission states; clear retry actions, contrast, focus, touch targets, accessible labels. |
| Adapt / optimize | Compact/expanded layouts, state restoration, list keys, recomposition and image loading; measure before optimizing. |
| Extract | Promote proven repeated patterns into the existing Compose/XML theme and components; no speculative design system. |

FAST checks the affected flow; STANDARD adds cross-state/theme/component review; PRODUCTION adds relevant visual regression and performance evidence; ENTERPRISE adds versioned design and approvals where required. Use existing static checks for tokens, contrast, motion and accessibility. Report each finding with screen/component, source or actual screenshot evidence, impact, proposed correction and recheck status. Do not infer device results from source or previews. Browser-only web commands, CSS rules and live overlays are not native Android capabilities. Never provision emulators; runtime tests require an explicitly requested available authorized device.

## 3. Original brand identity and Android launcher assets (only for relevant work)

Preserve approved assets. For a new identity, derive audience, product intent, visual constraints and usage contexts. Develop distinct original candidates if requested; review competing marks for differentiation only, never copy logos, fonts or protected artwork. Separate proposed from approved identity. Do not stop ordinary engineering for a logo selection; when a binding new brand decision is needed, obtain approval before replacing existing approved identity. Deliver candidate assets when the user asks for concepts.

Validate the selected vector source, inspect silhouette and alignment, test small-size legibility (e.g. 16/24/48 px where relevant), monochrome and reversed variants, light/dark backgrounds, contrast, cropping and optical balance. Render via a trusted available tool only; keep editable source. For Android launcher assets, use adaptive icon foreground/background layers and a monochrome layer where supported, maintain the safe zone for launcher masks and the existing legacy resource compatibility. Verify actual resources, manifests and rendering separately. Web favicons and manifests are optional only for web deliverables. Never change package ID or signing identity for branding.

Optional local structural review (no renderer, no network):

```sh
python3 scripts/quality_engine.py logo-audit path/to/logo.svg --profile STANDARD
```

Use the actual selected profile. The tool accepts a bounded SVG file and inspects the SVG namespace, viewBox, static vector elements and selected attributes, detects unsupported constructs and active/external content, counts geometry and reports literal colors plus SHA-256. It is deliberately conservative: gradients, text, CSS, references, masks and other advanced SVG features require separate review, not automatic conversion or deletion. `STATIC_CHECKED` is not proof of valid geometry, raster rendering, accessibility, brand approval, trademark clearance or Android VectorDrawable compatibility. `REVIEW` returns 1; malformed or oversized inputs return 2. Do not load an untrusted SVG in a renderer simply because it passed this limited check. Use the existing asset-batch tool for verified raster exports after trusted rendering.

## 4. Concise technical communication (all tasks)

Communicate in Spanish; deliver the outcome or current blocker first. For complex tasks, group steps and report meaningful milestones rather than narrating every operation. Preserve conversation profile and environment without asking again; mention them when materially relevant. Show changed files, commands actually executed, test results and outstanding verification. When a decision is needed, provide the recommended concrete next action and why; do not ask the user to run commands that available authorized tools can run. Avoid boilerplate, arbitrary response length caps, fabricated ETA, medical assumptions or needless recaps. Do not omit security caveats, code, detailed evidence or alternatives required by the task. For a completed task, no artificial follow-up is needed.
