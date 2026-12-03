# Resource intelligence, v7.1 development

The existing 33 research routes and v7.0 CLI behavior remain available. For typed repository searches, use the optional ranking mode:

```sh
python3 scripts/skill_engine.py search-resource github "android jetpack compose" --kind library --github-cli --ranked
python3 scripts/skill_engine.py search-resource github "android media3" --kind sdk --ranked
python3 scripts/skill_engine.py search-resource github "android testing" --kind skill --ranked
```

Up to three distinct queries (original plus fixed type-specific refinements) collect at most 30 entries each using the existing public or explicitly authorized GitHub CLI transport. GitHub ranked mode requests stars ordering to diversify retrieval away from recent personal projects; stars are not a minimum or a quality verdict. Deduplicate repository identities across queries; require overlap with at least one specific original term, and rank specific-term coverage before type fit, original-query coverage, title/topic coverage, activity and bounded popularity. For Android library/SDK/dependency searches, return official Google Maven and Android documentation as suggested routes, not live results. Failed requests are reported rather than silently retried or switched to another credential. The requested result limit remains 1–30. Name, topic and description signals distinguish application, library, SDK, skill, tool, plugin, template, example and documentation. These are hypotheses, not actual artifact types. Unknown types remain candidates; inferred incompatible types are excluded and counted. Libraries and SDKs overlap. Relevance precedes activity and bounded popularity. No LLM, paid service or new credential is required; the ranked mode may make up to three bounded public metadata requests. Query provider coverage and recency limitations are preserved.

Indicators include repository age when present, observed activity age, stars, forks and a declared SPDX hint when available. Missing or future dates are unknown. An old activity date does not mean abandoned; stars do not prove quality. Release history, vulnerabilities, maintenance and compatibility remain unverified. Official registries and documentation should be preferred for Android dependencies, then actual release histories and code inspected. Metadata caches retain the existing public metadata schema only; new ranking evidence must be refreshed when needed.

For an actual license, run scan-resource PROVIDER REPO license --kind license, select a real returned file and use:

```text
python3 scripts/skill_engine.py license-evidence PROVIDER REPO COMMIT PATH BLOB_SHA
```

Use values returned by the pinned scan. If the project uses COPYING or NOTICE, search the actual filename separately. This performs existing pinned text retrieval and Git blob verification, then reports limited text fingerprints (Apache, MIT, GPL family, BSD family, MPL). It does not approve a license, certify SPDX, identify all license terms or grant rights. Inspect the whole file, exceptions, notices, dependencies and requested use. The result can be incomplete or empty; do not equate absence of a fingerprint with absence of a license.

Use the first adequate reviewed solution. For unknown or blocked searches, use available authorized sources or continue implementation without unnecessary dependencies. No automatic package or skill installation and no new mandatory task gate.
