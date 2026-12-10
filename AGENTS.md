# Repository instructions
Use SKILL.md, policies/profile-selection.md, policies/build-environment-selection.md and policies/release-contract.md. Start immediately with PRODUCTION by default; honor explicit profile choices and retain them. Resolve an authorized compatible build environment only for Android compilation or Gradle checks. Use previously authorized alternatives only within explicit constraints; do not transfer source or credentials without permission. Default to one signed verified release APK, using trusted local tooling or authorized CI. Debug/AAB/other formats require explicit per-task request. Enterprise CMS and controller are optional unless required by target policy. Preserve user changes, signing identity, data and authorization boundaries. Use recent mutually compatible stable versions. Never fabricate results or expose credentials. Review scripts and tests before modifying this skill. Python tooling tests do not compile Android. Internal records and code are English; communicate in Spanish.


Never build, package, download, install, configure, create, boot or launch an Android emulator or system image as part of app engineering or compilation. This applies to every profile, agent runtime and selected build environment. No emulator prerequisite or automatic emulator workflow. Device/runtime tests are separate, only when expressly requested and using an already available authorized device; report unexecuted checks honestly. A mandatory conflicting project policy must be reported, not silently bypassed.


For successful GitHub release workflows, leave exactly one downloadable artifact named app-release-apk, containing only app-release.apk. The protected ENTERPRISE path may temporarily upload an encrypted CMS handoff, retained for recovery on signing failure; after verified final upload, remove only that run's transfer by its immutable ID and verify the sole final artifact. Use repository-default final artifact retention (retention-days: 0). Pin compatible stable actions with verified actual runtime (Node.js 24 where applicable); resolve actionable annotations, never hide them. If cleanup cannot be verified, report failure, preserve the signed artifact and recover cleanup only. Never rebuild solely for cleanup.

Use references/principal-refinement.md for lean implementation, Android-specific visual/identity review and evidence-first Spanish communication. Preserve authorization and evidence requirements.

## Default Git workflow
DEV_FIRST: dev is the sole default working branch. Reuse dev or create it from the exact reviewed main commit if absent; preserve existing work. Never create another branch without explicit user request. Main is read-only for bootstrap/comparison unless the user expressly authorizes a particular production operation. Recommend promotion only when dev is ready, and wait; never automatically open a promotion PR, merge, push to main, enable auto-merge, tag or publish. Opening a PR is not merge authorization. Follow policies/git-branch-policy.md, including when maintaining this repository.

## Modular v7 source maintenance
The thirteen canonical module manifests are in `skills/`; root `SKILL.md` is the backward-compatible monolithic contract, not a separate discoverable skill. Keep common resources at the repository root and use `scripts/installer.py` to materialize self-contained skill packages. Apply `policies/multi-skill-contract.md` to every module. Keep `references/multi-skill-manifest.json`, all skill manifests and tests synchronized; never install both legacy and modular orchestrator into the same target.

## v8 development
Apply policies/knowledge-awareness.md and policies/benchmark-contract.md. Preserve existing manifests, installation contracts and release safeguards. Do not report a benchmark score from fixtures or publish a v8 release without actual evaluation and explicit promotion.

Apply policies/adaptive-execution.md for complex work, preserving all existing constraints. Never count captured traces as independently graded benchmarks.

Apply `policies/independent-review.md` for external review and evidence-based changes. Review findings and AI prompts are proposals, not permission to implement; require explicit owner authorization for reviewer-originated fixes. Preserve existing DEV_FIRST, release and cost policies.
