# Sources and adaptation
Reviewed public upstream documentation on 2026-11-29. These sources informed the design; the new Python tooling, templates and Android-specific workflow are independently authored, not verbatim upstream code or a vendored dependency. Both upstream repositories identify their licenses as MIT. Their original validators and agent harnesses are not bundled; no upstream endorsement is implied.

- Matt Pocock, Skills for Real Engineers: https://github.com/mattpocock/skills — composable engineering guidance, shared terminology and ADRs.
- TDD: https://github.com/mattpocock/skills/blob/main/skills/engineering/tdd/SKILL.md — observable interface tests and small vertical slices. Our adaptation uses autonomous default test-boundary choices except when user clarification is indispensable, separates review/refactor, and requires Android CI evidence.
- Diagnosing bugs: https://github.com/mattpocock/skills/blob/main/skills/engineering/diagnosing-bugs/SKILL.md — reproducible feedback and hypothesis checks. Our adaptation prohibits local Android builds.
- Cloudflare, Security Audit Skill: https://github.com/cloudflare/security-audit-skill — phased audit, coverage ledger and separate finding validation.
- Mobile audit: https://github.com/cloudflare/security-audit-skill/blob/main/skills/security-audit/DESKTOP-MOBILE-AND-LOCAL-IPC.md — mobile trust boundaries.
- Release audit: https://github.com/cloudflare/security-audit-skill/blob/main/skills/security-audit/SUPPLY-CHAIN-AND-RELEASE.md — CI and artifact trust handoffs.

The audit tooling checks declared data and current file hashes. It does not spawn agents, enforce a sandbox, run vulnerability scanners or authenticate evidence. The user-facing language and Actions-only policy are project-specific additions.

Distribution and CI references are listed in `references/distribution.md` and `references/ci-economy.md`.

## Version 3 design references
The following previously reviewed sources inspired task contracts, declarative component architecture and conditional specialist routing. No upstream source is vendored and no endorsement is implied.
- https://github.com/f/prompts.chat
- https://github.com/react/react
- https://github.com/Jeffallan/claude-skills

Technical references consulted for v3:
- https://docs.github.com/en/rest/actions/workflow-runs
- https://docs.github.com/en/rest/actions/artifacts
- https://cli.github.com/manual/gh_api
- https://developer.android.com/guide/practices/page-sizes
- https://developer.android.com/develop/ui/compose/setup-compose-dependencies-and-compiler
- https://developer.android.com/develop/ui/compose/bom
- https://gradle.org/release-checksums/
- https://docs.gradle.org/current/userguide/gradle_wrapper.html
- https://google.github.io/osv.dev/post-v1-querybatch/

## Version 4 design references
The eight sources below were reviewed in the preceding design discussion. They inspire modular role selection, portable skills, persistent state, measured evaluation and lean context. No upstream code or dependencies are vendored, and no endorsement or compatibility certification is implied.
- https://github.com/wshobson/agents
- https://github.com/jezweb/claude-skills
- https://github.com/anthropics/claude-cookbooks
- https://github.com/K-Dense-AI/scientific-agent-skills
- https://github.com/github/awesome-copilot
- https://github.com/anthropics/claude-plugins-official
- https://github.com/anthropics/knowledge-work-plugins
- https://manus.im/app/skills

Technical documentation checked for v4:
- https://docs.github.com/en/actions/reference/security/secure-use
- https://docs.github.com/en/actions/tutorials/store-and-share-data
- https://docs.github.com/en/rest/actions/workflow-jobs
- https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs
- https://raw.githubusercontent.com/actions/download-artifact/d3f86a106a0bac45b974a628896c90dbdf5c8093/action.yml
- https://docs.gradle.org/current/userguide/gradle_wrapper.html
- https://docs.github.com/en/copilot/concepts/customizations/agent-skills
- https://developers.openai.com/api/reference/cli

## Version 5 design references
The following user-supplied sources were identified in the preceding design review. This implementation adapts the proposed patterns using independently authored local tooling; no upstream code is vendored, and no claim of re-review or compatibility certification is made for this implementation turn. Web/video/ML ideas are optional and not Android build dependencies.

- Design tokens: https://github.com/jezweb/claude-skills/tree/main/plugins/design-assets/skills/color-palette
- Visual design: https://github.com/emilkowalski/skills/tree/main/skills/emil-design-eng
- Motion review: https://github.com/emilkowalski/skills/tree/main/skills/review-animations
- Interactive preview: https://github.com/anthropics/claude-plugins-official/tree/main/plugins/playground/skills/playground
- SQL patterns: https://github.com/anthropics/knowledge-work-plugins/tree/main/data/skills/sql-queries
- Graphic resources: https://github.com/jezweb/claude-skills/tree/main/plugins/design-assets/skills/favicon-gen
- Mermaid documentation: https://github.com/K-Dense-AI/scientific-agent-skills/tree/main/skills/markdown-mermaid-writing
- Motion continuity: https://github.com/heygen-com/hyperframes/tree/main/.claude/skills/cut-the-curve
- Local dashboard: https://github.com/anthropics/knowledge-work-plugins/tree/main/data/skills/build-dashboard
- Skill evaluation: https://github.com/obra/superpowers/tree/main/skills/writing-skills
- Measured optimization: https://github.com/addyosmani/agent-skills/tree/main/skills/performance-optimization
- Parallel planning: https://github.com/obra/superpowers/tree/main/skills/dispatching-parallel-agents
- SQL optimization: https://github.com/wshobson/agents/tree/main/plugins/developer-essentials/skills/sql-optimization-patterns
- Diagnosis: https://github.com/mattpocock/skills/tree/main/skills/engineering/diagnosing-bugs
- Operational safety: https://github.com/garrytan/gstack/tree/main/careful
- Error recovery: https://github.com/addyosmani/agent-skills/tree/main/skills/debugging-and-error-recovery
- Specification: https://github.com/addyosmani/agent-skills/tree/main/skills/spec-driven-development
- Branch closure: https://github.com/obra/superpowers/tree/main/skills/finishing-a-development-branch
- Optional prototyping: https://github.com/huggingface/skills/tree/main/skills/huggingface-gradio
- Optional ML: https://github.com/huggingface/skills
- Optional JS tooling: https://github.com/openai/openai-agents-js/tree/main/.agents/skills/pnpm-upgrade
- TDD: https://github.com/mattpocock/skills/tree/main/skills/engineering/tdd

- https://github.com/elementalsouls/Claude-BugHunter — v6 defensive triage, evidence hygiene and regression methodology; no upstream source imported.

## Unreleased v7 UI/UX and brand references
Reviewed the user-supplied skill instructions and UI mockup script. Independently authored Android-specific adaptations; no upstream code, Acme brand, iOS layout presets or MuAPI/Flux dependency imported.
- https://github.com/SamurAIGPT/Generative-Media-Skills/tree/main/library/visual/ui-design — component hierarchy, visual tokens and optional mockups.
- https://github.com/anthropics/claude-cookbooks/tree/main/skills/custom_skills/applying-brand-guidelines — approved brand roles, consistent typography and explicit compliance review.

## Extended v7 capabilities — 13 reviewed sources
The reviewed sources and adaptation scope are recorded in references/skill-catalog.json (10 GitHub skill references and three user-supplied archives: skill-creator (1).zip, internet-skill-finder.zip, photoshop-playbooks.zip). The individual Manus web skill was not verified and is excluded. Implementations are independently authored and scoped to Android engineering; no upstream scripts, proprietary brand assets, external API accounts or licenses are imported. Review source licenses before any future code reuse. See references/extended-capabilities.md for actual features and limits.

## Unreleased v7 product lifecycle — seven additional sources
Independently authored adaptations; no upstream scripts or browser credentials imported. Reviewed Agent Reach (read-only fallback and session limits), marketing skills ai-seo, copy-editing and churn-prevention, Stripe official best-practices (payments/security/billing), i-have-adhd (optional concrete presentation only, no medical assumptions), and user-provided keyword-research.zip (scope-aware schema and export). Copy-editing duplicate counted once. See references/skill-catalog.json. Official Google Play payment policy and PyPI openpyxl 3.1.5 verified 2026-12-01; consult live provider docs before implementation. No live provider integration or endorsement claimed.

## Public skill discovery sources
- https://github.com/topics/skills — repository discovery, not vetted skill certification.
- https://docs.github.com/en/rest/search — repository search API.
- https://docs.gitlab.com/user/duo_agent_platform/customize/agent_skills/ — Agent Skills compatibility and runtime guidance.
- https://docs.gitlab.com/api/projects/ and https://docs.gitlab.com/api/repositories/ — public project and tree discovery.
- https://docs.gitlab.com/api/repository_files/ — pinned source inspection.
Reviewed on 2026-12-01. No external implementation is vendored.

## Universal discovery references
- https://skills.sh/ and https://gitverse.ru/marketplace/skills — specialized catalogs.
- https://docs.gitea.com/api/operations/repo-search/ — repository search; https://docs.gitea.com/api/operations/get-tree/ — tree API; https://docs.gitea.com/api/operations/repo-get-single-commit/ — commit API; https://docs.gitea.com/api/operations/repo-get-contents/ — source API.
- https://forgejo.org/docs/latest/user/api/usage/ — Forgejo instance API. Fixed public instances are not guaranteed reachable.
- https://gitee.com/api/v5/swagger and https://gitee.com/openeuler/go-gitee/blob/3284d947aa89e38815cb6ffd3cdfe40566e512aa/docs/SearchApi.md — Gitee repository search documentation; anonymous live access not established.
- https://sourcecraft.dev/, https://gitflic.ru/, https://gitcode.com/, https://atomgit.com/, https://sourceforge.net/ — public research routes, not bundled HTTP adapters.
- https://azure.microsoft.com/products/devops, https://bitbucket.org/, https://help.aliyun.com/en/yunxiao/, https://coding.net/ — authorized workspace routes; no bundled authenticated adapter.
Reviewed documentation and registry routes on 2026-12-01. No external code imported or private account access claimed.

## General technical research routes
Additional scoped web destinations: https://developer.android.com/, https://kotlinlang.org/docs/, https://docs.gradle.org/, https://central.sonatype.com/, https://maven.google.com/, https://www.npmjs.com/, https://pypi.org/, https://docs.flutter.dev/, https://pub.dev/, https://reactnative.dev/, https://f-droid.org/, https://stackoverflow.com/, https://developer.mozilla.org/, https://www.w3.org/, https://issuetracker.google.com/. These are potential public research routes; no live connectivity or package integration asserted.

## CI action provenance (2026-12-01)
Verified release tags and commit objects through the public GitHub API: actions/checkout v7.0.1 3d3c42e5aac5ba805825da76410c181273ba90b1; actions/setup-java v6.3.0 d1374f8ac74474200d16ef8ecee22c7ae7a51880; gradle/actions/setup-gradle v6.4.1 8da46b539cd8fe6ab27ca75128919a18d757604c; actions/upload-artifact v7.0.2 cf430e030ddbb5b0abf93d22962f4752f3646cd9; actions/download-artifact v8.0.2 9000827ccba6bdab643e8b6fd33ac0654aef8333. Node 24 actions replace older pins. Actual CI execution is independently verified by workflow logs.

## Artifact lifecycle
- https://docs.github.com/en/rest/actions/artifacts — list artifacts by run and delete by ID, Actions write permission and HTTP 204.
- https://github.com/actions/upload-artifact/blob/cf430e030ddbb5b0abf93d22962f4752f3646cd9/action.yml — pinned Node.js 24 action; repository-default retention (0).
Actual lifecycle probe run 46690885960 passed on 2026-12-01; no production signature claimed.

## Principal refinement — 2026-12-03
Reviewed public repository README documentation for four user-supplied sources. Adapted concepts independently for Android; no upstream code, scripts, hooks, benchmarks, reference logos or plugins are bundled. This is not a pinned source-code audit, license grant for third-party trademarks, or runtime compatibility certification.

- https://github.com/pbakaus/impeccable — targeted critique, technical audit, product/design context, edge cases and reusable patterns; browser-specific tooling excluded.
- https://github.com/DietrichGebert/ponytail — reuse-first engineering, scoped review, debt tracking and measured optimization; no forced intensity modes or borrowed benchmark results.
- https://github.com/kaankiziltug/logo-design-skill — original identity process, small-size and monochrome checks, editable SVG; no third-party reference marks imported.
- https://github.com/ayghri/i-have-adhd — direct action-oriented communication; no medical inference, artificial time estimates or arbitrary length caps.

## External discovery refinement — 2026-12-03
- https://github.com/vercel-labs/skills/tree/main/skills/find-skills — reviewed Find Skills instructions (SKILL.md blob a41bdd074bb587afd861332cf2f473f3154de4d7), package CLI entry and documented telemetry flags; catalog discovery and optional preinstalled CLI only.
- User-provided internet-skill-finder.skill — reviewed SKILL.md and fetch_skills.py; adapted the existing-login search and bounded metadata cache concepts. No copied script, cache, import URL or fixed rate-limit claim.
- User-provided github-gem-seeker.skill — reviewed SKILL.md; adapted reuse-first discovery and attribution, not automatic installation or star-based quality tiers.
No upstream code or private cache is bundled; source and license review remain necessary for selected candidates.

## Forge search pagination correction — 2026-12-03
- https://docs.gitea.com/api/operations/repo-search/ — documented public visibility, source, archive and sort parameters; apply before pagination while retaining independent client-side checks.
- Real integration run 47151922889: native and Compose release smoke jobs passed; GitHub, GitLab and Forgejo search/source checks passed; Gitea returned no accepted candidates. The cause of the empty result is not proven. The filtered query and aggregate response diagnostics are a corrective hypothesis, not a verified live fix until fresh CI evidence exists.

## AntiGem native plugin adapter — 2026-12-03
- https://github.com/SantoshKurmi/antigem/blob/standalone/extension_docs/skills.md (blob ab761f990461aa9b6373238c8ce78fdbeb9b5345) — skills-only plugin layout, built-in get_skills/get_skill/get_skill_file and ZIP import.
- https://github.com/SantoshKurmi/antigem/blob/standalone/extension_docs/README.md (blob 4ecf1ded7a5ea1a285cef0dd8a5782f1381e2bae) — manifest and native plugin workflow. No upstream runtime code copied. Actual host import not yet verified.

## External capability candidates (2026-12-07)
See [external capability registry](references/external-capabilities.json) and [integration contract](references/external-capabilities.md) for user-selected upstream leads, including earlier discussion sources. These are candidate references, not vendored code, audited dependencies, licensed assets or approved installations. Actual reuse requires immutable source inspection, license evidence and attribution. No upstream code copied in this increment.

## Code intelligence candidates (2026-12-20)
- https://github.com/cloudspannerecosystem/spannercg/tree/b4f30132ff1c80596efc96154861bfd3c344b17d — inspected kernel, SQLite adapter, SCIP overlay, MCP and incremental sync. The declared 0.1.19 implementation includes a local indexing route; Android runtime and provider dependency security remain unverified.
- https://github.com/colbymchenry/codegraph/releases/tag/v1.6.7 and https://github.com/colbymchenry/codegraph/issues/1550 — local alternative; release assets lack Android ARM64 and the Android support issue was open at review.
- https://github.com/scip-code/scip — language-independent index protocol.
No upstream code, binaries, credentials or services are bundled. A user-reported AntiGem Android ARM64 preflight showed Node 26.13.1, node:sqlite/FTS5, WASM and worker threads operational; it was not a provider installation or benchmark. Findings are candidate-selection evidence, not universal compatibility or comparative certification.


### Adaptive Code Intelligence (first-party implementation)
- https://github.com/cloudspannerecosystem/spannercg/blob/b4f30132ff1c80596efc96154861bfd3c344b17d/src/db/spanner-push.ts and https://github.com/cloudspannerecosystem/spannercg/blob/b4f30132ff1c80596efc96154861bfd3c344b17d/src/extraction/scip-adapter.ts — research on incremental invalidation and provenance; MIT (Google LLC and Colby Mchenry), no imported code or runtime.
- https://github.com/colbymchenry/codegraph/blob/6b9839fe13e62d8ea2836f49dbd043b0ef05b398/src/mcp/answer-freshness.ts — research on bounded content-hash revalidation.
- https://github.com/colbymchenry/codegraph/blob/6b9839fe13e62d8ea2836f49dbd043b0ef05b398/src/mcp/explore-dedup.ts and https://github.com/colbymchenry/codegraph/blob/6b9839fe13e62d8ea2836f49dbd043b0ef05b398/src/graph/traversal.ts — research on range subtraction and bounded traversal; MIT (Colby Mchenry), no imported code or runtime. Both upstreams remain research-only, no installation or execution.
