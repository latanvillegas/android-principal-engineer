<div align="center">

# Android Principal Engineer

> **v11.0.0 — Unreleased candidate: disposable Release Preview signing.** Maintains the general-purpose engineering framework, creative design, color intelligence, thirteen skills and 25 roles. Development Release Preview uses a new ephemeral RSA 3072 PKCS12 signer per compilation; reinstall and loss of local Preview data may be required. Production signing, DEV_FIRST, BRANCH_FAST and CI Economy remain unchanged. The published baseline is [v10.1.0](https://github.com/latanvillegas/android-principal-engineer/releases/tag/v10.1.0). See [candidate evidence and limits](docs/v11-candidate-validation.md). Comparative certification NOT_RUN.

### Design, Quality, Security & Autonomous Engineering Framework

**Create. Improve. Secure. Optimize. Ship.**

A modular suite of Agent Skills for building Android applications from scratch, improving existing projects, and delivering a single verified, production-signed release APK using trusted local tooling or authorized CI.

[![Version](https://img.shields.io/badge/version-11.0.0-2563eb?style=flat-square)](SKILL.md)
[![Android](https://img.shields.io/badge/Android-native-3DDC84?style=flat-square&logo=android&logoColor=white)](https://developer.android.com/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Release policy](https://img.shields.io/badge/release-signed%20APK%20only-15803d?style=flat-square)](policies/release-contract.md)

[![Validation](https://github.com/latanvillegas/android-principal-engineer/actions/workflows/skill-validation.yml/badge.svg)](https://github.com/latanvillegas/android-principal-engineer/actions/workflows/skill-validation.yml)
[![Build](https://img.shields.io/badge/build-local%20or%20authorized%20CI-2088FF?style=flat-square)](references/adaptive-build.md)
[![Language](https://img.shields.io/badge/instructions-English-475569?style=flat-square)](SKILL.md)
[![Communication](https://img.shields.io/badge/user%20communication-Espa%C3%B1ol-475569?style=flat-square)](SKILL.md)

[![Stars](https://img.shields.io/github/stars/latanvillegas/android-principal-engineer?style=flat-square&logo=github)](https://github.com/latanvillegas/android-principal-engineer/stargazers)
[![Forks](https://img.shields.io/github/forks/latanvillegas/android-principal-engineer?style=flat-square&logo=github)](https://github.com/latanvillegas/android-principal-engineer/forks)
[![Contributors](https://img.shields.io/github/contributors/latanvillegas/android-principal-engineer?style=flat-square)](https://github.com/latanvillegas/android-principal-engineer/graphs/contributors)
[![Issues](https://img.shields.io/github/issues/latanvillegas/android-principal-engineer?style=flat-square)](https://github.com/latanvillegas/android-principal-engineer/issues)
[![Latest release](https://img.shields.io/github/v/release/latanvillegas/android-principal-engineer?style=flat-square&label=latest%20release)](https://github.com/latanvillegas/android-principal-engineer/releases/latest)

[Quick start](#quick-start) · [Capabilities](#capabilities) · [Release pipeline](#release-pipeline) · [Toolbox](#engineering-toolbox) · [Validation](#validation--limits) · [Contributors](#project-team--contributors) · [Contributing](#contributing) · [Releases](https://github.com/latanvillegas/android-principal-engineer/releases)

</div>

---

## Engineering, from idea to release

Android Principal Engineer is an independent Agent Skill, not an Android application or a standalone AI model. It combines reusable engineering instructions, project generators, offline analysis tools, specialist profiles and a persistent release controller.

<table>
<tr>
<td width="50%" valign="top">

### 🛠 Create & maintain
- Generate native Kotlin or Jetpack Compose starters.
- Extend features, repair bugs and modernize legacy code.
- Preserve application identity, behavior, user data and localization.

</td>
<td width="50%" valign="top">

### 🎨 Design & experience
- Generate light/dark color tokens and sample adaptive icons.
- Review contrast, motion and accessibility.
- Preview UI concepts locally without compiling Android.

</td>
</tr>
<tr>
<td valign="top">

### 🛡 Security & quality
- Review source, APK structure and dependencies.
- Record audit coverage, findings and acceptance evidence.
- Inspect SQLite plans, schema changes and performance metrics.

</td>
<td valign="top">

### 🚀 Release & distribution
- Avoid redundant builds with guarded CI planning.
- Isolate production signing from compilation.
- Prepare one verified APK for compatible stores.

</td>
</tr>
</table>

| **13** modular skills | **25** specialist profiles | **33** potential resource routes |
| :---: | :---: | :---: |
| [Modular installation](docs/multi-skill.md) | From creation to recovery | [External discovery](references/external-discovery.md) |

> [!IMPORTANT]
> **Adaptive release-first contract (v7):** Default output is one signed verified `app-release.apk`. Trusted local Gradle/SDK or authorized CI is allowed. Debug, AAB and other formats require explicit per-task selection. Protected CMS/controller remain available for ENTERPRISE. See [adaptive build](references/adaptive-build.md) and [stable toolchain](references/stable-toolchain.md).

> **Real implementation by default:** deliver actual working functionality and verified artifacts, never simulated substitutes. Explicitly requested demos and mocks are labeled and isolated; real test fixtures do not replace production implementation. See [verification policy](references/verification-policy.md).

> **Fast branch APKs:** application GitHub Actions builds on non-main/non-default branches use a separate manual `BRANCH_FAST` workflow for one verified APK (ephemeral Release Preview signer on development branches by default, Debug only on explicit request) and user-led testing. Use Release Preview by default for an authorized development APK build. Select Debug only on explicit request. Main/default branch retains all release controls. See [branch test builds](docs/branch-fast-build.md).

> **DEV_FIRST:** use `dev` for development, create it from `main` if absent, and never create another branch unless requested. Recommend promotion only; explicit authorization is required for every production change. See [Git branch policy](policies/git-branch-policy.md).

## Quick start

### ChatGPT Skills — single ZIP

Use [GitHub Releases](https://github.com/latanvillegas/android-principal-engineer/releases) to obtain published versioned packages and their matching SHA-256 files. This source targets v11.0.0; v10.1.0 is its previous stable baseline. Use the matching stable tag and verified release assets when available; a development artifact alone is not a release. For ChatGPT web, export one installable skill containing all 13 specialist guides and 25 role profiles: `python3 scripts/export_chatgpt.py "$HOME/android-principal-engineer-chatgpt-v11.0.0-candidate.zip"`. Upload that ZIP, not the AntiGem MCP package. See [ChatGPT installation and validation](docs/chatgpt-skills.md).

### Choose your conversation profile

Every new conversation starts in PRODUCTION by default and work begins immediately. Choose another profile only if you want to change the depth of engineering and verification.

| Selection | Profile | Purpose |
|---|---|---|
| 1 | FAST | Direct implementation and essential checks |
| 2 | STANDARD | Professional engineering and broader testing |
| 3 | PRODUCTION | Production quality, security and release verification |
| 4 | ENTERPRISE | Protected CI, controller and isolated signing |

PRODUCTION is the default. Explicit choices remain active throughout the conversation. Say `Cambia a FAST` (or any other profile) to switch. One signed release APK remains the default when release is requested; debug/AAB require explicit per-task requests. See the [conversation profile contract](policies/profile-selection.md).

### Choose the compilation environment

Resolve the build environment only when compilation or Gradle checks are necessary: **LOCAL**, **GITHUB ACTIONS**, or named **OTHER CI/CLOUD**. Code, design, research and static review begin without an environment choice. Prefer a compatible authorized host; ask only if a required choice or permission is missing. Previously authorized alternatives are permitted within explicit constraints. ENTERPRISE retains equivalent isolation and evidence in all three environments. See [build environment policy](policies/build-environment-selection.md) and [portable enterprise release](references/enterprise-portable.md).

### 1. Clone the complete skill

```bash
git clone https://github.com/latanvillegas/android-principal-engineer.git
cd android-principal-engineer
```

For v7 and v8, keep the full source tree together and run the installer; it materializes each selected skill with its required common resources. Do not register the source root as a skill in addition to the modular skills. Use a trusted Python 3.11+ environment; install a current trusted Pillow version for icon/image checks and local tests. No Android SDK is needed for offline project generation or the Python tools.

### 2. Install in your agent runtime

| Runtime | Installation |
| --- | --- |
| OpenAI Codex | `python3 scripts/installer.py codex --base "$HOME"` |
| Claude Code | `python3 scripts/installer.py claude-code --base "$HOME"` |
| GitHub Copilot | `python3 scripts/installer.py copilot --base /path/to/target-repo` |
| Manus / compatible runtimes | Import individual materialized skill folders if supported by the runtime. |

The installer installs all thirteen skills by default. Use `--skill android-ui-ux` (repeat for multiple) for selective installation or `--legacy` for the old monolithic entry. The installer refuses to overwrite existing installations. Back up and retire older versions before installing. See [runtime installation and compatibility](adapters/README.md). Tool execution and independent subagents depend on runtime capabilities; dedicated plugins/hooks for other runtimes are not bundled.

### 3. Activate the skill

Use the skill name `android-principal-engineer` in your agent's request. For example:

> Use android-principal-engineer to create or improve my Android application. Preserve existing functionality, define acceptance criteria, review security and performance, and build using trusted local tooling or authorized GitHub Actions. Deliver one verified signed release APK. Communicate with me in Spanish.

### 4. Generate a new project (optional)

**Native Kotlin — lightweight default**

```bash
python3 scripts/create_project.py \
  --output ./my-app \
  --app-name "My App" \
  --application-id com.example.myapp
```

**Jetpack Compose — declarative UI**

```bash
python3 scripts/create_project.py \
  --output ./my-compose-app \
  --app-name "My Compose App" \
  --application-id com.example.mycomposeapp \
  --ui compose
```

These commands generate functional sample projects, not completed products. Implement the requested features and replace sample screens and tests before delivery. For existing apps, inspect the current project instead of regenerating it.

<details>
<summary><strong>Starter toolchain baseline</strong></summary>

| Component | Pinned baseline |
| --- | --- |
| Android Gradle Plugin | 9.4.1 |
| Kotlin | 2.5.0 (built-in) |
| Gradle | 9.9.3 (security maintenance candidate; real compatibility validation required) |
| Java | JDK 17 |
| Compile / target SDK | 36 |
| Minimum SDK | API 24 |

This baseline passed real synthetic Native Kotlin and Compose CI for the implementation candidate and its production merge; verify compatibility separately for each application; see [stable toolchain](references/stable-toolchain.md). Preserve a compatible existing toolchain; see [existing project compatibility](references/compatibility-patch.md). CI provisions Gradle when a wrapper is absent; a committed wrapper must pass JAR and distribution verification. No wrapper binary is bundled.

</details>

## Principal refinement (unreleased)

- Reuse-first implementation and risk-based review, without weakening security or test coverage.
- Android-specific UI critique and original identity workflows, including a local `logo-audit` structural SVG check.
- Evidence-first Spanish communication, with existing profile, build environment and release rules preserved.

See [principal refinement](references/principal-refinement.md). No external plugin is installed or required.

## Capabilities

| Domain | Included capabilities |
| --- | --- |
| Architecture & product | Requirements, vertical slices, acceptance criteria, architectural decisions and evidence tracing |
| Android development | Native Kotlin/XML and Compose generation; Java and legacy maintenance |
| UI & motion | Color tokens, contrast checks, adaptive/monochrome sample icons, HTML previews and motion configuration review |
| Data & networking | SQLite query plans, schema inspection, migration review, storage and networking guidance |
| Security & APK analysis | Defensive audit records, read-only APK inspection, signer and native binary verification |
| Performance | APK size analysis, authorized ADB PSS/frame summaries, repeated metric comparisons |
| CI economy | Persistent state, active-run checks, exact-commit budget, guarded dispatch, caching and forecast |
| Release & stores | Isolated signing, release identity, update continuity and listing preflight |
| Agent coordination | Role profiles, dependency waves, evidence scoring and recovery checkpoints |
| Documentation | Escaped HTML dashboards, Mermaid architecture diagrams and engineering templates |

### Operating modes

| Mode | Purpose | Mode | Purpose |
| --- | --- | --- | --- |
| `CREATE` | Build from requirements | `MAINTAIN` | Preserve and improve |
| `ENHANCE` | Extend features | `REPAIR` | Diagnose and fix |
| `OPTIMIZE` | Measure and improve | `MODERNIZE` | Upgrade safely |
| `REVERSE` | Authorized APK review | `AUDIT` | Defensive security review |
| `RELEASE` | Verified signed APK | `STORE` | Distribution preflight |
| `RECOVER` | Resume tracked tasks | | |

<details>
<summary><strong>24 specialist profiles and technology coverage</strong></summary>

The [agent profiles](agents/) cover architecture, product, orchestration, Android, Kotlin/Java, Compose, Flutter, React Native, cross-platform, native systems, UI/UX, accessibility, databases, networking, performance, compatibility, security, supply chain, reverse engineering, QA, CI/CD, CI economy, store release and documentation.

Select only the relevant profiles. The scheduler plans independent work but does not launch agents or enforce isolation.

Native Kotlin and Compose have bundled generators. Flutter, React Native and Capacitor have detection/guidance only, not complete tested generators. Review [cross-platform guidance](references/cross-platform-v4.md) before choosing a different stack.

</details>

## Existing project compatibility

Inspect modern and legacy Gradle configurations before choosing a toolchain or adapting CI:

```bash
python3 scripts/engine.py detect /path/to/project --details
```

The opt-in report identifies literal versions and workflow review markers, not effective build logic or a successful build. AGP 9.x and AI Studio exports require project-specific review. Read [compatibility guidance](references/compatibility-patch.md). The single signed APK and existing release gates remain mandatory.

## Extended engineering toolkit

The [extended capabilities](references/extended-capabilities.md) support all four profiles: static DESIGN.md extraction, hierarchical tokens, optional industrial style, interaction review, Mermaid/PlantUML/Excalidraw sources, editable SVG concepts, verified PNG/WebP exports, isolated task handoff planning and skill validation/packaging/discovery. All are optional and independent of compilation. Actual external design tools, rendering and agent dispatch require available authorized runtimes.

## Release pipeline

For FAST, STANDARD or PRODUCTION and a compatible authorized environment, the adaptive path is `python3 build_android.py` on LOCAL or manual `android-build.yml` on GITHUB ACTIONS; named OTHER CI/CLOUD requires compatible authorized tooling. The following protected CMS/controller pipeline is the GitHub Actions implementation of ENTERPRISE, not a prerequisite for local or other CI. Use the portable enterprise route for those environments.

```mermaid
flowchart TD
    A["Requirements / existing project"] --> B["Offline preflight and quality review"]
    B --> C{"Verified release available?"}
    C -->|Yes| H["Reuse original verified APK"]
    C -->|No| D["Authorized GitHub Actions dispatch"]
    D --> E["Runner 1: release tests, lint, build"]
    E --> F["Encrypted CMS handoff"]
    F --> G["Runner 2: protected signing and verification"]
    G --> H
    H --> I["app-release.apk"]
    I --> J["Approved GitHub Release"]
    J --> K["Compatible app stores"]
```

### Security by separation

| Build runner | Protected signing runner |
| --- | --- |
| Runs release tests, lint and assembly | Runs no Gradle tasks |
| Has no production signing secrets | Uses authorized production signer |
| Encrypts unsigned intermediate with CMS AES-256-GCM | Verifies transfer, manifest, signer and APK |
| Encrypted handoff retained for one day | Delivers only the verified signed APK |

Configure the protected `android-release` environment, production certificate and separate transport key pair before running. Review the exact source commit, workflow, action pins and toolchain. See the [complete release setup](references/github-actions.md) and [release contract](policies/release-contract.md). Signing isolation reduces risk but does not make untrusted workflows safe.

### Build less. Verify more.

- Run inexpensive static checks, design previews and offline tooling first.
- Use manual, authorized dispatch and check active runs before starting another.
- Reuse eligible verified artifacts without rebuilding for listing-only changes.
- Preserve Gradle caches and conditional SDK provisioning; the hard CI reservation applies to ENTERPRISE.
- Diagnose failures before retrying; keep retries bounded. In ENTERPRISE, if a build succeeded, the controller blocks a fresh full dispatch and requires review of the existing CMS for sign-only recovery. The signing runner never recompiles; reuse a verified APK without re-signing.
- Treat cross-commit fingerprint matches as advisory, never as automatic release authorization.

See [CI economy](references/ci-economy.md), [operational control](references/operational-v4.md) and [v5 quality tools](references/quality-v5.md). Real billing savings have not yet been measured.

## Security & bug intelligence (v6)

Defensive preflight for owned or authorized projects, without Android compilation or automatic remediation.

| Command | Purpose |
| --- | --- |
| `scan` | Candidate detection in Android manifests, Kotlin/Java and workflow text |
| `regression` | Compare candidate counts between source snapshots |
| `evidence` | Summarize authorized logs without raw lines |
| `bug` | Check reproduction, diagnosis, change and regression evidence digests |
| `gate` | Review audit records and flag unresolved blockers |
| `tools` | Detect optional security executables without running them |

```bash
python3 scripts/security_engine.py --help
python3 scripts/security_engine.py scan /path/to/project
python3 scripts/security_engine.py tools
```

Candidates are not confirmed vulnerabilities. Review context, coverage, reproducibility and independent evidence. The protected release controller is authoritative for the GitHub Actions enterprise route only. See [security v6](references/security-v6.md) for contracts and limitations.

## Engineering toolbox

Run commands from the skill directory. Start with the relevant CLI's `--help`.

| Tool | Purpose |
| --- | --- |
| [`create_project.py`](scripts/create_project.py) | Native project scaffolding |
| [`controller.py`](scripts/controller.py) | Persistent state, budget, guarded dispatch and reconciliation |
| [`engine.py`](scripts/engine.py) | Project, CI and artifact verification |
| [`quality_engine.py`](scripts/quality_engine.py) | Design, SQLite, motion, safety, planning and reports |
| [`security_engine.py`](scripts/security_engine.py) | Defensive candidate scanning and bug evidence review |
| [`audit.py`](scripts/audit.py) | Source inventory, comparison and APK inspection |
| [`performance.py`](scripts/performance.py) | Repeated measurements and authorized PSS collection |
| [`dependency_graph.py`](scripts/dependency_graph.py) | Resolved CI runtime inventory |
| [`supply_chain.py`](scripts/supply_chain.py) | Maven SBOM and optional OSV queries |
| [`release_manager.py`](scripts/release_manager.py) | Signer, version, release and authenticated store preflight |
| [`store_ready.py`](scripts/store_ready.py) | Offline listing and evidence checks |
| [`check_wrapper.py`](scripts/check_wrapper.py) | Gradle Wrapper integrity verification |

<details>
<summary><strong>Offline design and quality examples</strong></summary>

```bash
python3 scripts/quality_engine.py --help
python3 scripts/quality_engine.py palette '#356AC3' ./design-output
python3 scripts/quality_engine.py design-system templates/quality/brand.json ./brand-output --profile STANDARD
python3 scripts/quality_engine.py brand-audit templates/quality/brand.json ./brand-output/brand-tokens.json --profile STANDARD
python3 scripts/quality_engine.py icon '#356AC3' ./icon-output
python3 scripts/quality_engine.py playground '#356AC3' ./preview.html
python3 scripts/quality_engine.py contrast templates/quality/contrast.json
python3 scripts/quality_engine.py motion templates/quality/motion.json
python3 scripts/quality_engine.py schedule templates/quality/tasks.json --max-parallel 3
python3 scripts/quality_engine.py forecast templates/quality/durations.json
python3 scripts/quality_engine.py dashboard templates/quality/builds.json ./dashboard.html
```

[Profile-aware UI/UX and brand design](references/brand-ui-design.md) scales from FAST essential checks to STANDARD design systems, PRODUCTION visual validation and ENTERPRISE traceable brand review. Offline token export and declared-value audit are optional; no new build dependency. Outputs must not already exist. Example inputs are fixtures, not production measurements. HTML previews are concepts, not screenshots of a compiled Android app. The palette is HSL-based, not a complete Material 3 theme. See [command contracts and limitations](references/quality-v5.md).

</details>

<details>
<summary><strong>Maintain or audit an existing application</strong></summary>

Use a writable reports directory outside the target checkout:

```bash
python3 scripts/audit.py inventory /path/to/repo --output /path/to/reports/before.json
python3 scripts/audit.py inspect-apk /path/to/existing.apk
```

After changes, create a fresh inventory and compare with `python3 scripts/audit.py compare BEFORE AFTER`. For structured security reviews, use `python3 scripts/audit.py validate LEDGER FINDINGS --root TARGET`. The inventory is not a behavioral test, sandbox or automated vulnerability scanner. Require authorization for deeper APK analysis.

Read [existing applications](references/existing-apps.md), [APK review](references/apk-review.md) and [security audit](references/security-audit.md).

</details>

## Multi-store distribution

**Build once, distribute the same verified APK where accepted.**

| Destination | Preparation strategy |
| --- | --- |
| GitHub Releases | Stable approved release asset |
| Orion Store | Public app repository and supported submission; catalog approval required |
| Uptodown / Aptoide | Signed APK and accurate listing |
| Samsung Galaxy Store | Check device, seller and SDK requirements |
| Amazon Appstore | Conditional Fire OS compatibility and eligibility |
| F-Droid | Conditional source, license and store-side build requirements |
| Google Play (new apps) | AAB only if explicitly requested and destination requirements are verified |

This framework prepares applications for distribution; it is not itself an Android store app. No destination is automatically contacted or published. Verify current official store policies, distribution rights, privacy disclosures, actual screenshots, package identity, signer and version continuity.

Read [multi-store release preparation](references/distribution.md) and use [the listing template](templates/engineering/store-listing.json) with actual release evidence.

## Repository structure

```text
android-principal-engineer/
├── SKILL.md       # Legacy entry and released version metadata
├── skills/        # Twelve v7 module manifests
├── AGENTS.md      # Repository guidance
├── agents/        # 25 role profiles
├── adapters/      # Runtime installation
├── engines/       # Shared offline quality modules
├── policies/      # Release and operational controls
├── prompts/       # Task contracts
├── references/    # On-demand technical guidance
├── scripts/       # Executable engineering tools
├── templates/     # Native starters and example inputs
├── benchmarks/    # Measurement guidance
├── evals/         # Agent evaluation scenarios
├── tests/         # Local tests and recorded evidence
└── docs/          # Additional documentation
```

## Validation & limits

The [v10.1.0 evidence record](docs/v10.1-candidate-validation.md) identifies the implementation candidate and the identical-tree production merge. On 2026-12-12, 397 Python tests, Bandit, Semgrep, real Native Kotlin and Compose smoke builds with disposable test signing, dependency inventories/OSV checks, and public provider validation passed on the production merge. All sixteen technical gates were evidenced on the implementation candidate, including owner-reported ChatGPT and AntiGem host execution and an explicitly authorized synthetic Build Scan. Documentation follow-ups are not independently recertified merely by inheriting this record. No production app signer, device performance, store approval or comparative agent certification is claimed.

### Historical v6.1.2 evidence

| Check | Recorded status for v6.1.2 |
| --- | --- |
| Local Python tooling tests | **146/146 passed** (141 inherited + 5 new) |
| Git comparison and SQLite fixtures | Executed locally |
| PNG/XML generation and HTML escaping | Executed locally |
| Encrypted transfer fixture | Inherited OpenSSL tests passed |
| Android compilation on GitHub Actions | Pending real project validation |
| Production signing and device tests | Pending |
| Independent agent evaluations | Pending |
| Store submission and approval | Pending |

```bash
python3 -m unittest discover -s tests -v
```

These are local tooling tests, not proof of Android execution, store approval or independent agent behavior. The guard is advisory; evidence hashes do not authenticate agent execution. The scheduler does not spawn agents. Device, migration and accessibility claims require actual release evidence. No Android build or GitHub Actions dispatch was performed during v6.1.2 local validation.

Read the [v6.1.2 validation report](tests/validation-v6.1.2.md) and [historical v5 report](tests/validation.md) for test coverage, limitations and design decisions.

## Documentation

| Start here | Deep dive |
| --- | --- |
| [SKILL.md](SKILL.md) | Agent contract and workflow |
| [Security and bug intelligence v6](references/security-v6.md) | Defensive preflight and evidence review |
| [Quality engineering v5](references/quality-v5.md) | Offline tools and examples |
| [Operational control v4](references/operational-v4.md) | State, budget and dispatch |
| [GitHub Actions](references/github-actions.md) | Secure release pipeline |
| [Engineering loop](references/engineering-loop.md) | Specifications, TDD and diagnosis |
| [Security policy](SECURITY.md) | Security considerations |
| [Versioning policy](policies/versioning.md) | SemVer, Android versionCode and immutable release rules |
| [Application documentation policy](policies/app-documentation.md) | Professional app README, verified credits, community, About UI and license notices |
| [Sources](SOURCES.md) | Upstream inspiration and references |
| [Changelog](CHANGELOG.md) | Version history |

## Project team & contributors

<table>
<tr>
<td align="center" width="140">
<a href="https://github.com/latanvillegas"><img src="https://avatars.githubusercontent.com/u/103372022?v=4" width="96" alt="latanvillegas GitHub avatar"></a><br>
<a href="https://github.com/latanvillegas"><strong>@latanvillegas</strong></a><br>
<sub>Project owner & maintainer</sub>
</td>
<td valign="middle">

Project direction, engineering requirements, architecture and release governance.

The repository's [contributor graph](https://github.com/latanvillegas/android-principal-engineer/graphs/contributors) and [commit history](https://github.com/latanvillegas/android-principal-engineer/commits/main/) are the authoritative public records of contributions. The maintainer reviews proposed changes and controls release authorization.

</td>
</tr>
</table>

### Contributors & collaborators

Contributions can include code, documentation, reproducible bug reports, tests, security review and design feedback. GitHub commit attribution reflects actual recorded work; collaborator access is a separate repository permission and is not inferred from contribution counts. External project authors are acknowledged separately below.

[![Contributors](https://img.shields.io/github/contributors/latanvillegas/android-principal-engineer?style=for-the-badge)](https://github.com/latanvillegas/android-principal-engineer/graphs/contributors)
[![Pull requests](https://img.shields.io/github/issues-pr/latanvillegas/android-principal-engineer?style=for-the-badge)](https://github.com/latanvillegas/android-principal-engineer/pulls)

[View contributors](https://github.com/latanvillegas/android-principal-engineer/graphs/contributors) · [View commit history](https://github.com/latanvillegas/android-principal-engineer/commits/main/) · [View pull requests](https://github.com/latanvillegas/android-principal-engineer/pulls)

## Contributing

Proposals and feedback are welcome. Before submitting substantial changes, discuss the scope and compatibility impact through an issue. Respect the project's [versioning policy](policies/versioning.md), [release contract](policies/release-contract.md) and [security policy](SECURITY.md).

1. Review [SKILL.md](SKILL.md) and [AGENTS.md](AGENTS.md).
2. Describe the problem, expected behavior and proposed acceptance criteria.
3. Use a focused branch and Conventional Commits; avoid unrelated changes.
4. Run the local Python tooling tests and include reproducible evidence and any unexecuted checks.
5. Submit a pull request with compatibility impact, test evidence and documentation changes for maintainer review.

Do not submit credentials, private logs, signing keys, proprietary APKs or unauthorized third-party data. Use trusted local compilation or authorized CI; enterprise controls are conditional. Do not dispatch builds merely to validate documentation.

## Acknowledgements & upstream inspiration

Thank you to the authors and maintainers of the public engineering resources that informed this framework. These are design references, not claimed project contributors, affiliations, endorsements or bundled dependencies.

| Area | Selected resources |
| --- | --- |
| Engineering workflows & TDD | [Matt Pocock — Skills](https://github.com/mattpocock/skills), [Superpowers](https://github.com/obra/superpowers), [Addy Osmani — Agent Skills](https://github.com/addyosmani/agent-skills) |
| Security & bug intelligence | [Cloudflare Security Audit Skill](https://github.com/cloudflare/security-audit-skill), [Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter), [gstack](https://github.com/garrytan/gstack) |
| Design, motion & assets | [Jezweb Claude Skills](https://github.com/jezweb/claude-skills), [Emil Kowalski — Skills](https://github.com/emilkowalski/skills), [Hyperframes](https://github.com/heygen-com/hyperframes) |
| Agents & runtime patterns | [wshobson/agents](https://github.com/wshobson/agents), [Claude Cookbooks](https://github.com/anthropics/claude-cookbooks), [Claude Plugins](https://github.com/anthropics/claude-plugins-official), [Awesome Copilot](https://github.com/github/awesome-copilot) |
| Data, documentation & experiments | [Knowledge Work Plugins](https://github.com/anthropics/knowledge-work-plugins), [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), [Hugging Face Skills](https://github.com/huggingface/skills), [OpenAI Agents JS](https://github.com/openai/openai-agents-js) |

See [SOURCES.md](SOURCES.md) for the full attribution record and technical references. The framework's local tooling is independently authored; no upstream endorsement is implied.

## Community & support

| Channel | Purpose |
| --- | --- |
| [Issues](https://github.com/latanvillegas/android-principal-engineer/issues) | Bug reports, reproducible problems and feature proposals |
| [Pull requests](https://github.com/latanvillegas/android-principal-engineer/pulls) | Reviewed improvements and documentation |
| [Releases](https://github.com/latanvillegas/android-principal-engineer/releases) | Stable versioned skill packages and checksums |
| [Security policy](SECURITY.md) | Report confirmed security issues privately to the maintainer |
| [Stars](https://github.com/latanvillegas/android-principal-engineer/stargazers) / [Forks](https://github.com/latanvillegas/android-principal-engineer/forks) | Follow the project or explore its development history |

### License and usage

The project material covered by the contributors' rights is licensed under [Apache License 2.0](LICENSE) (SPDX: `Apache-2.0`), as authorized by the owner on 2026-12-07. See [NOTICE](NOTICE) and [SOURCES.md](SOURCES.md) for attribution. Independent third-party dependencies and trademarks retain their own terms; referenced projects are not granted a license by this repository. Existing historical releases and tags are not rewritten.

---

<div align="center">

**Engineering discipline. Evidence over assumptions. One verified release APK.**

[Back to top](#android-principal-engineer) · [Source references](SOURCES.md) · [Version history](CHANGELOG.md) · [Contributors](#project-team--contributors) · [Support](#community--support)

</div>

## Product lifecycle toolkit (optional)

[Product research, copy, SEO/ASO/AEO and keyword analysis](references/product-lifecycle.md), [payment architecture](references/payments.md) and [subscriptions](references/subscriptions.md) are available across all four profiles. Offline review and synthetic simulation do not make live API calls. Keyword reports export JSON/CSV by default and XLSX only with explicit --xlsx and installed openpyxl. No Android dependency, tracking, account connection or extra build gate is introduced.

### Dynamic skill discovery

Discover additional public skills only when a task benefits from them. Search GitHub Topics and GitLab public projects, then inspect pinned source and review licenses and permissions; never automatically install discovered code. See [dynamic skill discovery](references/dynamic-skill-discovery.md).

### Universal Skill Discovery

18 potential sources (six public metadata API adapters, eight scoped web routes, four authorized workspace routes). Discover relevant skills only when needed, rank and deduplicate public candidates, optionally cache public metadata, and inspect pinned source with supported adapters. See [provider coverage and commands](references/universal-skill-discovery.md). No automated installation or extra build dependency.

### Universal Resource Discovery

The general research route covers 33 potential sources and task-specific resource types, not just agent skills. Search applications, libraries, SDKs, examples, documentation, source, tests, fixes, pipelines, design resources and other relevant material. Use the [resource routing and CLI reference](references/universal-resource-discovery.md); existing skill-specific commands are preserved.

### Real verification

Unit regression tests are separate from the Real integration validation workflow (real public API requests and real native/Compose release-only smoke builds). See [verification policy](references/verification-policy.md). No mocked result establishes live access or successful compilation.
 

### No emulator dependency

No profile or compilation environment builds, downloads, installs, creates or starts an emulator. Release compilation uses the required JDK, Gradle, SDK platform and Build Tools only. Runtime checks are separate, explicitly requested and use an already available authorized device. The portable signing validation is manual-only, release-only and does not provision an emulator.

### Final artifact lifecycle

Normal GitHub CI uploads only the selected file. ENTERPRISE retains the encrypted CMS handoff for one day on failed signing, then removes it after verified final upload using a separate job with Actions write permission and no signing secrets. A successful workflow leaves exactly one app-release-apk artifact. Final retention inherits repository settings. No emulator, debug, AAB or extra Android deliverable by default. Never recompile to fix artifact cleanup; recover only the failed cleanup job.

### External resource discovery

Use `android-resource-discovery` for external skills, libraries, public reference apps, upstream fixes and technical research when useful. Optional `--github-cli` uses an existing authorized login for public metadata; `catalog-find` uses an already installed reviewed Skills CLI. See [external discovery](references/external-discovery.md). No automatic third-party installation.

## v8 development roadmap and evidence history
The first knowledge-awareness increment adds mandatory current verification, open-world multilingual research, recent technology news and manufacturer-neutral discovery. See [roadmap](docs/v8-roadmap.md), [knowledge policy](policies/knowledge-awareness.md), and [paired benchmark suite](benchmarks/README.md). No v8 certification or real agent score is claimed. Existing 13 modules and release contracts remain in place.

The second v8 increment adds [adaptive execution](policies/adaptive-execution.md), scoped evidence conflict triage and an optional real external session collector. No agent benchmark has been certified.

Third v8 increment: commit-named development archives, real provider diagnostics and comparative release evidence preflight. See [benchmark instructions](benchmarks/README.md). These are unreleased development snapshots; do not label them v8 stable or replace the published v7.1.1 package.

Build intelligence on demand for new and resumed projects: normal logs by default, optional local profiling or explicitly requested consented branch Build Scan. See [build intelligence](docs/build-intelligence.md). No production public scans or unauthorized disclosure.

Build Security Intelligence: [shared policy](policies/build-security-intelligence.md), private CI signing storage, known credential guards before branch instrumentation, explicit cleanup and masking of used PEM components. No absolute redaction or deletion guarantee.

### Technical validation vs comparative certification
A technically validated skill release requires the full technical gates and explicit review/authorization, not 7,840 independent model sessions. The full comparative protocol remains available and unchanged, separately budget-authorized. No model score or universal runtime compatibility is implied by technical release. See [candidate validation](docs/v8-candidate-validation.md) and [benchmark contract](policies/benchmark-contract.md).

## Optional external capability registry (development)
The existing skills and specialists can route relevant capability gaps to the additive [external capability registry](references/external-capabilities.md). Use `python3 scripts/capability_engine.py list`, `plan` or an explicitly authorized `refresh` with an external state path. Upstream observations are candidates for review, not automatic installations, trusted dependencies or a new build gate. The core remains functional without external providers.

## v11 development candidate
The published v10.1.0 baseline remains immutable. v11.0.0 changes the public development Release Preview signing contract: new compilations use temporary independently generated keys, and existing Preview installations may require reinstalling. Preserve production application IDs, official signers, CLI commands, installation paths, creative design and existing capabilities. See [migration and evidence](docs/v11-candidate-validation.md). Historical [v10.1 evidence](docs/v10.1-candidate-validation.md) is retained and is not a pass for this candidate. No publication or comparative certification is claimed.


## Scope-aware framework CI

Ordinary development checks and ChatGPT packaging follow changed files. AntiGem/portable exports and additional evaluation plans are available on demand; security and dependency checks retain their reviewed gates. Full manual validation is required for release readiness. See [framework CI policy](docs/ci-scope.md). Framework CI scope does not change production APK build templates or production signing policy. Development Preview signing follows the current branch test guide.

## Optional repository code intelligence (development)
Use [Code Intelligence](references/code-intelligence.md) for targeted structural and semantic retrieval, commit-aware incremental reuse, impact analysis and Android resource coverage. The optional first-party [Adaptive Code Intelligence CLI](references/adaptive-code-intelligence.md) provides scoped Python AST, Android resource and lexical analysis, content-hash reuse and bounded reverse file impact. SpannerCG and CodeGraph are research-only references: never install or execute either, even temporarily. Git, source search and existing language tooling remain available. This capability adds no skill, role, automatic indexer, cloud dependency or build gate.
