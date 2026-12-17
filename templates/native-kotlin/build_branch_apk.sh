#!/usr/bin/env bash
# Branch-only manual-test APK; require the user's selected variant.
# Never use this script to satisfy a production release request.
set -euo pipefail
case "${1:-}" in
  release) task=assembleRelease; variant=release ;;
  debug) task=assembleDebug; variant=debug ;;
  *) echo 'Select release (default) or debug explicitly before compiling.' >&2; exit 2 ;;
esac
[[ $# -ge 1 && $# -le 2 ]] || exit 2
diagnostics=(--no-scan)
case "${2:-}" in
  ''|--no-profile) ;;
  --profile) diagnostics=(--no-scan --profile) ;;
  --scan)
    # Only the explicitly opted-in manual CI build can publish externally.
    [[ "${GITHUB_ACTIONS:-}" == true && "${APE_SCAN_AUTHORIZED:-}" == true ]] || {
      echo 'Public Build Scan requires explicit authorized CI opt-in.' >&2; exit 2;
    }
    diagnostics=(--scan)
    ;;
  *) echo 'Unsupported diagnostic mode.' >&2; exit 2 ;;
esac
security_guard="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/.github/release-tools/signing_security.py"
if [[ "${2:-}" == --scan ]]; then
  python3 "$security_guard" guard-scan
else
  python3 "$security_guard" guard-branch
fi
if [[ "$variant" == release && "${GITHUB_ACTIONS:-}" != true ]]; then
  [[ ! -e dist-preview/app-release.apk && ! -L dist-preview/app-release.apk ]] || { echo "Choose a fresh Preview output before compiling." >&2; exit 2; }
fi
gradle "${diagnostics[@]}" --build-cache --parallel -PapeArtifact="$variant" -PapeBranchFast=true ":app:$task"
apk="app/build/outputs/apk/$variant/app-$variant.apk"
test -s "$apk"
if [[ "$variant" == release ]]; then
  if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    printf 'INTERMEDIATE PREVIEW APK (not deliverable): %s\n' "$apk"
  else
    umask 077
    python3 "$(dirname -- "$security_guard")/preview_apk.py" "$apk" dist-preview/app-release.apk "${ANDROID_HOME:?Missing Android SDK}" __APP_ID__.preview
  fi
else
  printf 'REAL BRANCH TEST APK (non-production signer): %s\n' "$apk"
fi
