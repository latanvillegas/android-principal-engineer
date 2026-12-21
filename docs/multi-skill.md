# Android Principal Engineer v11.1.0 (unreleased candidate)

## Architecture and migration

The source is one repository with thirteen canonical modular `skills/<name>/SKILL.md` files. Root `SKILL.md` is retained as the legacy compatibility entry and canonical version metadata for this snapshot (11.1.0); it has the same name as the modular orchestrator, not an additional skill. Do not expose both to the same runtime. Install using the source installer rather than copying raw module directories: the latter intentionally reference the shared root and are not standalone. The installer materializes complete standalone folders with a single discoverable SKILL.md each, shared resources and non-discoverable fallback instruction guides. No new external tool dependency or runtime hook is required. Common payload is copied into each installed folder to avoid fragile symlinks, cross-folder dependencies, and runtime-specific lookup assumptions. In the source there is one canonical copy of policies, roles, scripts, engines and templates. Disk duplication in installed packages is intentional; it does not require loading the duplicated resources into context. Rebuild packages from the same reviewed source when updating; do not modify individual shared copies independently.

| Skill | Domain |
|---|---|
| android-principal-engineer | Orchestration, resource discovery, multi-domain coordination |
| android-architecture | Architecture, ADRs, reuse-first engineering |
| android-development | Native Kotlin/Java, Compose/XML, SDK compatibility |
| android-ui-ux | UI/UX, accessibility, motion, design system |
| android-branding | Original identity, SVG, adaptive icons |
| android-data-network | Persistence, migrations, API/network integration |
| android-security | Defensive audit, authorized APK review and supply chain |
| android-performance | Performance analysis and measurement |
| android-testing | Debugging, QA, tests, code review |
| android-build-release | Gradle, CI, signing, APK release and recovery |
| android-cross-platform | Flutter, React Native, native integration |
| android-product | Requirements, documentation, billing and distribution |
| android-resource-discovery | Public repositories, external skills, reuse and source review |

The manifest is `references/multi-skill-manifest.json`. All 25 existing role profiles have exactly one owning domain; branding and resource discovery use their dedicated workflows and shared references. Specialists may read other relevant role guidance. All modules inherit PRODUCTION by default, explicit conversation overrides, an environment resolved only for compilation, and release, evidence, safety, authorization and no-emulator policies. The router accepts task-derived domain identifiers, not a new conversation selector. `--changes` adds testing; `--build` adds testing/build-release; a route is only a plan and cannot authorize any operation. The host model interprets the user's task and chooses domain identifiers. No natural-language classifier or live agent dispatcher is claimed. Carry the active profile and resolved environment (if any) on handoffs; use PRODUCTION when no explicit profile is available and keep the environment unresolved for non-build work. A matching sibling or source guide on disk is not proof of runtime registration. Fallback guides are available when a specialist is not separately installed; read the selected guide as a reference, not as a claimed spawned agent.

## Install

From the extracted source root:

```sh
python3 scripts/installer.py codex --base "$HOME"
python3 scripts/installer.py claude-code --base "$HOME"
python3 scripts/installer.py copilot --base /path/to/target-repository
```

Select one appropriate runtime, not all three unless wanted. For Windows PowerShell use `$HOME` and `python` if that is the local Python command. For a fresh portable export create an empty trusted folder and run:

```sh
mkdir -p /tmp/ape-v7-export
python3 scripts/installer.py portable --base /tmp/ape-v7-export
```

For a selective installation on a fresh target:

```sh
python3 scripts/installer.py codex --base "$HOME" --skill android-ui-ux --skill android-branding
```

Back up any old destination and move it outside the host's skill discovery paths before migrating. The installer preflights all targets, rejects existing destinations and rolls back directories created by the current invocation on ordinary installation failure. It does not modify existing targets, settings or credentials. Use a trusted target and avoid concurrent changes to its directory tree. If interrupted by power loss or process termination, inspect the target before retrying. To return to legacy, explicitly remove/move the installed modules and run `python3 scripts/installer.py codex --base "$HOME" --legacy`. Do not mix the two architectures in one discovery scope. Host versions and permissions vary; confirm runtime discovery and actual invocation separately.

## Route and verify

```sh
python3 scripts/multi_skill.py list
python3 scripts/multi_skill.py route ui-ux branding --changes
python3 scripts/multi_skill.py route development security --profile PRODUCTION --environment 'GITHUB ACTIONS' --changes --build
python3 -m unittest discover -s tests -v
```

Use the active profile and authorized environment, not example values. A route with no environment can plan work including build-release, but reports that a build environment must be resolved before execution. Named OTHER CI/CLOUD also requires `--runner`. For static advice do not add `--build` or `--changes` unless warranted. Example invocations may use a single specialist directly by name or the orchestrator for an end-to-end task. Real Android compilation, signer identity, device behavior, host activation and independent subagent execution are separate verification activities, not established by Python tests. Verify the matching GitHub release and checksum before treating a source snapshot as published.

See [external discovery](../references/external-discovery.md) for optional catalog and authenticated public repository metadata search. No mandatory additional dependencies.

## v7.1 upgrades and resource intelligence

See [safe upgrades and AntiGem](upgrade-antigem.md) and [resource intelligence](../references/resource-intelligence.md). The preceding published baseline for v11.1.0 is 11.0.0. See [candidate validation](v11.1-candidate-validation.md) for compatibility and release gates and [historical v10.1 validation](v10.1-candidate-validation.md) for previous runtime observations. Codex, Antigravity CLI and OpenCode in the observed AntiGem environment share `.agents/skills/`; native discovery and invocation were verified for Codex and OpenCode, with basic discovery and CLI access verified for Antigravity. This does not establish universal compatibility or require additional installer destinations. Verify publication separately.
