# Android security audit protocol
This is an original, lightweight Android adaptation of a multi-stage audit workflow. It is not the upstream Cloudflare implementation. See `../SOURCES.md` for provenance.

## Mode and safety
Use focused source review for routine changes. A comprehensive audit is a separately scoped, authorized operation. Inspect source read-only; store records outside the target tree. Do not execute target-controlled build scripts, tests, binaries or APKs during source audit. Dynamic validation requires an authorized isolated environment with least privilege, dummy data, sanitized environment, resource limits and no external network. If isolation or real delegation is unavailable, mark unresolved facts as pending. Android compilation remains exclusive to GitHub Actions; ordinary CI build jobs are not a security-audit sandbox. Never test live accounts, endpoints, credentials or third-party apps.

## Phases
1. Record target revision, scope, architecture, actors, trust boundaries and entry points. Generate a source inventory and coverage ledger using `audit.py inventory`. Its categories are heuristic routing aids; supplement manually with scope notes. Mark missing or generated inputs in the report.
2. Review each coverage unit against relevant boundaries and controls. Assign distinct read-only reviewers if supported. Update each unit's `status` (`planned`, `reviewed`, `blocked`, `not_applicable`) and `rationale`. A reviewed unit means examined, not proven safe. Do not hide skipped files; inspect generated merged manifests separately when available.
3. For each candidate, record affected principal, reachable path, relevant controls and concrete impact. A second reviewer should try to disprove it against the same source snapshot. Missing controls without demonstrable impact are hardening suggestions, not confirmed vulnerabilities.
4. Create `findings.json` (an array) according to `../templates/engineering/finding-format.md`. Keep `confirmed`, `needs_validation` and `rejected` distinct. Confirm only a complete source trace plus bounded observed result and actual independent review. If there is no independent reviewer, use `needs_validation` with the exact missing evidence. Never fabricate agent IDs or observed outputs.
5. Run `python scripts/audit.py validate LEDGER FINDINGS --root TARGET`; this checks record shape, line bounds, coverage association, declared distinct identities and freshness of source hashes. It cannot authenticate reviewers, sandbox execution or prove impact. Review final records against the source and record limitations. Reinventory after remediation; do not carry a finding as current without revalidation.
6. Report counts, evidence, impact, minimal fix, regression checks, skipped paths, blocked units and residual risks in Spanish. Keep internal records in English. Do not treat a clean record set as proof of security. Block release for unresolved risks that could compromise signing, credentials, user data or release integrity; require explicit risk disposition for lesser blockers.

## Android review map
| Unit | Focus |
|---|---|
| manifest-ipc | Exported activities/services/providers, caller and resource authorization, final merged manifest |
| webview-links | Trusted origins, navigation, JavaScript bridges, intent and deep-link validation |
| storage-privacy | Keystore, backup, logs, account switching, database and file grants |
| network-auth | TLS, token lifecycle, authorization, redirect and session handling |
| native | JNI, memory safety, ABI, loader integrity, ELF compatibility |
| dependencies | Dependency provenance, checksums, licenses and known advisories |
| ci-release | Action pins, branch approval, signing identity, immutable artifact identity, untrusted input isolation |
| application-logic | Sensitive operations, resource bounds, input validation and state transitions |

For dependencies, use an authorized advisory source when available; inventory alone does not detect vulnerabilities. For CI, inspect actual hosted branch/environment controls; do not infer them from YAML. Ensure secrets are available only for authorized signing, and review all source that can run on the signing runner. An env flag, SHA-256 alone or task-name guard is not an authorization boundary.
