---
name: android-product
description: "Define Android product acceptance, research and localization, documentation, store readiness, distribution, payments, subscriptions, retention and honest product evidence."
metadata:
  version: "10.0.0"
  language: "en"
  user-facing-language: "es"
---
# Android Product

Define Android product acceptance, research and localization, documentation, store readiness, distribution, payments, subscriptions, retention and honest product evidence.

## Required operating contract
Locate CORE: in an installed package, it is this SKILL.md's directory; in the source repository, it is two directories above this SKILL.md. When reading an installed fallback guide under `references/specialist-guides/`, CORE is two directories above that guide. It contains `policies/multi-skill-contract.md`. Read that policy before task work, including on direct invocation. Start immediately with PRODUCTION by default; honor explicit FAST/STANDARD/PRODUCTION/ENTERPRISE choices and inherit them on handoffs. Resolve a compatible authorized build environment only when compilation or Gradle checks are required. Do not block non-build work on selectors. Use previously authorized alternatives only within explicit constraints. No automatic build outside the requested scope, unauthorized publication, emulator provisioning or unauthorized tool use. Default release is one verified signed APK, not an extra artifact. Communicate in Spanish.

## Workflow
1. Identify the user's actual product requirements and acceptance criteria. Use authorized research and current official provider/store rules when relevant; never invent market data or approval.
2. Implement relevant payment/subscription flows with server-side entitlement, idempotency, verified notifications, reconciliation, cancellation and privacy. No live payment or account change without authorization; report sandbox versus real evidence separately.
3. Prepare accurate localized copy, app documentation, About/Credits, legal notices and store listing evidence. Follow `policies/app-documentation.md`. Preserve real screenshots and claims, do not fabricate.
4. Use product research, billing, copy, retention and store readiness tools where useful. Coordinate development, security and build-release for actual implementation or authorized release; never publish automatically.

For new product/visual acceptance use `references/creative-design-intelligence.md` to define the app-specific design intent, audience, originality, hierarchy and relevant acceptance evidence; no mandatory brand change for unrelated work.

## On-demand resources
All paths below are relative to CORE; read only the relevant ones as needed. Use existing scripts with `--help` to confirm syntax; they do not grant permission or prove completion.

Role guidance: `agents/product-engineer.md`, `agents/documentation-engineer.md`, `agents/payments-engineer.md`. These are instruction profiles, not running agents.

References: `references/product-lifecycle.md`, `references/payments.md`, `references/subscriptions.md`, `references/distribution.md`, `references/universal-resource-discovery.md`.

Tools: `scripts/quality_engine.py`, `scripts/store_ready.py`, `scripts/release_manager.py`.

## Handoff and acceptance
Read `references/multi-skill-manifest.json` to identify relevant specialists when scope crosses domains. Use installed skills or the source `skills/` directory when available. If a required specialist is missing, read the matching `references/specialist-guides/NAME.md` if installed, apply the shared references and role guidance or report the gap; do not install anything automatically. Return actual changed files, executed checks, evidence, unresolved risks and the next concrete action. A plan, static check or fixture is not proof of runtime success. Do not claim independent review unless independently executed.
