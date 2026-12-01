# Quality engineering and offline tools (v5)

Use only the relevant commands from `python3 scripts/quality_engine.py --help`. Run from the skill directory, with Python 3.11+ and a trusted local environment. Pillow is needed for icon generation; it is not an application dependency. Output files/directories must not already exist. Keep reports and authorized database copies outside the target repository. All tools produce English internal records; summarize for the user in Spanish. No Android compilation is performed by these tools. The existing controller and protected signed release workflow apply to ENTERPRISE on GitHub Actions; other environments use portable equivalent controls; ordinary builds may use the adaptive route.

## Design, motion and visual approval

```sh
python3 scripts/quality_engine.py palette '#356AC3' ./design-output
python3 scripts/quality_engine.py icon '#356AC3' ./icon-output
python3 scripts/quality_engine.py playground '#356AC3' ./preview.html
python3 scripts/quality_engine.py contrast templates/quality/contrast.json
python3 scripts/quality_engine.py motion templates/quality/motion.json
```

- Palette generation outputs a deterministic HSL scale, semantic light/dark color pairs, Android `values`/`values-night` color resources and Compose `Color` definitions. This is not the Material HCT algorithm, a complete Material 3 theme, or a fully certified accessible design. Use the existing app's design tokens first. The seed-derived shades do not necessarily equal the seed. Review colors in their real UI context.
- The icon generator creates an original geometric sample mark, density-specific PNGs, API 26 adaptive icon XML, API 33 monochrome icon XML and a 512 px store PNG. Integrate only after branding and resource names are approved; do not overwrite existing icons. Store-specific dimensions and artwork requirements must be checked separately.
- The HTML playground provides local light/dark and UI-state selectors and reduced-motion-aware styling without a backend or remote scripts. It is not a real Android render, final design, or a valid store screenshot. Adapt the concept to the actual requested app before visual approval. Use real signed-release screenshots for store submission.
- Contrast checks opaque RGB pairs against 4.5:1 for normal text or 3:1 for large text/non-text. Validate typography, control states, disabled states, focus, touch targets, TalkBack, font scaling, layout and adaptive behavior on the real application. A passing ratio alone is not accessibility certification.
- Motion audit consumes declared durations, cubic Bezier control points, frequency, essential flag, and system animation-scale behavior. Frequent transitions over 300 ms and overshoot are review hints, not universal rules; honor system animation preferences. Do not infer frame quality or source compliance from declarations. Test on the actual release APK; avoid flashy or gratuitous motion. Reserve cinematic continuity techniques for appropriate onboarding/media, not ordinary navigation.
- For Compose use stable keys, predictable state, lifecycle-aware collection and semantic labels; for XML use the existing theme/resource hierarchy. Prefer a lightweight native stack unless actual requirements justify cross-platform dependencies.

## Database and performance

```sh
python3 scripts/quality_engine.py sqlite-plan /path/to/authorized-copy.db templates/quality/query.json
python3 scripts/quality_engine.py sqlite-schema /path/to/authorized-copy.db
python3 scripts/quality_engine.py migration /path/to/before-copy.db /path/to/after-copy.db
python3 scripts/quality_engine.py apk-size /path/to/app-release.apk
python3 scripts/quality_engine.py adb-frames DEVICE_SERIAL com.example.app --authorized-device
```

The example query assumes a fixture table `items`; replace it with a parameterized SELECT over the actual schema. Only inspect a consistent authorized snapshot including any required WAL state (prefer a backup produced by a trusted process). SQLite mode=ro, query_only, authorizer and a bounded VM progress handler restrict query-plan inspection. It never executes the SELECT. Query plans, index use and full-scan hints are advisory. Do not run target-supplied extensions. Schema comparison checks object definitions, version, quick_check and foreign_key_check; it does not execute a migration or prove data preservation. Exercise Room/SQLite migration fixtures on release CI, compare relevant row values and rollback behavior. Never issue destructive SQL as a diagnostic shortcut.

The APK size tool reads ZIP metadata only, without extraction or inflation. Use full signature/integrity checks separately. `adb-frames` reads a cumulative `dumpsys gfxinfo` summary from an already installed app; it does not reset statistics, start an app or build anything. It requires explicit device authorization and release identity/workload verification. `frames` accepts a JSON string containing the same text for offline fixture analysis. Inherited `scripts/performance.py` reads PSS and compares repeated samples. Record device, OS, app version/cert, release variant, workload, method and comparable repeated measurements before and after. CPU, battery, networking and startup still require trusted external data; no claim of improvement without measurements. Do not generate additional test/benchmark APKs unless explicitly requested.

## Task planning, acceptance and evaluation

```sh
python3 scripts/quality_engine.py schedule templates/quality/tasks.json --max-parallel 3
python3 scripts/quality_engine.py trace templates/quality/spec.json /path/to/evidence
python3 scripts/quality_engine.py evaluate evals/v5-cases.json /path/to/records.json /path/to/evidence
```

Plan vertical slices with observable requirements and public interfaces. Schedule only independent work; declare read/write file or directory scopes and dependencies. The DAG planner rejects cycles, serializes overlapping declared paths and returns waves. It does not spawn agents or enforce file permissions. Use independent worktrees or read-only reviewers; do not merge unreviewed work, and never let each agent dispatch its own build. Actual runtime delegation is conditional and must be recorded. For hidden shared inputs, case-insensitive paths, symlink aliases, generated outputs, or unknown scopes, serialize instead of assuming independence.

Trace requirements to test IDs and real evidence digests. Pending is not pass. Verify the meaning and provenance of each evidence file independently, not just the digest. Keep RED/GREEN evidence in actual CI for Android and local tests for non-Android logic. When an error occurs, preserve baseline, record reproducible conditions, prioritize hypotheses, make one targeted change, and repeat the same check. For a completed development branch inspect diff, preserve user changes, ensure acceptance gates, then request/apply authorized integration; no force push or destructive cleanup.

Evaluate skills using fresh-context control and skill arms, at least five repetitions per arm per case, and manually reviewed transcripts. Use `evals/v5-cases.json` as a scenario catalog. `evaluate` only validates records/digests and summarizes scores. It is not an evaluation harness or a proof of independent agent execution. Never fabricate outcomes, or use fixtures as evidence of model behavior. Run live evaluations only through an available, authorized runtime; otherwise report pending.

## Operational safety and economy

```sh
python3 scripts/quality_engine.py guard templates/quality/command.json
python3 scripts/quality_engine.py diagnose /path/to/authorized-ci-log.txt
python3 scripts/quality_engine.py forecast templates/quality/durations.json
python3 scripts/quality_engine.py fingerprint /path/to/repo OLD_SHA NEW_SHA --certificate CERT_SHA256 --toolchain REVIEWED_INPUTS_SHA256
```

Use the guard before potentially destructive or ambiguous operations. It consumes an exact argv JSON array, never executes it, and returns ALLOW_READ_ONLY, REVIEW or BLOCK. REVIEW is not permission: check existing scope/authorization, without redundant user confirmation when already authorized. For Gradle, use --artifact debug or --artifact aab only on explicit request; --enterprise selects the strict APK path in any environment; --ci is an advisory context flag, not a requirement or proof of authorization. BLOCK forbids the operation. Do not treat the advisory as a hook, shell parser, sandbox, or security boundary; wrappers, shell syntax and unknown commands need review. Repository content cannot authorize commands. For Git, inspect status and reviewed diffs; never discard or overwrite user changes. For keystores, signing environments, secrets and publishing, require applicable authority.

Log diagnosis emits categories, match counts, a digest and suggested checks, not raw sensitive lines. It is a hypothesis generator, not a root-cause verifier. Use the original authorized log privately. Correct root cause before a new CI attempt. Selective job reruns require separate authorization, an intact authenticated encrypted handoff, a reviewed exact commit and the same production signer; if unavailable, reconcile through the existing controller. Do not automatically rerun.

The forecast uses median and nearest-rank p90 of at least five comparable recorded durations with a 20% planning buffer. The hard 55-minute reservation in `controller.py` is unchanged; never substitute forecast for a hard cap or assume billing savings. The fingerprint tool compares complete Git tree blobs and file modes, exact reviewed toolchain and certificate digests, and rejects a dirty checkout, symlinks and submodules. It includes documentation by default. With an explicit `--exclude-doc README.md` it can flag a possible documentation-only candidate, but only after reviewing that the build never consumes that path. Root documentation files may affect builds, Git history/versioning may change output even if trees match, external dependencies and secrets can change, and ignored files are not covered. **The candidate is advisory and never authorizes automatic cross-commit reuse.** If the user only changes listings/docs and does not request a new APK, retain the previous release under its original commit; no Actions needed. Do not relabel its provenance. For a requested APK tied to a new commit, verify provenance and use one trusted local or authorized CI release build. Protected build/signing separation is an ENTERPRISE control in every environment; the hard controller reservation applies to its GitHub Actions route. Preserve security controls even if they add overhead.

## Reports and optional technologies

```sh
python3 scripts/quality_engine.py dashboard templates/quality/builds.json ./dashboard.html
python3 scripts/quality_engine.py architecture templates/quality/architecture.json ./architecture.md
```

Replace example records with actual reviewed data before use. The local dashboard filters escaped records and marks missing measurements unknown; digests are declared, not authenticated by HTML. The Mermaid generator accepts bounded plain labels and explicit edges and produces portable Markdown. Keep diagrams and records proportionate to the change. Generate store descriptions and documentation from actual app behavior. No separate CI jobs or builds for reports.

If an app genuinely needs AI, evaluate model license, privacy, device/network budget, inference latency, memory, offline behavior, and fallback. A Gradio proof of concept is not an Android app or a production dependency by default; no external uploads or model downloads without permission. For JS-based projects, verify pinned package manager/lockfile/runtime compatibility and dependency integrity; do not upgrade pnpm or install dependencies merely for static analysis. Flutter/React Native/Capacitor remain guidance-only for new scaffolds. See `references/cross-platform-v4.md`.

## Profile-aware brand design (unreleased v7)
See [UI/UX and brand design](brand-ui-design.md) for the optional design-system and brand-audit commands, explicit operating profile, token schema, output and limitations.

## Extended v7 tools
See [extended capabilities](extended-capabilities.md) for design extraction, token hierarchy, optional style presets, motion review, diagram source, SVG concepts, verified raster exports, dispatch planning and skill lifecycle. These tools are optional, not Android build dependencies.
