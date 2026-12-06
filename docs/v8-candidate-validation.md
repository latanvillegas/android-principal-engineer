# v8 candidate validation and promotion

Current source metadata: 8.0.0, unreleased. Latest published stable: v7.1.1 at 074439edc326296a09cc2cf4e6cf116cd4df3f28. Existing main and tags unchanged.

Public Build Scan: the existing Real integration validation workflow now offers a dev-only scan-only manual execution. Review the [Gradle terms](https://gradle.com/terms-of-service) and disclosure first; explicitly select accept_public_scan_terms=true for the single synthetic project. No production secrets, no existing project, one test-signed Release APK, no retained APK. Run via Actions or the authorized command: `gh workflow run live-validation.yml --ref dev -F accept_public_scan_terms=true`. Verify actual job log, scan evidence and service URL; do not count skipped or failed publication as a pass. The regular push workflow still runs all mandatory checks separately. Never publish on an ordinary push.

Comparative model evaluation: use the generated exact-commit matrix and authorized external model hosts, five paired independent runs per case per version, plus reviewed held-out variants. No automated grading substitution or estimated scores. See benchmarks/README.md.

Promotion: keep dev separate from main until all exact-commit CI evidence, scan evidence, model comparisons, version compatibility review, and final publication review pass. Use release_readiness.py offline; compare current refs and verify the actual host results. No automatic promotion, tag, or publication.
