# Release readiness checklist
Record real evidence for each required gate. Do not mark pending gates as passed.
1. Acceptance criteria and regression tests match the requested behavior.
2. Reviewed clean source and protected workflow; exact commit and intended signer recorded.
3. CI planner checked active runs and reusable artifacts. A rebuild is authorized only when needed.
4. Successful release tests, lint, assemble, signature, manifest and ZIP/ELF checks; one APK.
5. Authenticated GitHub run and artifact digest; verify APK independently and compare hashes.
6. Real device installation and upgrade tests with original data; check version and certificate continuity.
7. Review dependency coverage, privacy, permissions, licenses and security findings.
8. Prepare real screenshots and listing; run store preflight. Review current destination policy.
9. Obtain publication authorization. Publish the same verified APK where allowed; record source commit and approval state. Never generate debug or AAB.
10. Report results and limitations in Spanish; record actual CI job durations and billed usage when available.
