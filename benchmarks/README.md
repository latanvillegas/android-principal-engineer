# v8 paired agent evaluation

No actual agent results are included. v8-cases.json contains 48 starter scenarios. Read policies/benchmark-contract.md. Use authorized model runtimes to run actual sessions and independent reviewers; do not use fixtures as results. Pin the suite SHA-256 and tested commit. Keep trace and grader files relative to a private run manifest; hash their exact bytes. Each manifest is for one model/runtime/environment and budget. Required top-level fields: schema_version (1), model, runtime, environment, grader, budget_id, skill_commit (40 hex), suite_sha256 (64 hex), runs (array). Each row: case (suite ID), condition (baseline or skill), repetition (positive integer), origin (ACTUAL_EXTERNAL_RUN), outcome (PASS, FAIL or BLOCKED), trace and grade (objects with relative path and sha256). Optional nonnegative numeric latency_seconds, tokens, cost. Use at least five paired, independent repetitions per scenario. BLOCKED is not a pass. Run:

    python3 scripts/benchmark_v8.py /authorized/private/run-manifest.json

Exit 0 = complete externally reviewed manifest, not certification; 1 = incomplete; 2 = invalid. Never interpret hashes as proof of genuine execution. The harness validates and summarizes, not executes models. Use additional held-out variants for certification and report actual evidence, limitations and regressions.
