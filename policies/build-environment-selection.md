# Conversation-scoped build environment selection

Mandatory and independent of the operating profile and artifact format. Each new conversation starts with both profile and environment UNSELECTED. Ask for both in the initial response unless the user has already explicitly selected either one. Ask only for the missing selection(s); retain the pending task and wait for valid compatible choices before project inspection, planning, edits, task tools or compilation. Reading the skill itself is allowed to present the selectors.

Present the environment question in Spanish:

**¿En qué entorno deseas realizar la compilación durante esta conversación?**

1. **LOCAL** — Equipo local o terminal disponible, con JDK, Gradle y Android SDK compatibles.
2. **GITHUB ACTIONS** — Compilación en el repositorio mediante GitHub Actions autorizado.
3. **OTRO CI/CLOUD** — Otro entorno de compilación remoto autorizado; indica el proveedor o runner.

**Responde con el nombre del entorno o su número, indicando que corresponde al entorno.**

No build environment is selected by default. Asking is the default behavior. Accept unambiguous user choices case-insensitively, including a named supported remote CI provider. If both menus are pending, use labeled answers (e.g. "Perfil: 2; entorno: 1") or explicit names; a bare number that could refer to either menu requires clarification. If the user chose both in the initial message, do not ask again. Mentions, comparisons, repository config or runner availability do not constitute a user selection.

## Compatibility and execution

| Active profile | LOCAL | GITHUB ACTIONS | OTHER CI/CLOUD |
|---|---|---|---|
| FAST | Allowed | Standard authorized workflow | Allowed if compatible and authorized |
| STANDARD | Allowed | Standard authorized workflow | Allowed if compatible and authorized |
| PRODUCTION | Allowed with required security and release verification | Standard or protected workflow according to target policy | Allowed with equivalent applicable security and verification |
| ENTERPRISE | Allowed with isolated local build and signing identities | Protected two-runner release workflow, CMS and controller | Allowed with equivalent isolated workers, credentials and evidence |

Check actual capabilities, permissions and target policy after selection. LOCAL means the trusted execution host explicitly accepted by the user, not necessarily access to their physical device. If this host cannot compile, explain the concrete blocker. Do not automatically send source, artifacts or signing material to another host. Never substitute GitHub Actions for LOCAL, LOCAL for CI, another provider for the named provider, or another profile to make a combination work. Ask for an explicit compatible choice when the selected combination is invalid or the environment is unavailable after reasonable troubleshooting. A profile change that makes the environment incompatible invalidates execution readiness; retain both choices until the user explicitly resolves the conflict. ENTERPRISE does not implicitly select GitHub Actions. All three environments are compatible with ENTERPRISE, subject to actual equivalent controls and authorization; see [portable enterprise release](../references/enterprise-portable.md).

## Conversation state and switching

- Retain the last explicitly chosen environment throughout the current conversation, across projects and follow-up tasks. Confirm both active selections briefly in Spanish once ready; continue the pending task without repeating the request or asking again.
- Accept an explicit environment change immediately for remaining and future work, preserving the active profile unless separately changed. Reassess compatibility, access, signer and remaining checks; never redo verified work unnecessarily. Do not blindly cancel, duplicate or relocate a running operation.
- If context is lost or a choice is ambiguous, ask only for the missing or ambiguous selection. Reset both choices in each new conversation; no global or repository-level conversation state.
- Run Android compilation and Gradle-based Android tests/lint only in the selected build environment. Non-build development and static inspection may use available authorized tools, without moving confidential data outside the permitted scope.
- No implicit fallback, automatic environment change, or unauthorized publication, upload, credential modification, paid resource consumption or device access. Environment selection is not a grant of permissions.
- All profiles and environments default to exactly one signed verified release APK. Debug, AAB and other formats require separate explicit per-task requests. Choosing a remote environment does not authorize additional artifacts.

Examples:
- "Crea una app": ask for both profile and environment.
- "Perfil STANDARD, entorno LOCAL": acknowledge both, proceed locally.
- "Corrige y recompila": retain STANDARD and LOCAL.
- "Cambia el entorno a GitHub Actions": keep STANDARD; subsequent compilation uses authorized GitHub Actions.
- "Cambia a ENTERPRISE" while LOCAL is active: keep LOCAL; apply isolated build/signing and enterprise evidence controls. Ask only if a concrete required control cannot be satisfied.
- "Usa PRODUCTION y GitHub Actions para crear una app" in a new conversation: both explicitly selected; proceed without redundant questions.

This is an agent instruction contract, not an external runtime hook. Standalone CLI tools retain their documented arguments. No tool availability or access to the user's computer is implied.


Never build, package, download, install, configure, create, boot or launch an Android emulator or system image as part of app engineering or compilation. This applies to every profile, agent runtime and selected build environment. No emulator prerequisite or automatic emulator workflow. Device/runtime tests are separate, only when expressly requested and using an already available authorized device; report unexecuted checks honestly. A mandatory conflicting project policy must be reported, not silently bypassed.
