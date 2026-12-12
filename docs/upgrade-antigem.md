# v7.1: local skill upgrades and AntiGem

## Safe local update

Use only a complete reviewed source checkout and close/reload any active agent that could read or change the directories. No automatic network downloads. The existing installer remains unchanged and refuses overwrite. For an explicit update:

```sh
python3 scripts/skill_update.py codex --base "$HOME"
```

Supported runtimes match installer.py. The updater checks installed identities and versions, refuses same-version updates, downgrades, unknown same-name directories and symlinked installation paths, stages all recognized installed modules and retains full previous directories outside discovery in BASE/.ape-backups. Unrelated or missing skills are not changed. Local edits remain in the previous directories, not automatically merged into new policy files. Review them before manual reuse. The updater assumes an exclusive trusted filesystem; do not run concurrent installation/update processes. The generated update.json records previous versions and status. On ordinary failures the updater rolls back renames, retaining the backup. It is not a cross-filesystem atomic transaction or power-loss guarantee. If interrupted, inspect the journal and previous/staged/failed-new directories before retrying; preserve all files. A stale .ape-update-lock-RUNTIME requires manual inspection. To restore a completed update, close the agent, move the exact updated directories to a new backup outside discovery, and move the corresponding previous directories back. Never delete unrelated skills or merge different shared core versions. Runtime discovery is verified separately.

## Repair an unreleased candidate

After reviewing and pinning the new source commit, close the active agent. An explicitly requested same-version repair of an unreleased candidate uses `python3 scripts/skill_update.py codex --base "$HOME" --repair-candidate`. It uses the existing staged replacement and backup mechanism; ordinary updates still reject the same version, and repairs never permit downgrades. Verify `python3 "$HOME/.agents/skills/android-principal-engineer/scripts/toolchain_contract.py"` after repair. Installed skills retain the two repository workflow files needed for static toolchain verification; these are not activated by the installer. Verify the native plugin separately by its manifest ID and version, not by its storage folder name.

## Native AntiGem plugin

AntiGem SDK documents a skills-only plugin with manifest.json, skills/NAME.md and optional skills/NAME/ detail files. The exporter creates this exact layout, with thirteen Markdown guides, canonical module instructions and shared Markdown policies/references/roles. No worker, host permissions, automatic shell execution or external API credentials. The plugin is a guide bundle, not a Python runtime or complete project generator. The existing terminal tools and a reviewed full checkout are needed for optional scripts/templates. The adapter uses get_skills, get_skill and get_skill_file as documented in the SDK.

```sh
python3 scripts/export_antigem.py "$HOME/android-principal-engineer-antigem-v10.1.0-candidate.zip"
```

In AntiGem use Settings → Custom AntiGem Plugins → Install ZIP, then /plu: to choose the plugin and its skill. If using the MCP preset, select the installed plugin. Verify that thirteen skills and their detail files are actually visible; test a non-build research task and only then claim host compatibility. Use the verified release snapshot for the stable package. If replacing a test plugin with the same displayed version, explicitly select update in AntiGem; verify the plugin ID and guides. Do not register duplicate copies unless deliberately testing. AntiGem SDK references: https://github.com/SantoshKurmi/antigem/blob/standalone/extension_docs/skills.md and https://github.com/SantoshKurmi/antigem/blob/standalone/extension_docs/README.md . Reviewed on 2026-12-03; phone import and all three built-in MCP tools were confirmed by user-provided AntiGem/Codex 0.172.0 logs on 2026-12-03, along with the upgrade of all thirteen local modules and retained backup.

## v10.1.0 observed host integration (2026-12-12)

The owner reported successful native plugin import and actual `get_skills`, `get_skill`, and `get_skill_file` calls for implementation candidate `b372b2677e80311b37dd3ecbf38116aa6332d542`. The plugin has zero custom worker tools by design; the host exposes the generic guide-reading MCP tools. Updating the plugin ZIP does not upgrade the independent local `.agents/skills` installation. The owner separately reported a successful staged Codex upgrade from v9.0.0 to v10.1.0 with thirteen retained backups, 3,549 matching files and thirteen discovered skills. OpenCode 2.4.2 successfully invoked native skills and used the local router; Antigravity CLI 2.38.0 demonstrated native discovery and basic CLI access. No extra runtime-specific installer is required for the observed shared directory. An endpoint responding over loopback does not establish that its tools are registered in a particular client; select the actual plugin in the client's MCP configuration and test native calls separately. See [exact evidence and limits](v10.1-candidate-validation.md). These are reported observations, not independent device access or comparative certification.

## Codex MCP troubleshooting (observed on AntiGem, 2026-12-03)

Use the app's custom-plugin MCP chooser for Android Principal Engineer. If it does not persist the connection, inspect only TOML section headings, not tokens or auth.json. Close the client before editing and retain a private backup. The installed plugin ID is android-principal-engineer; its folder name need not match. The observed device endpoint was http://127.0.0.1:8867/mcp?extension=android-principal-engineer; derive the actual loopback host/port and X-Device-Id from a working local AntiGem connection rather than hardcoding them. Preserve the header privately. In Codex use the local server alias extension_android_principal_engineer (underscores); URL retains the plugin ID's hyphens. Run codex mcp list and then /mcp in a fresh CLI session. A connected listing is not proof that the model sees the tools.

The device initially showed connected (3 tools) while the model reported no tools. Renaming the alias alone did not solve it. Two temporary diagnostics were proposed for Codex 0.172.0:

```sh
codex -c 'features.code_mode.direct_only_tool_namespaces=["mcp__extension_android_principal_engineer"]'
codex -c 'features.code_mode_tool_search=true'
```

Use one at a time, only if supported by the installed client's configuration schema. The user subsequently demonstrated all three successful MCP calls, but did not identify which startup override was used. Neither override is established as the necessary fix; do not force either into persistent configuration. For direct diagnosis use the documented JSON-RPC POST initialize, tools/list and tools/call with the actual loopback URL and existing private header, without logging secrets. Test get_skills (13 names), get_skill(android-resource-discovery), get_skill_file(android-resource-discovery, policies/multi-skill-contract.md). If the model cannot discover tools but direct calls work, report the client limitation and use local Agent Skills as fallback. No changes to app permissions, credentials or repository required.
