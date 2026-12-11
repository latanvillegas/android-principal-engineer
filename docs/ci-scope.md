# Scope-aware CI for the skill repository

These workflows validate the framework, not the application APK workflows it generates. DEV_FIRST, persistent preview signing, one APK producer and explicit stable publication remain unchanged.

| Check | dev push / PR | reviewed main push / full manual validation |
| --- | --- | --- |
| Python suite | Code, contract, template, test or dependency changes | Full |
| Bandit / Semgrep | Relevant code, workflow or security changes on trusted branches | Full on trusted main |
| ChatGPT ZIP | Installed package inputs change | Full |
| AntiGem and portable ZIP | Explicit manual packages/full or new target version | Full |
| Evaluation plan | Explicit manual evaluation/full | Full |
| Python advisory audit | Dependency inputs, audit tooling or new target version on trusted branches | Full |
| Native / Compose APK smoke | Android template, shared generator or build dependency changes | Full when integration workflow is triggered; run full manually before publication |
| Maven advisory audit | Android dependency inputs or inventory tooling change on trusted branches | Full in full integration |
| Live provider checks | Provider-related changes | Full in full integration |

Use Actions → Skill Python validation → Run workflow: `mode` = full, tests, security, chatgpt, packages, dependencies or evaluation. This selects framework tasks; it never publishes a release. Run Real integration validation manually for full APK/provider verification and Maven inventory, or its existing explicitly scoped diagnostic options. Separate portable runtime and artifact lifecycle checks remain available. Never equate a skipped job with passed evidence. New releases require exact-commit or explicitly approved unchanged-scope evidence and independent authorization; no automatic tag, prerelease or publication is introduced.

The shared Bash classifier compares the checked-out commit with the event base using NUL-delimited paths, including deletions. Missing base triggers conservative validation (no optional dev export/evaluation). The classifier's self-test checks representative change categories. Full manual validation overrides automatic scope. Scan exception hashes, reviewed findings, action pins, secret restrictions and signing gates remain unchanged. GitHub path filters can be subject to diff limits; use full manual validation for release readiness.

A change of target_version in the canonical multi-skill manifest on dev is explicit candidate preparation: select all three packages, Python/SAST/SCA, Android smoke and live providers on that push. It does not select comparative evaluation or public Build Scan. Ordinary edits to the manifest that do not change target_version keep normal scope. Review actual gate evidence before publication; a CI success is not sufficient for host or licensing acceptance.
