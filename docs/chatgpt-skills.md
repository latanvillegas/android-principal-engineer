# Single ZIP for ChatGPT Skills

ChatGPT Skills and the native AntiGem MCP plugin are distinct formats. Do not upload the AntiGem plugin ZIP to the ChatGPT Skills uploader. This adapter exports one top-level android-principal-engineer directory with one SKILL.md, thirteen internal specialist guides, 25 role profiles and the shared core. The specialists are not independently registered ChatGPT skills. Python scripts and templates are included for use only where the runtime supports them and the user authorizes their execution.

From a complete reviewed source checkout:

```sh
python3 scripts/export_chatgpt.py "$HOME/android-principal-engineer-chatgpt-v10.1.0-candidate.zip"
```

The exporter checks inventory, file paths, ZIP CRC and exact bytes, uses deterministic ordering/timestamps and refuses overwrite. Upload the resulting ZIP at https://chatgpt.com/skills using Add → Upload from your computer. ChatGPT scans uploaded skills; archive verification does not guarantee acceptance or that the hosted environment has Android SDK, Gradle, local MCP or shell access.

Test a non-build task first: request the internal specialist inventory, the default PRODUCTION profile, and the resource-discovery guide. Verify the answer is grounded in the bundled contract. Do not assume independent subagents or automatic external installation.

A successful GitHub Actions Skill Python validation run can contain a downloadable artifact named android-principal-engineer-chatgpt, wrapping the single import ZIP and its SHA-256 file. Extract that outer Actions artifact; upload only the inner commit-named `android-principal-engineer-chatgpt-v10.1.0-dev-<commit>.zip`. CI artifacts expire according to repository retention. Use the inner import ZIP from the matching stable release when available, not the outer CI artifact. Previously published tags and assets remain unchanged. Structural validation alone does not establish acceptance by the ChatGPT web importer. On 2026-12-12 the owner reported successful import and actual Python routing/guide access for the v10.1.0 implementation candidate; see [exact evidence and limits](v10.1-candidate-validation.md). One registered host skill contains thirteen internal modules, not thirteen separately registered host skills.

References: https://help.openai.com/en/articles/20001066-skills-in-chatgpt and https://developers.openai.com/api/docs/guides/tools-skills (single top-level folder convention from the API; ChatGPT web import must be tested separately).
