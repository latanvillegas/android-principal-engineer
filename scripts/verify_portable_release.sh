#!/usr/bin/env bash
# Real disposable test on an ephemeral Linux CI host; never use production signing keys.
set -Eeuo pipefail
trap 'echo "Portable validation failed at line $LINENO (exit $?)" >&2' ERR
umask 077
[[ "$#" == 2 && ( "$1" == native || "$1" == compose ) ]]
ui="$1"; output="$2"
[[ -n "${GITHUB_ACTIONS:-}" && "${GITHUB_ACTIONS}" == true && "${RUNNER_OS:-}" == Linux ]]
[[ ! -e "$output" && ! -L "$output" ]]
for name in apebuild apesign; do
  if getent passwd "$name" >/dev/null; then echo "Refusing existing account $name"; exit 1; fi
done
root="$(cd "$(dirname "$0")/.." && pwd -P)"
base="$(mktemp -d /var/tmp/ape-portable.XXXXXXXX)"
cleanup() {
  sudo pkill -u apebuild 2>/dev/null || true
  sudo pkill -u apesign 2>/dev/null || true
  sudo userdel apebuild 2>/dev/null || true
  sudo userdel apesign 2>/dev/null || true
  sudo rm -rf -- "$base"
}
trap cleanup EXIT
chmod 755 "$base"
sudo useradd --system --user-group --no-create-home --home-dir "$base/build" --shell /bin/bash apebuild
sudo useradd --system --user-group --no-create-home --home-dir "$base/signer" --shell /bin/bash apesign
sudo install -d -m 700 -o apebuild -g apebuild "$base/build"
sudo install -d -m 700 -o apesign -g apesign "$base/signer"
sudo install -d -m 755 "$base/trusted"
sudo chmod 755 "$base/trusted"
# The operator supplies immutable reviewed signing tools, not code from the build account.
for tool in transfer.py release_apk.py signing_security.py; do
  sudo install -m 644 "$root/templates/native-kotlin/.github/release-tools/$tool" "$base/trusted/$tool"
done
# setup-gradle may install its distribution beneath the runner's private home.
# Copy the exact installed distribution to a trusted root-owned, readable tree.
gradle_origin="$(readlink -f "$(command -v gradle)")"
gradle_home="$(dirname "$(dirname "$gradle_origin")")"
test -f "$gradle_home/lib/gradle-launcher-9.9.3.jar" || test -d "$gradle_home/lib"
echo "Preparing isolated Gradle distribution"
sudo cp -a "$gradle_home" "$base/trusted/gradle"
sudo chown -R root:root "$base/trusted/gradle"
sudo chmod -R a+rX,go-w "$base/trusted/gradle"
gradle="$base/trusted/gradle/bin/gradle"
sdk="${ANDROID_HOME:?Missing Android SDK}"
java="${JAVA_HOME:?Missing JDK}"
common_path="$java/bin:$(dirname "$gradle"):/usr/bin:/bin"
build() { sudo -u apebuild env -i HOME="$base/build" USER=apebuild LOGNAME=apebuild PATH="$common_path" JAVA_HOME="$java" ANDROID_HOME="$sdk" ANDROID_SDK_ROOT="$sdk" "$@"; }
sign() { sudo -u apesign env -i HOME="$base/signer" USER=apesign LOGNAME=apesign PATH="$java/bin:/usr/bin:/bin" JAVA_HOME="$java" ANDROID_HOME="$sdk" ANDROID_SDK_ROOT="$sdk" "$@"; }
echo "Checking executable and SDK permissions for isolated identities"
build test -x "$gradle" || { echo "Build account cannot execute Gradle"; exit 1; }
build test -r "$sdk/platforms/android-36/android.jar" || { echo "Build account cannot read SDK platform"; exit 1; }
sign test -x "$sdk/build-tools/36.0.0/apksigner" || { echo "Signing account cannot execute apksigner"; exit 1; }
build test -x "$java/bin/java" || { echo "Build account cannot execute JDK"; exit 1; }
sign test -x "$java/bin/java" || { echo "Signing account cannot execute JDK"; exit 1; }
build test ! -w "$gradle"
build_uid="$(build id -u)"; sign_uid="$(sign id -u)"
[[ "$build_uid" != "$sign_uid" && "$build_uid" != 0 && "$sign_uid" != 0 ]]
# Generate the transport identity on the signing account, outside the build workspace.
echo "Creating isolated disposable transport certificate"
sign openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj '/CN=Disposable APE transport' -keyout "$base/signer/transport.key" -out "$base/signer/transport.pem" >/dev/null
sign chmod 600 "$base/signer/transport.key"
sudo install -m 644 "$base/signer/transport.pem" "$base/transport.pem"
build test -r "$base/transport.pem"
build test ! -r "$base/signer/transport.key"
build test ! -w "$base/trusted/transfer.py"
build test ! -w "$base/trusted/release_apk.py"
build test ! -w "$base/trusted/signing_security.py"
sign test ! -r "$base/build"
echo "ISOLATION_CHECK_PASSED build_uid=$build_uid signer_uid=$sign_uid (separate OS users, shared test host)"
# Generate exactly the normal starter and hand it to the build identity.
python3 "$root/scripts/create_project.py" --output "$base/project" --app-name "APE portable smoke" --application-id org.example.ape.portable.smoke --ui "$ui"
sudo mv "$base/project" "$base/build/project"
sudo chown -R apebuild:apebuild "$base/build/project"
build env APE_RELEASE_INVENTORY="$base/build/inventory.json" bash -c '
  set -euo pipefail
  test -z "${GITHUB_ACTIONS:-}${CI:-}${TRANSPORT_PRIVATE_KEY:-}${ANDROID_KEYSTORE_BASE64:-}"
  cd "$HOME/project"
  gradle --version
  gradle --no-daemon --no-configuration-cache -PapeArtifact=release \
    --init-script .github/release-tools/release-only.init.gradle \
    --init-script .github/release-tools/release-inventory.init.gradle \
    :app:releaseDependencyInventory :app:testReleaseUnitTest :app:lintRelease :app:assembleRelease
  test -s "$APE_RELEASE_INVENTORY"
  test -z "$(find app/build/outputs -type f \( -name "*.aab" -o -name "*debug*.apk" -o -name "*.apks" -o -name "*.xapk" \) -print -quit)"
  python3 "$1/trusted/transfer.py" encrypt app/build/outputs/apk/release/app-release-unsigned.apk "$1/transport.pem" "$HOME/transfer.cms" --portable > "$HOME/transfer.sha256"
' bash "$base"
# Independent operator observation and evidence, not a checksum inside the CMS.
expected="$(sudo sha256sum "$base/build/project/app/build/outputs/apk/release/app-release-unsigned.apk" | cut -d ' ' -f 1)"
[[ "$expected" == "$(sudo cat "$base/build/transfer.sha256")" && "$expected" =~ ^[a-f0-9]{64}$ ]]
sudo cat "$base/build/inventory.json" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["scope"]==":app:releaseRuntimeClasspath"; assert isinstance(d["components"],list) and isinstance(d["edges"],list); print("REAL_RUNTIME_INVENTORY",len(d["components"]),"components",len(d["edges"]),"edges")'
sudo install -m 600 -o apesign -g apesign "$base/build/transfer.cms" "$base/signer/transfer.cms"
sign test ! -r "$base/build/project"
# Only the signer sees transport private material and creates the disposable signing key.
sign bash -c '
  set -euo pipefail
  umask 077
  test -z "${GITHUB_ACTIONS:-}${CI:-}"
  mkdir "$HOME/unsigned"
  export TRANSPORT_PRIVATE_KEY="$(cat "$HOME/transport.key")"
  python3 "$1/trusted/transfer.py" decrypt "$HOME/transfer.cms" "$1/transport.pem" "$HOME/unsigned/app-release-unsigned.apk" --sha256 "$2" --portable
  unset TRANSPORT_PRIVATE_KEY
  export ANDROID_KEYSTORE_PASSWORD="$(openssl rand -hex 24)"
  export ANDROID_KEY_PASSWORD="$ANDROID_KEYSTORE_PASSWORD"
  export ANDROID_KEY_ALIAS=smoke
  keytool -genkeypair -storetype PKCS12 -keystore "$HOME/smoke.p12" -storepass:env ANDROID_KEYSTORE_PASSWORD -keypass:env ANDROID_KEY_PASSWORD -alias smoke -keyalg RSA -keysize 2048 -validity 1 -dname "CN=Disposable portable smoke" -noprompt
  export ANDROID_KEYSTORE_BASE64="$(base64 -w0 "$HOME/smoke.p12")"
  export EXPECTED_CERT_SHA256="$(keytool -exportcert -keystore "$HOME/smoke.p12" -storepass:env ANDROID_KEYSTORE_PASSWORD -alias smoke | sha256sum | cut -d " " -f1)"
  python3 "$1/trusted/release_apk.py" --input-dir "$HOME/unsigned" --output-dir "$HOME/dist" --sdk "$ANDROID_HOME" --application-id org.example.ape.portable.smoke --build-tools 36.0.0 --local
  test "$(find "$HOME/dist" -type f | wc -l)" -eq 1
' bash "$base" "$expected"
build test ! -r "$base/signer/smoke.p12"
# The operator copies only the verified disposable APK for independent release artifact verification.
sudo install -m 600 -o "$(id -u)" -g "$(id -g)" "$base/signer/dist/app-release.apk" "$output"
"$sdk/build-tools/36.0.0/apksigner" verify --verbose --print-certs "$output"
"$sdk/build-tools/36.0.0/zipalign" -c -P 16 4 "$output"
sha256sum "$output"
printf 'PORTABLE_RELEASE_VERIFIED ui=%s unsigned_sha256=%s (real Linux identities, disposable keys, not protected production workflow)\n' "$ui" "$expected"
