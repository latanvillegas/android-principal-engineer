# V4 operational control and recovery

> **Scope (unreleased v7):** This describes the GitHub Actions implementation of the ENTERPRISE protected APK workflow/controller. For LOCAL or OTHER CI/CLOUD use [portable enterprise release](enterprise-portable.md). Ordinary builds may use [adaptive build](adaptive-build.md); do not apply these hard requirements universally. Enterprise remains release-only.
Python 3.11+, Git and OpenSSL are required for preflight. GitHub CLI authenticated to GitHub.com is required only for GitHub operations. Run controller commands from the skill root; this controller dispatches GitHub Actions only. Use an existing private state directory outside the target repository. State SQLite stores only identifiers, hashes, state and timestamps; never put tokens, passwords, prompts or raw logs in it. Protect access and back it up securely.

## Mode routing and state
Use `python scripts/controller.py --help` to discover exact CLI arguments. Example with a reviewed commit (shell variables denote values supplied by the operator):

```sh
python scripts/controller.py --db "$STATE_DB" new task-001 MAINTAIN "$OWNER_REPO" "$COMMIT"
python scripts/controller.py --db "$STATE_DB" status task-001
python scripts/controller.py --db "$STATE_DB" advance task-001 NEW PLANNED "$EVIDENCE_SHA256"
```

The mode selects relevant profile names. The runtime agent performs the engineering, tests and reviews; the controller does not run LLMs. A hash is an evidence pointer, not a proof. Store reviewed evidence separately and verify it before advancing. Transitions: NEW → PLANNED → IMPLEMENTING → REVIEWED → CI_PENDING → VERIFIED → DELIVERED; BLOCKED is allowed from nonterminal states and may return to PLANNED. Rework can return from REVIEWED or CI_PENDING to IMPLEMENTING. The task's commit is the initial snapshot; record the actual reviewed commit with the evidence, and make a new release task when the commit changes. Never advance VERIFIED until artifact and all project-required quality checks pass. Resume using status and the external evidence record.

## CI budget and dispatch

```sh
python scripts/controller.py preflight "$CHECKOUT" "$COMMIT"
python scripts/controller.py plan "$OWNER_REPO" "$COMMIT" --budget 110
# Only after applicable authorization and review:
python scripts/controller.py --db "$STATE_DB" dispatch "$OWNER_REPO" "$COMMIT" --budget 110 --root "$CHECKOUT" --authorized
```

110 is an example budget in runner minutes, not a universal recommendation. The planner estimates used minutes by rounding completed job durations up individually, counts historical attempts for that exact commit, reserves the sum of current job timeouts (58 minutes: build 40, sign 15, cleanup 3), and blocks if the budget or three-attempt limit is exceeded. This is not a billing API or monthly quota controller. Active runs for any commit block dispatch. Successful exact-commit runs trigger VERIFY_EXISTING; validate and reuse before considering a new build. A completed successful build job also triggers VERIFY_EXISTING even if signing failed: the note identifies recovery candidates, not verified APKs. Review the retained CMS and an authorized sign-only rerun within budget, or retry only cleanup when the final upload is verified; if unavailable, stop for separately reviewed recovery/rebuild. The controller does not automatically rerun jobs. Incomplete API history, unknown results, or over 100 runs fail closed; a separate reviewed decision is needed for large histories, expired artifacts, or changes to the workflow timeouts. Never switch environments or artifact formats without an explicit user request; this controller only handles the GitHub Actions protected APK route. The same state DB serializes dispatch claims by repository and commit. Independent DBs, manual UI, multiple hosts and GitHub eventual consistency can race; the workflow concurrency group reduces overlap but is not a global idempotency guarantee.

If dispatch fails or returns an uncertain response, keep the claim. Inspect remote runs. `reconcile REPO COMMIT RUN_ID` releases a claim only for a matching terminal failed/cancelled/timed-out/startup-failure run created near or after the claim. This is a conservative correlation, not a cryptographic dispatch ID. If no match appears, stop for operator review. Do not delete a live claim to force retries. Diagnose failure and use a new authorized plan before proceeding. Re-run only failed signing jobs when justified and the encrypted transfer is still usable; this is a separately reviewed manual operation, not automated by the controller.

## Artifact and store evidence

```sh
python scripts/controller.py quality "$OWNER_REPO" "$COMMIT" "$RUN_ID" "$APK" --sdk "$SDK" --app "$APP_ID" --cert "$CERT_SHA256"
python scripts/release_manager.py store "$APK" --repo "$OWNER_REPO" --commit "$COMMIT" --run "$RUN_ID" --sdk "$SDK" --app "$APP_ID" --cert "$CERT_SHA256" --listing "$LISTING"
python scripts/release_manager.py upgrade "$APK" --previous "$OLD_APK" --sdk "$SDK" --app "$APP_ID" --cert "$CERT_SHA256"
```

APK paths must end in `app-release.apk`; place previous and new versions in separate directories. `quality` independently checks local APK and remote run/bytes. `store` adds actual package/version/hash evidence to local listing preflight. `upgrade` verifies same signer/package and increasing version; it does not perform installation or database migration tests. `stable` checks a published GitHub Release tag, asset digest and local APK against an independently retained original SHA; it does not retroactively prove historical provenance after Actions artifact expiry. No command publishes. Check current Orion, Uptodown, Aptoide, Galaxy Store and other destination policies. Never use AAB to satisfy a store. Review source and actual device evidence before release.

## Performance and dependencies
`python scripts/performance.py sample SERIAL PACKAGE --authorized-device` reads PSS of an already running app on an authorized ADB device. No build, install, launch, data collection beyond the named memory metric, or mutation. Verify release identity and workload independently. Use at least five comparable repetitions and `compare BEFORE.json AFTER.json --limit 10`; see benchmarks/sample-format.md. For battery, CPU, GPU, startup and network use reviewed measurements from actual devices; these are not automated collectors. Do not claim savings from fixture data.

Copy the resolved release runtime inventory JSON from a successful reviewed build summary. Run `python scripts/dependency_graph.py INVENTORY.json` for a scoped component SBOM and graph edges. It excludes build plugins, local files, native binaries and other ecosystems; do not claim a complete SBOM. Feed the actual Maven components to `scripts/supply_chain.py` only with authorization for optional OSV queries. Do not publish sensitive dependency names externally without permission.
