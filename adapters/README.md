# Runtime installation (v7)
Run the installer from the complete source repository with Python 3.11+; it installs thirteen self-contained Skill folders by default. `--base` must be an existing trusted directory outside the source. No installed folder is overwritten. Back up and explicitly move old installations first. Do not install legacy and modular orchestrators into the same destination.

| Runtime | Command | Destination relative to base |
|---|---|---|
| Codex | `python3 scripts/installer.py codex --base "$HOME"` | `.agents/skills/` |
| Claude Code | `python3 scripts/installer.py claude-code --base "$HOME"` | `.claude/skills/` |
| Copilot (project) | `python3 scripts/installer.py copilot --base /path/to/repository` | `.github/skills/` |
| Portable | `python3 scripts/installer.py portable --base /path/to/export` | `skills/` |

Repeat `--skill android-ui-ux --skill android-branding` to install only named modules. `--legacy` retains the monolithic entry point instead. For other compatible runtimes import the materialized individual folders, not the raw source modules. See [migration and packaging](../docs/multi-skill.md). No external dependencies are installed or agent configuration changed. Tools/subagents require actual runtime permissions and capabilities; a discovered folder is not proof of activation. Avoid concurrent installations into the same destination. Python engines may require the existing optional dependencies documented in README.

For the v7.1 development branch, see [local upgrades and native AntiGem plugin export](../docs/upgrade-antigem.md). The existing installer still refuses overwrites.
