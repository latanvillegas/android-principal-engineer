# Android application instructions

DEV_FIRST: dev is the sole default working branch. Reuse local/remote dev; if absent, create it from the exact reviewed main commit. Start new empty repositories on dev. Preserve main, existing dev history and uncommitted changes. Never create another branch unless the user explicitly requests its name. No automatic reset, stash, deletion, rename, force-push or history rewriting.

Default implementation, tests, commits and authorized pushes go to dev. Main is reserved for explicitly authorized production operations. When dev is ready, recommend promotion with evidence and blockers. Never automatically open a promotion PR, merge, commit or push to main, enable auto-merge, tag, publish or deploy. Wait for explicit authorization of each operation. Opening a PR does not authorize merging.

Use Release Preview by default for an authorized development APK build. Select Debug only on explicit request. Use android-branch-test.yml for one real selected test-signed APK without automated release gates or production keys. Production builds use reviewed main and full release policies with explicit authorization. No fabricated implementation or results, no emulator, no automatic publication. Communicate in Spanish.

Before dispatching a dev Release Preview for new or resumed apps, follow the ephemeral preview signing and reuse procedure in the skill’s docs/branch-fast-build.md. Use the installed skill’s scripts/reuse_preview.py for compatible workflows. Deliver a verified match, wait for an active matching run, or build on a confirmed miss. Never retain the temporary Preview key or use production signing credentials.
