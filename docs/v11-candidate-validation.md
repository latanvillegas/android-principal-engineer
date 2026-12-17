# v11.0.0 candidate compatibility and validation

Unreleased development candidate. Published baseline: [v10.1.0](https://github.com/latanvillegas/android-principal-engineer/releases/tag/v10.1.0), annotated tag object `a5788479941db1ba8801154e28f573abd0b0639f`, target `db9992a9f69b476f0db901b70774df19bfb453fa`, published 2026-12-12. Source development baseline: `178ab3be9c61e9266d784759196035ca77579b78`. Never overwrite published assets.

## Compatibility and migration

MAJOR: a freshly compiled Release Preview has a disposable RSA 3072 PKCS12 signer with a random password, rather than a persistent Preview identity. Keep the independent .preview package ID; reinstall may be needed and local Preview data may be lost. Do not uninstall or clear data automatically. Historical Preview secrets are no longer build prerequisites; do not delete credentials or other environments without authorization. Preserve officially signed production updates, production keys, aliases and certificates. Existing apps adopt the reviewed workflow and compatible tools explicitly; an installed skill update does not silently rewrite app repositories.

DEV_FIRST, BRANCH_FAST, CI Economy, 13 skills, 25 roles, installation layouts, CLI interfaces, previous capabilities and production security/release gates remain. Verify exact source and archive identities, not merely version labels.

## Recorded previous integration (2026-12-17)

- [50129997085](https://github.com/latanvillegas/android-principal-engineer/actions/runs/50129997085), source `ca8d8d78c8c6719b03c9cc55b66fa106899c3ca0`: one real synthetic APK compiled; signing failed after checkout removed the downloaded intermediate. Not a passing end-to-end run.
- [50131373231](https://github.com/latanvillegas/android-principal-engineer/actions/runs/50131373231), source `178ab3be9c61e9266d784759196035ca77579b78`: SUCCESS on sign-only recovery; build and same-run transfer cleanup skipped by design. Temporary private key cleanup succeeded; source artifact and digest verified. No production key used.
- Certificate SHA-256 from runner: `ba4c069fe74a5aaa77da907a4543ac83aee9f9ec4f9f18ed30cf7048423f4f3b`. APK SHA-256 from runner: `42d395695bdfc36709ec2b4482cd6c6e861e0455f6207c549c4c39965de6255e`. Synthetic application ID: `org.example.ape.previewfixture.preview`. This is not an actual production app, device test, independently downloaded APK or ordinary build-sign-cleanup validation. Native ELF coverage is not established by this fixture.
- Previous local regression log: 408 tests PASS on the development baseline. Do not transfer this as exact-commit or host evidence for v11.

## Technical release gates

Retain all existing sixteen gates: python_tests, native_smoke, compose_smoke, live_providers, portable_package, chatgpt_package, antigem_package, public_build_scan, gitee_direct, python_sca, native_sca, compose_sca, chatgpt_host, antigem_host, portable_host, license_review.

Review exact candidate evidence using `python3 scripts/release_readiness.py EXACT_COMMIT EVIDENCE.json --mode technical`. Local structural package checks are not deployed host acceptance or exact-commit CI. Historical gate reuse requires the existing strict per-gate review and cannot waive changed integration inputs or archive bytes; previous deferrals do not transfer. The previous sign-only recovery is not the complete ordinary build-sign-cleanup cycle. Comparative certification is NOT_RUN. No additional public Build Scan, live deployment, model sessions or Android builds without authorization.

Promotion is separate from preparation: existing dev and main history diverges, so do not force-push or assume fast-forward. Review an authorized integration preserving both histories and actual tree. Version transition on remote dev can trigger full technical CI (including Android smoke builds); obtain authorization before any commit/push or PR operation that would trigger CI. No tag or publication until explicit authorization and actual passing evidence. Release date remains unset.
