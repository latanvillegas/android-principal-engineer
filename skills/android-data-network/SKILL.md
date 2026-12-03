---
name: android-data-network
description: "Implement and review Android data persistence, Room, SQLite, migrations, transactions, HTTP APIs, WebSocket, TLS, authentication, offline sync and networking reliability."
metadata:
  version: "7.0.0-draft"
  language: "en"
  user-facing-language: "es"
---
# Android Data Network

Implement and review Android data persistence, Room, SQLite, migrations, transactions, HTTP APIs, WebSocket, TLS, authentication, offline sync and networking reliability.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Start immediately with PRODUCTION by default; honor explicit FAST/STANDARD/PRODUCTION/ENTERPRISE choices and inherit them on handoffs. Resolve a compatible authorized build environment only when compilation or Gradle checks are required. Do not block non-build work on selectors. Use previously authorized alternatives only within explicit constraints. No automatic build outside the requested scope, unauthorized publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Identify real schemas, migrations, API contracts, authentication boundaries and offline requirements. Preserve existing user data and compatibility.
2. Implement transactional migrations, parameterized queries, correct cancellation and retry/idempotency behavior. Avoid secrets in source, logs or URLs; enforce TLS and authorization.
3. Use SQLite schema/plan/migration tools for bounded authorized data only. Verify migrations with representative fixtures and actual API behavior when authorized; do not present fixtures as production integration.
4. Test failures, concurrency, timeout, offline recovery and data integrity. Coordinate with security and testing as needed.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones as needed. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/database-engineer.md`, `agents/network-engineer.md`. These are instruction profiles, not running agents.

References: `references/ui-data.md`, `references/architecture.md`, `references/security.md`, `references/quality-v5.md`.

Tools: `scripts/quality_engine.py`, `scripts/audit.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
