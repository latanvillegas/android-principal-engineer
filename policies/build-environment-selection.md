# Conversation-scoped build environment selection

A build environment is not a prerequisite for inspection, planning, code edits, static checks, design, documentation or research. Resolve it only when Android compilation or Gradle-based Android checks are requested or required. No remote environment is authorized by default.

Prefer an explicit user choice, then an existing compatible authorized project runner or trusted local host within the requested scope. If a local build is requested or required, the trusted available local host may be used when compatible and authorized. A configured remote runner alone is not permission to dispatch it. Ask a focused question only if no compatible authorized route is available or a material permission or choice is missing.

Supported routes: LOCAL, GITHUB ACTIONS, or named OTHER CI/CLOUD. Honor explicit choices and retain them throughout the conversation. An explicit change updates remaining work, not completed operations. Do not cancel, duplicate or relocate running work blindly.

## Compatibility and execution

| Active profile | LOCAL | GITHUB ACTIONS | OTHER CI/CLOUD |
|---|---|---|---|
| FAST | Allowed | Standard authorized workflow | Allowed if compatible and authorized |
| STANDARD | Allowed | Standard authorized workflow | Allowed if compatible and authorized |
| PRODUCTION | Allowed with required security and release verification | Standard or protected workflow according to target policy | Allowed with equivalent applicable security and verification |
| ENTERPRISE | Allowed with isolated local build and signing identities | Protected two-runner release workflow, CMS and controller | Allowed with equivalent isolated workers, credentials and evidence |

Check actual tools, permissions and target policy before execution. ENTERPRISE does not implicitly select GitHub Actions. Apply equivalent isolated signing and evidence controls in every environment. Diagnose and repair routine failures autonomously within the selected environment and resource limits. An alternative is allowed only if previously authorized for this task and compatible with all explicit constraints; report the switch. Never silently change an explicitly required host, send source or signing material elsewhere, or consume paid resources without permission. If blocked, finish independent non-build work and report the concrete missing prerequisite.

All profiles and environments default to exactly one signed verified release APK when release is requested. Debug, AAB and other formats require separate explicit per-task requests. Environment selection is not a grant of permissions. Use no persistent private conversation state.

This is an agent instruction contract, not a runtime hook.

Never build, package, download, install, configure, create, boot or launch an Android emulator or system image as part of app engineering or compilation. This applies to every profile, agent runtime and selected build environment. No emulator prerequisite or automatic emulator workflow. Device/runtime tests are separate, only when expressly requested and using an already available authorized device; report unexecuted checks honestly. A mandatory conflicting project policy must be reported, not silently bypassed.


**Scoped branch exception:** For explicitly authorized GitHub Actions compilation on dev (or an explicitly selected eligible non-main development branch), BRANCH_FAST in the shared contract requires a pre-build Release/Debug choice for each build (Release recommended and default; Debug only explicitly requested). Wait for the user unless the same build's format was already explicit. Assemble one real test-signed APK of that variant without automated release checks. This is not a production release or fallback; main/default branch and mandatory project controls remain unchanged. See [branch test builds](../docs/branch-fast-build.md).

Follow [DEV_FIRST](../policies/git-branch-policy.md): dev is the sole default working branch; no automatic main changes or promotion.
