# Android Principal Engineer 5.0.0

Independent Agent Skill for new Android applications, maintenance, modernization and defensive security review of existing applications. Use with a compatible agent runtime. Copy the complete `android-principal-engineer` directory into `~/.agents/skills/` (Codex) or `~/.claude/skills/` (Claude Code), according to runtime configuration. Keep references, scripts and templates together.

## Generate a project (no compilation)

```sh
python3 scripts/create_project.py --output ./my-app --app-name 'My App' --application-id com.example.myapp
```

The generator creates a complete native Kotlin sample with a persistent counter, localized resources and unit tests. It does not implement an unspecified product. Adapt it to the requested features before delivery. No Android SDK or network access is used by the generator. The starter pins AGP 8.13.2, Kotlin 2.2.21, Gradle 8.13, JDK 17 and API 36 (minimum 24), a compatibility baseline rather than a claim of latest versions. Gradle is provisioned by CI when a wrapper is absent. If a wrapper is committed, verify its JAR and distribution before running it. Review versions when required.

## Release
Read `references/github-actions.md` and the generated project's README. Only a manually dispatched, reviewed default-branch GitHub Actions run may build Android. Its only delivered Android package is `app-release.apk`; a one-day encrypted CMS handoff transfers the unsigned bytes to a separate protected signing runner. No local Android build instructions are provided. User-facing communication is Spanish; source and skill documentation are English.

## Local tooling tests

```sh
python3 -m unittest discover -s tests -v
```

These tests cover generation and release validation logic, not Android execution. See `tests/validation.md`.

## Maintain or audit an existing project (no Android compilation)

Use `references/existing-apps.md` and `references/security-audit.md`. Create a writable report directory outside the target tree, then run:

```sh
python3 scripts/audit.py inventory /path/to/repo --output /path/to/reports/before.json
python3 scripts/audit.py inspect-apk /path/to/existing.apk
```

After editing, generate a fresh inventory with a new output filename. Compare with `python3 scripts/audit.py compare BEFORE AFTER`. For a security audit, update the ledger coverage decisions and create the findings array using the documented record format; validate with `python3 scripts/audit.py validate LEDGER FINDINGS --root TARGET`. The Python tooling requires Python 3.11+ and reads a quiescent checkout; it is not a sandbox or automated vulnerability scanner. See `SOURCES.md` for upstream inspiration. Remove the previous APK Creator from active skill directories to avoid duplicate routing. The fork-specific Principal Engineer skill can coexist, with this skill handling Android creation and maintenance.

## Distribution and compute economy
Read `references/distribution.md` and `references/ci-economy.md`. Use the listing template and `scripts/store_ready.py --help` to prepare a reviewed release without rebuilding. The starter enables Gradle caching, skips already-installed SDK components and uses seven-day APK artifact retention. No store is automatically contacted or published.

## Version 3 tools

Read `references/automation-v3.md`, `references/advanced-engineering.md` and `references/supply-chain.md` for exact commands and limits. The optional Compose starter is generated using `--ui compose`. `scripts/engine.py --help` lists read-only commands, including GitHub artifact verification, pre-dispatch planning and metric comparison. `scripts/supply_chain.py --help` explains Maven SBOM and opt-in OSV requests. Install a current trusted Pillow version in a local tooling virtual environment for store image checks and local tests; this is not an Android build. Agent role profiles and scenarios are under `agents/` and `evals/`. No independent agent run has been performed.

## Version 4 operational control

Read [operational control](references/operational-v4.md) and [GitHub Actions release setup](references/github-actions.md). `scripts/controller.py` adds state recovery, exact-commit budget planning, authorized guarded dispatch, reconciliation, and combined APK verification. `scripts/release_manager.py` adds version/signer checks and authenticated store preflight; `scripts/performance.py` compares repeated samples and can read PSS of an already running app on an authorized device. `scripts/dependency_graph.py` consumes the actual release runtime inventory printed by CI. `scripts/installer.py` installs a complete skill without overwriting. The two-runner workflow needs a distinct transport certificate and secret before it can run. No private key is included. The templates remain native Kotlin and Compose. Cross-platform guides are provided but not full tested scaffolds.

## Version 5 offline quality tools

Run `python3 scripts/quality_engine.py --help`. See [quality engineering tools](references/quality-v5.md) for examples, input contracts and limits. It includes contrast-aware color token export, sample adaptive icons, offline interactive UI previews, motion review, SQLite plan/schema review, task DAG planning, evidence mapping, diagnostic classification, Git tree comparison, duration forecasts, APK size and frame summary analysis, agent-evaluation record scoring, Mermaid diagrams and an escaped local HTML dashboard. Use `templates/quality/` as example input only; replace values with actual requirements and measurements. The safety guard is advisory, the task scheduler does not spawn agents, and cross-commit fingerprints never override the existing controller. The protected two-runner release pipeline remains unchanged; no Android compilation occurs locally. See `tests/validation.md` for the verified scope.
