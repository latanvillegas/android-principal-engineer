# v7.1 development: local skill upgrades and AntiGem

## Safe local update

Use only a complete reviewed source checkout and close/reload any active agent that could read or change the directories. No automatic network downloads. The existing installer remains unchanged and refuses overwrite. For an explicit update:

```sh
python3 scripts/skill_update.py codex --base "$HOME"
```

Supported runtimes match installer.py. The updater checks installed identities and versions, refuses same-version updates, downgrades, unknown same-name directories and symlinked installation paths, stages all recognized installed modules and retains full previous directories outside discovery in BASE/.ape-backups. Unrelated or missing skills are not changed. Local edits remain in the previous directories, not automatically merged into new policy files. Review them before manual reuse. The updater assumes an exclusive trusted filesystem; do not run concurrent installation/update processes. The generated update.json records previous versions and status. On ordinary failures the updater rolls back renames, retaining the backup. It is not a cross-filesystem atomic transaction or power-loss guarantee. If interrupted, inspect the journal and previous/staged/failed-new directories before retrying; preserve all files. A stale .ape-update-lock-RUNTIME requires manual inspection. To restore a completed update, close the agent, move the exact updated directories to a new backup outside discovery, and move the corresponding previous directories back. Never delete unrelated skills or merge different shared core versions. Runtime discovery is verified separately.

## Native AntiGem plugin

AntiGem SDK documents a skills-only plugin with manifest.json, skills/NAME.md and optional skills/NAME/ detail files. The exporter creates this exact layout, with thirteen Markdown guides, canonical module instructions and shared Markdown policies/references/roles. No worker, host permissions, automatic shell execution or external API credentials. The plugin is a guide bundle, not a Python runtime or complete project generator. The existing terminal tools and a reviewed full checkout are needed for optional scripts/templates. The adapter uses get_skills, get_skill and get_skill_file as documented in the SDK.

```sh
python3 scripts/export_antigem.py "$HOME/android-principal-engineer-antigem-draft.zip"
```

In AntiGem use Settings → Custom AntiGem Plugins → Install ZIP, then /plu: to choose the plugin and its skill. If using the MCP preset, select the installed plugin. Verify that thirteen skills and their detail files are actually visible; test a non-build research task and only then claim host compatibility. Keep draft artifacts distinct from stable installs; do not register duplicate copies unless deliberately testing. AntiGem SDK references: https://github.com/SantoshKurmi/antigem/blob/standalone/extension_docs/skills.md and https://github.com/SantoshKurmi/antigem/blob/standalone/extension_docs/README.md . Reviewed on 2026-12-03; actual phone import not yet verified.
