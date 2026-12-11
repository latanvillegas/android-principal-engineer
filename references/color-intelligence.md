# Android Color & Logo Intelligence

## Transversal workflow

This is a native shared capability of the existing thirteen skills, not a separate skill, service, build gate or runtime agent. The orchestrator selects only relevant existing domains through `scripts/multi_skill.py route`; no new user selector is needed. The shared CLI and engines are available in all installed packages through the existing installer.

| Task | Existing domains and evidence |
|---|---|
| New Android app or resumed source project | development; add branding for new/changed identity, ui-ux for themes, architecture for shared system boundaries, testing for changes. Inventory existing resources before editing; use platform APIs and approved design tokens. |
| Authorized APK-only intake | security; add branding for launcher assets or ui-ux for theme review when relevant. Hash the original, audit compiled resources and candidate icon assets, record incomplete or unresolved evidence; use independently verified decoded evidence when necessary. |
| Requested color modification | development + testing, with relevant identity/UI specialists; work on authorized source or a separately authorized reconstruction pipeline. Generate saturation candidates separately, preserve originals, signer/package identity and unrelated behavior. |
| New API, preview SDK or color mechanism | resource-discovery + relevant implementation specialist; verify official release/channel and API evidence, revise the local registry and tests. Never classify unknown targets as stable. |

For example, an APK-only launcher color review can use `python3 scripts/multi_skill.py route security branding --profile PRODUCTION`; a requested source theme change can use `python3 scripts/multi_skill.py route development ui-ux --changes --profile PRODUCTION`. The route is advisory and never authorizes or executes an APK modification, build or release. Record actual commands, hashes, qualifiers, unresolved references and limits; use `--build` only for an already required or authorized build. Do not mistake a fixture or saturation candidate for proof of a reconstructed or signed APK.


Use only for an authorized source, decoded tree, image or APK. The offline quality engine shares the existing profile contract, safe XML parser and Pillow dependency; it does not install a new skill or invoke Android compilation, emulators, network services, third-party decoders or APK code. Preserve approved brand assets and production signing identity. The audit commands are read-only; the separate saturation command is an explicit candidate generation operation.

For product-specific colors rather than fixed HSL seed defaults, use [perceptual creative palettes](perceptual-palettes.md). Arbitrary OKLCH and explicit sRGB paints are supported; optional verified numerical adapters produce SDR wide-gamut candidates with conservative platform metadata.

## Commands

```sh
python3 scripts/quality_engine.py color-value '#80FF0000' --representation xml --profile PRODUCTION
python3 scripts/quality_engine.py color-value 0xFF123456 --representation argb32 --profile PRODUCTION
python3 scripts/quality_engine.py color-value 0xFF12345600000000 --representation colorlong --profile PRODUCTION
python3 scripts/quality_engine.py color-capabilities --profile PRODUCTION
python3 scripts/quality_engine.py color-spaces --api 38 --channel beta --profile PRODUCTION
python3 scripts/quality_engine.py color-capabilities --api 39 --profile PRODUCTION
python3 scripts/quality_engine.py color-transfer pq 0.01 --profile PRODUCTION
python3 scripts/quality_engine.py color-transfer hlg 0.5 --inverse --profile PRODUCTION
python3 scripts/quality_engine.py color-convert DISPLAY_P3 1 0 0 --profile PRODUCTION
python3 scripts/quality_engine.py color-audit APP_ROOT --profile PRODUCTION --qualifier values-night --theme Theme.App
python3 scripts/quality_engine.py logo-color-audit ICON.png --profile PRODUCTION --threshold 0.75
python3 scripts/quality_engine.py logo-color-audit LOGO.svg --profile PRODUCTION
python3 scripts/quality_engine.py apk-color-audit APP.apk --profile PRODUCTION
python3 scripts/quality_engine.py apk-color-audit APP.apk --decoded-root DECODED_DIR --profile PRODUCTION --theme Theme.App
python3 scripts/quality_engine.py logo-saturation ORIGINAL.png CANDIDATE.png --factor 1.25 --profile PRODUCTION
python3 scripts/quality_engine.py logo-saturation ORIGINAL.png CANDIDATE.png --target-saturation 1 --paint '#8248A2' --profile PRODUCTION
```

Use the active profile, not an extra selector. Reports are JSON on stdout. Store evidence separately if needed; do not redirect output over the original input. `logo-saturation` requires an explicit factor in [0,3] or selected-paint target saturation and fresh PNG output; it does not replace source assets or authorize a later APK change. It multiplies HSL saturation, clips to 1 and approximately preserves hue/lightness after 8-bit quantization; fully transparent pixels are ignored in metrics. Output is sRGB with an ICC profile; source pixels in other color spaces may change during conversion. High saturation is a configurable observation, not a universal design defect, accessibility pass or approval. Alternatively, use mutually exclusive --target-saturation [0,1] with one or more explicit --paint #RRGGBB selections (up to 64); only matching opaque normalized sRGB pixels change. Missing, neutral and duplicate paints are rejected. The 100% target for principal chromatic paints in new or authorized redesigned logos is described in [Creative Design & Visual Intelligence](creative-design-intelligence.md); this is not a whole-image saturation or existing-logo replacement requirement.

## Versioned platform capability policy

`engines/color_capabilities.json` is the reviewed offline data source; `engines/color_registry.py` validates schema, unique IDs, ordered non-overlapping release ranges, source references, and byte budgets. The registry revision and SHA-256 are returned in every color command. All color CLI commands accept `--api MAJOR[.MINOR]` and `--channel stable|beta|canary|unknown`. Schema 2 adds exact reviewed minor release records; schema 1 remains readable. Integer API input does not assume a minor version: a capability requiring that same major's minor API reports requires-minor-api-verification until the caller supplies it. Unregistered positive minor versions are unknown. The default remains the latest stable major, not an assumed QPR. See [Surface & Rendering Intelligence](surface-rendering-intelligence.md). With no API, select the latest registered stable baseline; this is not automatic discovery of the APK's targetSdk or an installed device. With no channel override, use the registered API baseline. A numeric API alone cannot identify the actual build channel; for known preview/QPR builds pass the actual channel explicitly. An override may restrict but never upgrade the reviewed baseline.

| Effective channel | Policy |
|---|---|
| stable | Production candidate, subject to independent release and device evidence. |
| beta | Experimental testing only. |
| canary | Research only. |
| unknown | Conservative detection; known historical metadata is not verified on the target. |

The reviewed snapshot (2026-12-11) records stable API 1–37, explicit stable minor releases 36.1, 37.1 and 37.2, and Android 18 Beta 1 (API 38), documented [December 4, 2026](https://developer.android.com/blog/posts/the-first-beta-of-android-18). Unregistered positive API levels are accepted without an upper cutoff but classified unknown, even if a caller requests stable. No new Android 18 Named color-space ID is assumed. The 20 known IDs are reported as historical/preview-unverified on unverified targets; unknown packed IDs remain numeric. Capability classifications distinguish static parsing, explicit decoding, lexical detection, and offline analysis, not full runtime implementations. Numerical transfer/conversion commands remain reference math, independent of the target SDK; the policy does not authorize Android builds, production promotion or modification of an APK.

To extend the registry, independently verify official sources, update the reviewed date/revision and release ranges, then add only verified space IDs and capability metadata; rerun regression tests and review the Git diff. A registry update does not implement new color transforms or binary parsers. New implementations require code and tests. The engine reloads the packaged registry for each CLI invocation; no automatic network access, SDK installation, arbitrary registry loading or automatic promotion. Schema evolution requires an explicit reviewed parser change.

## Evidence and boundaries

- XML literals support #RGB, #ARGB, #RRGGBB and #AARRGGBB (Android order); SVG hex paints use CSS alpha-last order. Explicit Android ColorInt and ColorLong values are decoded separately. ColorLong non-sRGB components are FP16, with 10-bit alpha and a six-bit space ID; the platform ID is described using a versioned catalogue; no automatic interpretation as RGB or conversion. Android and Compose space IDs can differ; do not decode a Compose ULong as platform ColorLong without independent mapping. Smali constants remain untyped candidates; only explicit representation selection permits typed decoding. Compose and dynamic color matches are lexical, not semantic or guaranteed executable code.
- Source inventory records XML color definitions, style items, color attributes in drawables/layouts, selector states and modifiers, aliases, theme inheritance, manifest colorMode and icon/roundIcon declarations, adaptive icon layer declarations and candidate raster assets. One resource namespace is expected. Exact requested qualifier and default fallback are intentionally narrower than Android configuration selection, resource merging, overlays and style precedence. Cycles, duplicates, external/system values and state-dependent references are reported instead of invented. Base colors are not final rendered colors after opacity, lStar, tint or blending. No Monet/HCT generation or runtime wallpaper/palette resolution is implied.
- Raster analysis supports bounded PNG, WebP and JPEG. It reports SHA-256, image geometry, deterministic grid-sampling stride, alpha coverage, alpha-weighted HSL/HSV saturation and OKLCH chroma in sRGB, high-saturation fraction, and up to eight approximate dominant RGB buckets. Embedded compatible ICC profiles are converted to sRGB using Pillow ImageCms; untagged compatible input is explicitly assumed sRGB. Unsupported ICC, unprofiled CMYK, high bit depth, unresolved PNG gamma/chromaticity and recognized HDR/cICP metadata are rejected rather than silently treated as SDR. This is not general HDR detection, Display P3-native analysis, gamut mapping certification, or color appearance on a physical screen.
- SVG review is literal paint inventory only, never rendering. Continue using `logo-audit` for structural review and trusted authorized tools for actual rendering. VectorDrawable and adaptive icon XML declarations do not establish mask geometry, composited appearance or launcher tint. Distinguish candidate image assets from confirmed launcher resources.
- APK analysis reads a bounded ZIP in memory, rejects unsafe names, duplicate entries, symlinks and encrypted entries, calculates and rechecks the input SHA-256, and analyses candidate raster files under `res/`, including obfuscated filenames. The compiled evidence engine reads resource table entries and binary XML typed attributes, with dense 32-bit, dense 16-bit, sparse and compact entry support, UTF-8/UTF-16 string pools, resource ID references, complex map items and raw configuration bytes. It preserves the four primitive type codes (0x1c–0x1f) and their already-expanded ARGB32 data. It records binary manifest icon/roundIcon references, follows local aliases and available adaptive-icon layer references across configurations, and distinguishes manifest-referenced raster files from unverified candidates. It does not select the effective launcher or resolve full Android configuration, framework references, dynamic package IDs, overlays, resource-map semantics, styled strings or runtime colors. Missing/unsupported/capped binary evidence is explicit and can yield INCOMPLETE. It does not verify signing. Optional `--decoded-root` attaches independently supplied decoded source; correspondence to the APK must be established separately. For an authorized deeper static review, use compatible trusted AAPT2 (`dump resources`, `dump xmltree`) or APKTool in isolation; preserve original hash, tool version, decode evidence and limitations. Do not install tools or reconstruct an APK merely to run this audit.
- Bounds include 512 KiB per source file, 16 MiB per raster, 4,194,304 pixels per image, 96 MiB aggregate input, 3,000 source files, 20,000 color records and capped raster candidate counts. A capped APK scan reports omitted candidates and `INCOMPLETE`. Skipped files and unsupported inputs must be reviewed; an inventory is not a complete proof or PASS. Treat malicious decoder inputs as untrusted and use isolation even with these limits.

Official references: [Android color resources](https://developer.android.com/guide/topics/resources/more-resources.html), [Color](https://developer.android.com/reference/android/graphics/Color), [ColorSpace](https://developer.android.com/reference/android/graphics/ColorSpace), [adaptive icons](https://developer.android.com/develop/ui/compose/system/icon_design_adaptive), [AAPT2](https://developer.android.com/tools/aapt2).

## API-aware color spaces and modern mechanisms

- `color-spaces` describes the 20 verified platform Named color spaces known through API 37, with minimum API, ID and target channel classification; API 38 is experimental, later unregistered APIs are unknown. Availability is not a device/flag capability measurement. Custom and unknown IDs are not guessed. `color-value --representation colorlong --api N` adds this platform metadata while retaining original FP16 components. Compose IDs above the common range are not interpreted as platform IDs automatically.
- `color-transfer` provides reference scalar sRGB, linear, PQ (normalized to 10000 cd/m²) and HLG (scene-relative) forward/inverse functions. They are not Android-specific HDR normalization, OOTF or tone mapping. `color-convert` supports normalized SDR SRGB, LINEAR_SRGB, DISPLAY_P3 and DISPLAY_BT2020 to D65 XYZ and unclipped linear sRGB. Out-of-gamut inputs retain out-of-range values and do not produce a clipped sRGB result. Other named spaces are catalogue-only; no full matrix/transfer implementation is implied.
- Source inventories also label lexical evidence of window blur, content blur, backdrop effects, SurfaceView blur regions, minor SDK checks, HCT/CAM16, dynamic colors, Expressive, RuntimeShader/AGSL, HDR headroom, HDR color-space names and Gainmap. These markers are not proofs of API execution or version compatibility. Gradients and selector modifiers are recorded as declarations; no rendering, lStar calculation, HCT/Monet palette generation, Ultra HDR gainmap decoding, HDR display composition or semantic DEX analysis is implemented.
- Binary budget: 32 MiB/member, 20,000 scanned entries/map values or XML attributes per binary input, 100,000 chunks/string indices, 32 packages, bounded strings and 128 resource XML reports with aggregate 20,000 nodes/attributes. Aggregate ZIP read budget remains 96 MiB. This is a deliberately bounded static parser, not a substitute for trusted Android tools or sandbox isolation. Unknown chunks and unsupported formats must not be treated as verified. Validate actual APKs with independent AAPT2/Android tooling before production use.

Additional sources: [AOSP ResourceTypes.h](https://android.googlesource.com/platform/frameworks/base/+/master/libs/androidfw/include/androidfw/ResourceTypes.h), [AOSP ColorSpace.java](https://android.googlesource.com/platform/frameworks/base/+/master/graphics/java/android/graphics/ColorSpace.java), [ColorSpace.Named](https://developer.android.com/reference/android/graphics/ColorSpace.Named), [CSS Color 4](https://www.w3.org/TR/css-color-4/). The registry describes public platform API identifiers, not runtime availability on every device.

## Validation

```sh
python3 -m unittest discover -s tests -p 'test_color*.py' -v
```

Run existing full Python test suite and skill contract validation before promotion; fixture ZIPs are not real-device or compiled resource validation. Test real authorized APKs and inspect actual launcher rendering separately when available and explicitly requested. No emulator or Android build is needed for these static tools.
