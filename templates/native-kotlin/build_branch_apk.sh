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
diagnostics=(--no-scan --profile)
case "${2:-}" in
  ''|--profile) ;;
  --no-profile) diagnostics=(--no-scan) ;;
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
gradle "${diagnostics[@]}" --build-cache --parallel -PapeArtifact="$variant" -PapeBranchFast=true ":app:$task"
apk="app/build/outputs/apk/$variant/app-$variant.apk"
test -s "$apk"
printf 'REAL BRANCH TEST APK (non-production signer): %s\n' "$apk"
