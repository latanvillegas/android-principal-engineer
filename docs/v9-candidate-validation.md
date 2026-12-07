# v9 candidate release and security review

## Version and migration

Released v8.0.0 is the annotated tag resolving to 078e4fffeb87afc75bc83c5f5c986027f4a132e2 (published 2026-12-06). Candidate metadata 9.0.0 is unreleased. The documented Codeberg API/CLI provider is removed at the owner's request following persistent access errors. This is a breaking public capability change under policies/versioning.md; no automatic fallback or source execution. Use another retained provider, not an invented redirect. All thirteen skills and 25 roles retain their identities. Existing installs upgrade only via the reviewed installer/update workflow and retain backups. No tag or release may be overwritten. The old v8-only publication workflow and historical evidence remain historical; do not repurpose that workflow.

## Required evidence

- Exact candidate Python tests and three packaged ZIPs with matching SHA-256. No use of same-version historical ZIPs.
- Exact candidate real Native and Compose APK build, signing and verification; security-driven Gradle 9.9.3 compatibility exception must pass both. This is not a claim of full upstream Kotlin support. No beta or downgrade to known affected pins without review.
- Exact candidate four-provider integration and separate named Gitee evidence (search remains unverified). No additional probes solely to recheck unchanged source if release policy explicitly permits reviewed reuse; never relabel historical runs.
- Synthetic dependency reports: preserve resolved compile/runtime/test/buildscript Maven scope, isolated Python environment distributions, CycloneDX component inventory, and OSV report. Review every advisory; any incomplete scope, API failure or finding remains unresolved until independently reviewed. No scan of production/private package identities without specific authorization. This is SCA, not comprehensive SAST, penetration testing, dependency byte verification or a proof of no vulnerabilities.
- Public Gradle Build Scan remains a separate explicit acceptance of service terms and public synthetic disclosure. No automatic acceptance or publication. Existing v8 scan evidence is historical and not transferable across this toolchain change.
- For current ChatGPT ZIP, import one skill, inspect all 13 bundled guides and 25 profiles; run a non-build route and verify that the registry/CLI is used only with available authorized tools. For AntiGem, import the current ZIP, invoke get_skills/get_skill/get_skill_file, verify all thirteen modules and a real non-build task. AntiGem intentionally ships Markdown only; Python/JSON require reviewed checkout. For portable, test install/update into an isolated directory and verify backup, all manifests and task routing. Never claim an external host test without actual logs and package/commit identity.
- The comparative certification baseline is published v8.0.0, same locked 56-case suite and reviewed independent sessions. No automatic external model calls; plan is not benchmark evidence.

## Licensing

The audited repository tree has no LICENSE/COPYING/NOTICE at its root. Public visibility is not a license grant. The source owner must choose and approve redistribution terms and confirm contributor rights before a new public release; do not invent a license or assign it on the owner's behalf. The 43 registered upstream entries are candidate references, not bundled code. Review the exact upstream license, NOTICE and redistribution obligations before adoption. Package metadata/license declarations are evidence for review, not legal clearance. Record the decision and required notices for all distributed components; absence of license evidence is unresolved.

## Promotion

Use scripts/release_readiness.py with exact commit and genuine evidence, in the authorized technical track or full certification mode. The v9 preflight retains the eight original technical gates and requires eight additional exact-candidate gates: gitee_direct, python_sca, native_sca, compose_sca, chatgpt_host, antigem_host, portable_host and license_review. These are not eligible for historical-scope reuse. Review the underlying evidence and any advisory disposition independently; a declared PASS and matching file hash alone are not proof. Record candidate, actual workflow runs and artifact digests, scope, known limitations, and independent reviewer. Do not merge, publish or tag without a new explicit promotion approval. No automated public scan or production deployment.
