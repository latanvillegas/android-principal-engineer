# Android application instructions

DEV_FIRST: dev is the sole default working branch. Reuse local/remote dev; if absent, create it from the exact reviewed main commit. Start new empty repositories on dev. Preserve main, existing dev history and uncommitted changes. Never create another branch unless the user explicitly requests its name. No automatic reset, stash, deletion, rename, force-push or history rewriting.

Default implementation, tests, commits and authorized pushes go to dev. Main is reserved for explicitly authorized production operations. When dev is ready, recommend promotion with evidence and blockers. Never automatically open a promotion PR, merge, commit or push to main, enable auto-merge, tag, publish or deploy. Wait for explicit authorization of each operation. Opening a PR does not authorize merging.

For authorized GitHub Actions dev builds ask "¿Qué APK quieres compilar en esta rama: Release (predeterminada) o Debug?" Wait unless the same build already specifies the format. Use android-branch-test.yml for one real selected test-signed APK without automated release gates or production keys. Production builds use reviewed main and full release policies with explicit authorization. No fabricated implementation or results, no emulator, no automatic publication. Communicate in Spanish.
