---
name: android-security
description: "Perform authorized Android security audits, defensive APK analysis, dependency and supply-chain review, secrets and permission checks, hardening and safe reverse engineering."
metadata:
  version: "10.1.0"
  language: "en"
  user-facing-language: "es"
---
# Android Security

Perform authorized Android security audits, defensive APK analysis, dependency and supply-chain review, secrets and permission checks, hardening and safe reverse engineering.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Start immediately with PRODUCTION by default; honor explicit FAST/STANDARD/PRODUCTION/ENTERPRISE choices and inherit them on handoffs. Resolve a compatible authorized build environment only when compilation or Gradle checks are required. Do not block non-build work on selectors. Use previously authorized alternatives only within explicit constraints. No automatic build outside the requested scope, unauthorized publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Confirm authorized scope and inspect actual manifests, dependencies, source and workflows without exposing secrets. APK analysis is defensive and restricted to authorized targets.
2. Review permissions, exported components, storage, TLS, cryptography, authentication, dependencies and signing identity. Prioritize findings by real impact and confidence; avoid destructive or unauthorized tests.
3. Run bounded static tools (`security_engine.py`, `audit.py`, `supply_chain.py`) as appropriate. Verify candidate findings against actual source and available official advisories; do not equate absence of candidates with safety. For authorized APK color and launcher review use `scripts/quality_engine.py apk-color-audit` and `references/color-intelligence.md`; preserve the original hash and signer boundary. Never execute or reconstruct an APK merely to inspect its colors.
4. Fix requested issues with minimal safe changes and test regressions. Escalate signer or permission conflicts instead of bypassing controls.

For authorized APK-only visual effect review, apply `references/surface-rendering-intelligence.md`; preserve source/hash/signer boundaries, do not infer runtime behavior from lexical evidence or capture protected content.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones as needed. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/security-engineer.md`, `agents/reverse-engineer.md`, `agents/supply-chain-auditor.md`. These are instruction profiles, not running agents.

References: `references/security.md`, `references/security-v6.md`, `references/security-audit.md`, `references/supply-chain.md`, `references/apk-review.md`, `references/color-intelligence.md`.

Tools: `scripts/security_engine.py`, `scripts/audit.py`, `scripts/supply_chain.py`, `scripts/quality_engine.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.

## Build Security Intelligence
Apply CORE/policies/build-security-intelligence.md for new and resumed projects. Keep CI private signing files in RUNNER_TEMP, enforce known credential isolation and cleanup, and never rely on log masking or Build Scan redaction alone. Preserve signer identity and existing release/authorization policies.
