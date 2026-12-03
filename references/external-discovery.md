# External resource discovery: reuse before reinvention

This is a task-driven extension of the existing 33 potential source routes and 18 skill sources, not a replacement registry or a new gate. Use it for real capability gaps, explicit searches, and useful reuse opportunities in new or existing applications. Do not search merely to fill a quota. Preserve the active profile and leave the build environment unresolved for non-build tasks.

## Adapted methods

- Vercel Find Skills: check the Skills.sh catalog and search narrowly by capability. If a reviewed version of the Skills CLI is already installed, the optional catalog-find command can use its find subcommand; no automatic npm/npx bootstrap or global installation. Install counts are discovery hints only.
- Internet Skill Finder (user-provided): reuse the already authenticated GitHub CLI for bounded public repository search and the existing explicit metadata cache with expiry. Do not import the historical cache, hardcoded repository list, absolute paths or Manus import URLs. Do not claim a fixed rate limit.
- GitHub Gem Seeker (user-provided): use task/language/library/tool/alternative queries to find existing solutions and credit actual reused projects. Prefer real fit, maintenance, compatibility, security and verified license over popularity. No automatic installation or unreviewed execution.

## Commands from the skill core

```sh
python3 scripts/multi_skill.py route resource-discovery
python3 scripts/skill_engine.py search-resource github "android compose accessibility" --kind library --limit 10
python3 scripts/skill_engine.py search-resource github "android testing" --kind skill --limit 10 --github-cli
python3 scripts/skill_engine.py search-resource github "android room migration" --kind library --github-cli --cache-output /path/to/new-public-cache.json
python3 scripts/skill_engine.py read-cache /path/to/new-public-cache.json github "android room migration" --max-age-minutes 60
python3 scripts/skill_engine.py search-resource skills-sh "android testing" --kind skill
python3 scripts/skill_engine.py catalog-find "android testing"
```

The default search uses existing anonymous public adapters or returns a scoped web route. The optional --github-cli transport uses the existing trusted gh login, a fixed github.com GET repository-search endpoint, public/non-archived filters and a bounded result count. It does not authenticate, change credentials, search private repositories, execute source or dispatch CI. Do not enable it without existing authorization to use that login. No automatic fallback after access/rate-limit failures. Scan and inspect selected public source using existing pinned-source tools, independently of authenticated metadata search.

The optional catalog-find command requires an already installed and reviewed Skills CLI in trusted PATH. It never runs npx, add, update or an installer. It disables telemetry using the documented flags, bounds execution time and output, and returns untrusted plain text; it does not certify a candidate or provide an installation permission. These CLI transports are not a sandbox. If missing or failing, use an available authorized web catalog or finish from other adequate evidence; respect access restrictions. Do not forward confidential keywords or user files.

The existing cache is explicit, metadata-only, fresh-path and expiry-controlled (1–1440 minutes); use separate cache files for each resource kind/search scope. No stale cache is used as verified evidence. Revalidate actual source, license and compatibility before reuse. No bundled third-party cache, tokens or scripts.

## Review before reuse
Use the existing scan-resource/inspect-resource commands to retrieve relevant pinned text, review the actual license and referenced scripts, dependency and runtime requirements, security behavior, current maintenance and target compatibility. A candidate, static hash, or catalog popularity is not proof of quality or safety. Prefer scoped, pinned, authorized project dependencies; review and obtain required authorization before installing a new external skill or tool. Do not change global skills, credentials, publication state or build host implicitly. Record project URLs, commit/version, applicable attribution, checks and blockers. Return to the owning engineering specialist to implement and verify the requested outcome.
