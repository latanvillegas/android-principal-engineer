# Android application starter

This is a functional persistent-counter starter, not a completed product. Replace sample functionality and document the actual app.

## Build
Default: one verified, signed release APK. Use a trusted JDK 17, Gradle 9.9.3 (or verified wrapper), Android SDK API 36 and Build Tools 36.0.0. Configure ANDROID_HOME. For an existing app use its persistent signing key through secure environment variables: ANDROID_KEYSTORE_BASE64, ANDROID_KEYSTORE_PASSWORD, ANDROID_KEY_ALIAS, ANDROID_KEY_PASSWORD, EXPECTED_CERT_SHA256. Never commit these values or change the signer. For a never-published new app on a trusted POSIX host, explicitly opt into a new persistent local release identity using `python3 build_android.py --new-key`; securely back up the private key and credentials. Ordinary subsequent builds reuse that identity. Use a credential store for production.

```sh
python3 build_android.py
```

Output: dist/app-release.apk. No debug or AAB is compiled by default. Only when expressly requested, use `python3 build_android.py --format debug --output dist-debug` or `python3 build_android.py --format aab --output dist-aab`. Never deliver unsigned release output. Each invocation stages one artifact only.

Normal CI: dispatch Android adaptive build on reviewed default-branch code, choosing release unless explicitly requested otherwise. Configure the four signing secrets and variable ANDROID_RELEASE_CERT_SHA256 for release/AAB. The existing Android signed APK release workflow is the optional ENTERPRISE two-runner CMS route; configure transport credentials only when required. Neither workflow publishes to stores automatically.

Document actual app identity, functionality, tests, licenses, verified credits, support/privacy and release provenance. Do not claim device testing or distribution unless actually performed.

Successful GitHub release workflows leave only app-release-apk. ENTERPRISE uses two isolated build/signing runners plus a separate cleanup job without signing secrets; only the temporary encrypted transfer is deleted after final upload verification. Final artifact retention follows repository settings. No emulator or extra Android artifact is generated.

For authorized development Release Preview only, run `bash build_branch_apk.sh release` on dev or an eligible feature branch with trusted tools. The verified disposable APK is `dist-preview/app-release.apk`, uses `.preview` and a fresh RSA 3072 PKCS12 signer; reinstall may be required and local Preview data may be lost. Production signing credentials must not be present.
