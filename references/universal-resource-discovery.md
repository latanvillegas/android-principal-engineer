# Universal Resource Discovery — task-aware technical research

This is the general research route for Android Principal Engineer. Skills are one possible resource type, not a condition for discovery or implementation. The existing skill-specific CLI remains available for explicit skill research.

Immediately derive research needs from the user's actual task and authorized project/reference. Do not require a profile or build-environment questionnaire. Search only when useful, when the user requests research, or when current official verification is required. If existing capabilities suffice, proceed directly. Do not treat a research budget as a reason to skip mandatory security, compatibility or official documentation checks.

## Resource selection by intent

| User goal | Relevant resources |
|---|---|
| Create a new app | Official SDK/API docs, libraries, sample applications, components, templates, tests |
| Recreate an authorized app or behavior | Open-source reference applications, architectures, design systems, licensed assets, protocols, formats, SDKs, examples |
| Implement functionality | Libraries, SDKs, APIs, code examples, plugins and integration guidance |
| Repair or optimize | Official docs, upstream issues, changelogs, fixes, source, benchmarks and tests |
| Migrate or modernize | Compatibility matrices, migration guides, legacy projects, standards and formats |
| Build or deploy | Gradle docs, pipeline configurations, build tools, package registries and approved CI references |
| Compare options | Official specs, release evidence, actual source, measured tests and license text |
| Discover a skill | Specialized catalogs and actual SKILL.md with referenced files |
| Research other requested technical material | Relevant documentation, tutorials, standards, datasets, assets, tools or repositories, using available authorized readers |

Select resource kinds independently of profile. They include any, skill, repository, application, library, component, example, template, documentation, api, sdk, tool, issue, fix, test, pipeline, design, asset, dataset, legacy-project, license, source, dependency, standard, specification, tutorial, plugin and integration. These labels guide the search and review; a search result does not prove the type or suitability. The agent may use other relevant trusted sources beyond this registry when permitted. Research outside Android is permitted when it supports the requested engineering work; do not invent an unrelated objective.

## Sources and routing

Retain the 18 previously registered sources (GitHub, GitLab, Gitee, Gitea, Forgejo, Codeberg, Skills.sh, GitVerse, GitLab Docs, GitCode, AtomGit, SourceCraft, GitFlic, SourceForge, Azure DevOps, Bitbucket, Aliyun Codeup and Coding.net). Add 15 specialized public web research destinations: Android Developers, Kotlin docs, Gradle docs, Maven Central, Google Maven, npm, PyPI, Flutter docs, pub.dev, React Native, F-Droid, Stack Overflow, MDN, W3C and Android Issue Tracker. These additional destinations are scoped web routes, not integrated package downloads or live HTTP adapters.

For general discovery, use repository search without a skills topic filter; only explicit skill-focused searches apply that filter. Prefer official docs and package registries for library/API compatibility, public reference apps for recreation, official issue trackers and source history for repairs, legacy sources for migration, and relevant ecosystems such as Flutter, web, Python or React Native when indicated by the task. Community posts are leads, not proof. Compare package release metadata with actual documentation and the target project's stable compatible toolchain. Inspect actual source when necessary; do not trust names, popularity, screenshots, snippets or generated claims alone.

## Optional CLI (python3 scripts/skill_engine.py)
- resource-sources: list 33 potential source routes, including the existing 18. Does not query the network.
- resource-plan INPUT_JSON --profile PROFILE: gap covered/partial/missing; keywords generic public technical terms; optional kinds (default any), purpose general/skill/recreation/legacy/documentation/enterprise/repair/implementation/comparison/migration, explicit_search boolean, authorized_enterprise_sources. Returns a plan only. Select appropriate kinds from the request; do not ask user to select them.
- search-resource PROVIDER QUERY --kind any --limit 10: searches general repository metadata through existing six public API adapters. Only kind skill applies the GitHub skills topic. Other registered sources return a scoped web/authorized route; use actual available tools to retrieve them.
- scan-resource PROVIDER REPO QUERY --kind any: locate relevant bounded text paths in pinned trees for GitHub, GitLab, Gitea, Forgejo and Codeberg. Kind filters are filename/directory heuristics, not semantic classification. Includes Kotlin, Java, XML, Gradle, documentation, license, YAML/JSON, web source and other supported text types. Query matches file or repository name; GitHub/GitLab retain ASCII path-query limits. Returns partial status where applicable.
- inspect-resource PROVIDER REPO COMMIT PATH BLOB_SHA: retrieve an exact bounded text resource with Git blob hash verification, same five provider adapters. Inspect discovered regular file paths; reject traversal, binary files, obvious secret paths and build/generated directories. No APK, archive, executable binary, remote includes or automatic execution. File-name exclusions are not a secret scanner; avoid collecting credentials even if publicly exposed. For other providers, use existing authorized read-only tools and record evidence.
- rank-sources INPUT_JSON QUERY --profile PROFILE [--kind KIND]: normalize canonical scoped public links from all 33 registered sources, rank by keyword overlap with requested-kind tie break and report possible duplicates. Candidate kind is declared, not verified. No security/quality score. Public metadata only. The older search-source and scan-source commands remain skill-oriented for backwards compatibility.

## Integration and safeguards
FAST/ STANDARD/ PRODUCTION/ ENTERPRISE retain their existing candidate/provider budgets and security controls. Do not change build host, artifact format, or active profile to perform research. No automatic third-party installation, package upgrade, dependency import, copying proprietary code, asset scraping, posting, publication, payment or collection of personal data. Review actual license, dependencies, permissions, integrity, current compatibility and security before reuse; adapt permitted ideas independently when rights are unclear. Preserve authorized app identity, signing and data. Record sources and actual tests. No invented tool execution, source inspection, live availability or success.

Unit tests verify intent routing, general search construction, path handling, pinned text retrieval and ranking using mocked provider responses. Actual web/connector execution, endpoint availability and source suitability must be verified at use time. Research is not a build dependency, and the default Android output stays exactly one signed verified release APK.

For actual provider evidence run scripts/verify_live_resources.py (real public API calls, no mocks). Follow [actual verification policy](verification-policy.md); unverified providers must not be represented as working integrations. Unit tests are regression coverage only.

Provider evidence is separate from the route catalog. Gitee automatic discovery uses web because anonymous API searches were empty; Codeberg is deferred after HTTP 429. Neither is a verified API. Explicit diagnostics may test these once without retries, respecting access restrictions. Default live checks cover GitHub, GitLab, Gitea and Forgejo only and report PASS_SELECTED plus not_checked; this cannot certify all 33 sources.

For targeted external searches, use [external discovery](external-discovery.md) and the resource-discovery specialist. Optional reviewed CLI transports supplement the existing routes without adding a required tool or a new provider count.
