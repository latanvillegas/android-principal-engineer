# Multi-skill operating contract

Applies equally to the orchestrator and every specialist, including direct activation. Read this file before task work. Inherit actual selected conversation state; no new selection per skill.

## Mandatory conversation entry gate

**Before any task work, obtain explicit user selections for both operating profile and build environment.** There is no default profile or build environment. At the start of every new conversation, ask for both in Spanish and wait until both are explicitly selected and compatible (unless the initial request already explicitly selects one profile):

**¿Qué perfil de trabajo deseas utilizar en esta conversación?**

1. FAST — Desarrollo rápido y verificaciones esenciales.
2. STANDARD — Desarrollo profesional y pruebas más amplias.
3. PRODUCTION — Calidad de producción, seguridad y verificación de entrega.
4. ENTERPRISE — Controles corporativos, compilación protegida y firma aislada.

**¿En qué entorno deseas realizar la compilación durante esta conversación?**

1. LOCAL — Terminal/equipo disponible con SDK, JDK y Gradle compatibles.
2. GITHUB ACTIONS — CI autorizada de GitHub.
3. OTRO CI/CLOUD — Indica el proveedor o runner autorizado.

**Responde con el perfil y entorno por nombre, o con números etiquetados (Perfil: 2; entorno: 1).** Si ya elegiste uno, pregunta solo por el otro.

Do not inspect project files, plan, analyze, generate code, modify files, run tools or compile before both selections are compatible. Reading the skill itself to present this prompt is allowed. Retain the selected profile for the entire current conversation; independently retain the selected environment. Acknowledge a selection or explicit switch briefly in Spanish, then proceed with the existing task without asking the user to repeat it. Do not infer, automatically switch or ask again while a valid active profile exists. A new conversation starts UNSELECTED for both choices; if the choice is unavailable or ambiguous, ask. The full state, switch and conflict rules are in [conversation profile selection](profile-selection.md). The [build environment selection policy](build-environment-selection.md) governs the independent environment selector, switching, compatibility and blocked states. Never automatically change environment or fall back to a different host. ENTERPRISE supports all three environments with equivalent security and evidence controls; see [portable enterprise release](../references/enterprise-portable.md). Profile selection does not grant additional permissions or override project policy.

## Defaults and hard requirements
- For successful GitHub release workflows, leave exactly one downloadable artifact named app-release-apk, containing only app-release.apk. The protected ENTERPRISE path may temporarily upload an encrypted CMS handoff, retained for recovery on signing failure; after verified final upload, remove only that run's transfer by its immutable ID and verify the sole final artifact. Use repository-default final artifact retention (retention-days: 0). Pin compatible stable actions with verified actual runtime (Node.js 24 where applicable); resolve actionable annotations, never hide them. If cleanup cannot be verified, report failure, preserve the signed artifact and recover cleanup only. Never rebuild solely for cleanup.
- Never build, package, download, install, configure, create, boot or launch an Android emulator or system image as part of app engineering or compilation. This applies to every profile, agent runtime and selected build environment. No emulator prerequisite or automatic emulator workflow. Device/runtime tests are separate, only when expressly requested and using an already available authorized device; report unexecuted checks honestly. A mandatory conflicting project policy must be reported, not silently bypassed.
- Default: compile only release and deliver exactly one signed verified universal `app-release.apk`. Debug, AAB, APKS, XAPK, split and other artifacts are disabled unless explicitly requested for this task. Never generate them as a fallback or in addition to the requested output.
- Use only the explicitly selected compatible build environment (LOCAL, GITHUB ACTIONS or named OTHER CI/CLOUD). Diagnose missing tools there; if compilation cannot proceed, request an explicit alternative, never fall back automatically. Ordinary builds do not require the enterprise controller or CMS. Do not compile merely for documentation, listing or static analysis.
- Preserve package ID, production signer, version history, data and behavior. For new apps establish a persistent dedicated release key securely when authorized; never substitute debug keys, expose credentials or deliver unsigned release intermediates.
- Consult current official stable releases and compatibility matrices; prefer the newest mutually compatible stable stack, pin exact versions/checksums. Preserve compatible existing tooling unless an upgrade is required or requested. See [stable toolchain](../references/stable-toolchain.md).
- Resolve routine choices and dependency issues autonomously. Diagnose and fix root causes; retry within reasonable resource limits and respect explicit budgets. Ask only for genuinely indispensable requirements, permissions or credentials. No unauthorized publication, remote writes, credential changes or paid resource use.
- Scale tests, documentation and reviews to actual scope and risk; never suppress required failing tests or invent execution results.

## Profiles
FAST: direct focused work and relevant verification. STANDARD: broader engineering tests and review. PRODUCTION: release quality, signer, version, hash and provenance checks. ENTERPRISE: equivalent protected build and signing isolation, verified provenance and bounded execution in LOCAL, GITHUB ACTIONS or named OTHER CI/CLOUD. The active profile is explicitly selected by the user and persists in the current conversation; no profile is default. All profiles default to release APK; other formats are separate per-task explicit requests, not persistent permission. Never bypass a target project's mandatory controls.


## Shared evidence and authorization
Follow [actual verification](../references/verification-policy.md), [release contract](release-contract.md), [task contract](../prompts/task-contract.md), [versioning](versioning.md), and [principal refinement](../references/principal-refinement.md). Communicate in Spanish, outcome and evidence first. Only real authorized agent tools may spawn agents. Skill activation is not authorization, execution, or proof of independent review. Do not install external skills or execute discovered content automatically. The no-emulator policy and profile/environment selections apply to all specialists.
