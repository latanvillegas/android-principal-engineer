# Actual verification and evidence policy

Mandatory across FAST, STANDARD, PRODUCTION and ENTERPRISE: do not present a simulated response, mock, fixture, generated candidate, source-level check or planning output as actual execution, live connectivity, device behavior, payment operation or verified deliverable. A known provider or documented API is not proof of reachability. A passing unit test is not proof of external compatibility. Unit tests remain useful regression tests; label their scope and retain them, but never substitute them for real integration evidence.

Before relying on a source, dependency, API, tool, version or generated artifact, verify actual existence, current official documentation and compatibility as relevant. Prefer real read-only requests, pinned source reads, actual SDK tools, and actual task-specific tests. Record exact commands or operation, source identity, date, result, scope and relevant hashes. Separate:
- VERIFIED: actual observed operation, with scope and evidence.
- DOCUMENTED: supported by official documentation but not executed.
- UNIT_TESTED: verified local logic only; mock/fixture/synthetic inputs may be used, clearly labeled.
- UNVERIFIED/BLOCKED: not run, failed, unavailable, restricted or insufficient evidence.
- PLAN_ONLY/ROUTE_REQUIRED: instructions or routes, never a completed integration.

If an actual check fails or a provider is unavailable, report the specific failure and do not claim success, generate fake data, invent an API, assume an alternative works, bypass access controls or silently substitute a simulated response. Use a separately authorized verified alternative when appropriate; do not silently switch the selected build environment or profile. No extra user selector or universal release gate; verification is proportional to actual task and mandatory target controls.

For public discovery, scripts/verify_live_resources.py performs actual read-only calls for the six bundled metadata APIs. It verifies real nonempty search results and, where supported, reads actual pinned text and checks its Git hash. The program exits nonzero on incomplete checks and records per-provider evidence, without source content or credentials. It does not prove all queries, private workspaces, or other web routes. Web routes require actual retrieval using available authorized tools. Use only real evidence at time of use.

The Real integration validation workflow separately exercises the generated native and Compose starter using actual stable SDK, Gradle, testReleaseUnitTest, lintRelease, assembleRelease, real disposable PKCS12 signing, apksigner, zipalign and output hash. These disposable release APKs are test artifacts, never published or delivered as production builds; no debug or AAB is built. The workflow is separate from the user's chosen compilation environment for their applications. Actual success requires completed logs at the reviewed commit. No claim of device behavior, enterprise isolation, production signature, third-party payments or every provider from this smoke test.

Do not remove genuine regression tests merely because they use synthetic data; remove invented functionality and false success claims instead. Do not claim that external tools, credentials, account connections, remote agents, Photoshop, Penpot, live billing or device tests are available without checking.
