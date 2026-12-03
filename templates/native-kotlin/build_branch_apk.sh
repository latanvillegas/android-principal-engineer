#!/usr/bin/env bash
# Branch-only manual-test build, selected by android-branch-test.yml.
# Never use this script to satisfy a release or production request.
set -euo pipefail
gradle --build-cache --parallel -PapeArtifact=debug :app:assembleDebug
test -s app/build/outputs/apk/debug/app-debug.apk
printf 'REAL BRANCH TEST APK: app/build/outputs/apk/debug/app-debug.apk\n'
