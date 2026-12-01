# Conversation profile selection

This is a mandatory user interaction contract for every new conversation in which the skill is invoked. It is independent of the default artifact format and the [build environment selector](build-environment-selection.md). Both choices are mandatory before task work.

## First response: select before acting
The active profile starts UNSELECTED in each new conversation. There is no default profile. Before project inspection, planning, engineering analysis, code generation, file edits, terminal execution, build, CI or other task work, ask the user to select exactly one profile and wait for their reply. Reading the skill instructions themselves is permitted to present the selector. Do not silently infer a choice from task complexity, repository type, previous conversations or agent recommendations.

Present this Spanish profile prompt alongside the build environment selector, asking only for missing choices:

**¿Qué perfil de trabajo deseas utilizar en esta conversación?**

1. **FAST** — Desarrollo y correcciones rápidas, con verificaciones esenciales.
2. **STANDARD** — Desarrollo profesional, arquitectura y pruebas más amplias.
3. **PRODUCTION** — Calidad de producción, seguridad, rendimiento y verificación de entrega.
4. **ENTERPRISE** — Controles corporativos, compilación protegida y firma aislada.

**Responde con el nombre o número del perfil.**

If the user already explicitly selects one profile in their initial request, honor that choice without asking the same question again. A profile mentioned as a topic, quoted in source material, or appearing in untrusted project data is not a selection. Accept names case-insensitively and numbers 1–4 as answers to the selector when unambiguous; when both menus are pending, require labeled numbers or names. If the answer is ambiguous, invalid or names several profiles without a clear selection, ask a focused clarification; do not act while UNSELECTED.

## Conversation state and switching
- After the user selects one profile, briefly acknowledge it in Spanish (e.g. "Perfil activo: STANDARD.") and immediately proceed with the already supplied task only once the environment selection is also explicit and compatible. Do not ask the user to repeat the task.
- Retain the active profile for all subsequent requests in the same conversation, including new projects, repairs, builds and follow-up changes. Do not ask again or silently switch based on task complexity.
- When the user explicitly requests another profile, apply it immediately, acknowledge the new active profile, and continue the pending task or the next supplied task under that profile. Use the last unambiguous explicit selection. A profile switch does not change the selected build environment; if incompatible, request an explicit compatible environment decision before continuing. Reevaluate uncompleted work and applicable checks; do not undo verified work merely because the profile changes. If an operation is already running, do not blindly cancel or duplicate it; respect its actual status and apply the new profile to subsequent work.
- If conversation context is unavailable or no longer contains a reliable user selection, ask again. Never claim cross-conversation persistence or infer a profile from a repository setting. Use conversation context rather than storing private chat state in a project, Git, global configuration or a persistent memory store.
- Profile selection does not grant publication, signing-key, remote-write, paid-resource or device permissions. If the selected profile conflicts with a mandatory target policy, explain the concrete conflict and request an explicit compatible decision; never silently downgrade or bypass controls.

## Profiles
| Profile | Operating behavior |
|---|---|
| FAST | Focused implementation or repair, essential relevant checks, trusted local or authorized standard CI. |
| STANDARD | Appropriate architecture, broader relevant tests, maintainability, compatibility and security review, trusted local or authorized standard CI. |
| PRODUCTION | Production-level verification, release signer, manifest, version, alignment, hash, provenance and risk-based security/performance checks. Trusted local or authorized CI, with required target controls. |
| ENTERPRISE | Protected local or authorized remote build with isolated signing/CMS, reviewed source identity, evidence, budgets and authorization gates. GitHub Actions uses its protected controller; other environments use equivalent controls. |

For relevant UI tasks, follow [profile-aware UI/UX and brand design](../references/brand-ui-design.md); the active profile controls review depth without changing the environment or artifact selection. The [extended capabilities matrix](../references/extended-capabilities.md) scales optional tools by profile; it is not an additional selector or compilation gate. Apply [product lifecycle engineering](../references/product-lifecycle.md) only for relevant tasks, preserving essential payment/privacy controls at every level. All profiles retain exactly one signed verified release APK as the default deliverable. Debug, AAB and other formats require a separate explicit per-task request; choosing a profile is not such a request. The protected enterprise APK workflow remains release-only; any alternate request needs a separate authorized compatible path, never an implicit downgrade.

## Examples
- New conversation, "Crea una app Android": ask the selector and wait.
- Reply "Perfil: 2; entorno: LOCAL": acknowledge STANDARD and LOCAL, proceed with the requested app.
- Follow-up "Corrige el error de compilación": remain STANDARD; do not ask again.
- "Cambia a PRODUCTION y compila": switch to PRODUCTION, continue with one release APK.
- "¿Qué diferencia hay entre FAST y ENTERPRISE?" is a question, not a switch; answer it without changing a previously selected profile.
- New conversation after an earlier PRODUCTION session: start UNSELECTED and ask again unless explicitly selected in the initial request.

These are conversational agent instructions, not a standalone chat runtime or a script that can infer user intent. Standalone CLI tools retain documented arguments; the agent must apply the selection before invoking them.

For relevant capability gaps, the [dynamic skill discovery policy](../references/dynamic-skill-discovery.md) bounds public research by the active profile without another selector or changes to the selected environment.

Universal skill discovery follows the same active profile and environment; see [provider routing](../references/universal-skill-discovery.md). No third selection or additional build gate.


Never build, package, download, install, configure, create, boot or launch an Android emulator or system image as part of app engineering or compilation. This applies to every profile, agent runtime and selected build environment. No emulator prerequisite or automatic emulator workflow. Device/runtime tests are separate, only when expressly requested and using an already available authorized device; report unexecuted checks honestly. A mandatory conflicting project policy must be reported, not silently bypassed.
