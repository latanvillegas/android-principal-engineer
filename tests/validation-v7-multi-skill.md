# Validation — v7.0.0-draft Multi-Skill

Baseline: provided `android-principal-engineer-v7-draft-refined.zip` (229 files, 214 inherited tests); last released version recorded in the input: 6.1.2. Target is an unpublished 7.0.0-draft because the default install layout changes from one folder to twelve; `--legacy` preserves the prior layout.

## Executed locally

- `python -m unittest discover -s tests -v`: 226 tests, 226 passed, including all 214 inherited tests and 12 new modular tests. No skips or failures reported.
- Verified twelve unique modular manifests (name, description, metadata), all 25 existing role profiles assigned once, shared paths present, original mandatory policy phrases retained.
- Tested routing for all four profiles and all three environment categories; missing named runner and invalid profile/domain/environment rejected. Changes add testing; requested/required build adds testing and build-release. Output is PLAN_ONLY.
- Materialized twelve standalone folders with exactly one SKILL.md each; tested selective installation, sibling and local fallback instruction resolution, no overwrite, collision preflight, rollback after injected ordinary failure, unsafe target rejection and legacy reinstall.
- Executed installed SVG auditor against a bounded fixture and generated an Android project using installed templates. These are offline tool checks, not rendered asset certification or actual Android compilation.
- Compared source files to supplied refined ZIP: all original files retained; existing application templates, CI workflows, engines, role profiles and existing policy files unchanged. Root entry, installer and documentation updated; new modular common policy and manifests added.

## Not executed

Live Codex/Claude Code/Copilot skill registration or invocation, agent behavior evaluations, external resource discovery verification, real Android compilation, production APK signing, authorized device tests, GitHub release/tag creation and publication. No claim of context/token savings without measurement. The local filesystem tests do not establish host registration, execution or runtime behavior. The installer uses trusted paths and is not an enforcement sandbox; no guarantee against concurrent hostile filesystem changes or abrupt termination. No license added because the source did not include a LICENSE file.
