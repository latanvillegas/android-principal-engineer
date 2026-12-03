---
name: android-security
description: "Perform authorized Android security audits, defensive APK analysis, dependency and supply-chain review, secrets and permission checks, hardening and safe reverse engineering."
metadata:
  version: "7.0.0-draft"
  language: "en"
  user-facing-language: "es"
---
# Android Security

Perform authorized Android security audits, defensive APK analysis, dependency and supply-chain review, secrets and permission checks, hardening and safe reverse engineering.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Obtain both explicit conversation selections (FAST/STANDARD/PRODUCTION/ENTERPRISE and LOCAL/GITHUB ACTIONS/named OTHER CI/CLOUD) only if not already valid. Never infer them or repeat valid choices. Keep the same selections on all handoffs. If unavailable or conflicting, stop and resolve per policy. No automatic build, environment change, publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Confirm authorized scope and inspect actual manifests, dependencies, source and workflows without exposing secrets. APK analysis is defensive and restricted to authorized targets.
2. Review permissions, exported components, storage, TLS, cryptography, authentication, dependencies and signing identity. Prioritize findings by real impact and confidence; avoid destructive or unauthorized tests.
3. Run bounded static tools (`security_engine.py`, `audit.py`, `supply_chain.py`) as appropriate. Verify candidate findings against actual source and available official advisories; do not equate absence of candidates with safety.
4. Fix requested issues with minimal safe changes and test regressions. Escalate signer or permission conflicts instead of bypassing controls.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones after the entry gate. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/security-engineer.md`, `agents/reverse-engineer.md`, `agents/supply-chain-auditor.md`. These are instruction profiles, not running agents.

References: `references/security.md`, `references/security-v6.md`, `references/security-audit.md`, `references/supply-chain.md`, `references/apk-review.md`.

Tools: `scripts/security_engine.py`, `scripts/audit.py`, `scripts/supply_chain.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
