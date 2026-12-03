#!/usr/bin/env bash
# Branch-only manual-test APK; require the user's selected variant.
# Never use this script to satisfy a production release request.
set -euo pipefail
case "${1:-}" in
  release) task=assembleRelease; variant=release ;;
  debug) task=assembleDebug; variant=debug ;;
  *) echo 'Select release (default) or debug explicitly before compiling.' >&2; exit 2 ;;
esac
[[ $# == 1 ]] || exit 2
gradle --build-cache --parallel -PapeArtifact="$variant" -PapeBranchFast=true ":app:$task"
apk="app/build/outputs/apk/$variant/app-$variant.apk"
test -s "$apk"
printf 'REAL BRANCH TEST APK (non-production signer): %s\n' "$apk"
