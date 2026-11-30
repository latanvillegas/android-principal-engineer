<div align="center">

# Android application

**Native Android starter · Release-only delivery**

[![Android](https://img.shields.io/badge/Android-native-3DDC84?style=flat-square&logo=android&logoColor=white)](https://developer.android.com/)
[![Build policy](https://img.shields.io/badge/build-GitHub%20Actions%20only-2088FF?style=flat-square&logo=githubactions&logoColor=white)](https://github.com/features/actions)

[Overview](#overview) · [Release and installation](#release-and-installation) · [Project team and credits](#project-team-and-credits) · [Contributing](#contributing) · [Support and licensing](#support-and-licensing)

</div>

## Overview

This is a functional persistent-counter starter, not a finished product. Replace this generic title and description with the actual application identity, requirements and implemented features before delivery. Document the actual UI stack (native widgets or Compose), supported Android versions and verified behavior. Add authentic release screenshots, accessible alt text and only verified version, test and store badges. Label any prototypes as such.

## Release and installation

Android compilation is allowed only in GitHub Actions. Do not build locally, create debug builds or generate AAB. Use a reviewed default-branch commit. Configure protected environment `android-release` and its secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`, `ANDROID_TRANSPORT_PRIVATE_KEY`, and variable `ANDROID_RELEASE_CERT_SHA256` (64 hex characters). For the transport key, use a distinct RSA key pair and commit only its public X.509 certificate at `.github/release-tools/transport-cert.pem`. Generate and store private material outside this repository. See the skill's `references/github-actions.md` for exact setup. The transport private key is not the Android signing key.

Dispatch `Android signed APK release` with `expected_commit` set to the reviewed default-branch SHA. The first job builds, tests, lints and encrypts the sole unsigned release intermediate. The fresh signing job decrypts and verifies the transfer before signing. Download only `app-release-apk` (containing `app-release.apk`). The encrypted internal transfer expires after one day and is not a delivery artifact. Keep the signing key for upgrades. Validate actual device behavior.

Gradle caching is enabled for the reviewed default branch. Reuse an authenticated matching APK before dispatching again. Final APK artifact retention is seven days. Publish the same approved APK through GitHub Releases for eligible stores; never rebuild for listing-only changes.

Once an approved release exists, link its stable GitHub Release or authorized distribution channel and document installation, versionName/versionCode, APK SHA-256 and production signer verification. Preserve application ID and signing identity for updates. Do not use a moving source archive as an APK download. App versions are independent of the skill version.

## Project team and credits

The owner, maintainers, contributors and collaborators must be recorded from the actual project history and authorized identities before delivery. No app-specific identities have been established by this starter. Do not credit the skill owner, upstream authors or AI agents as direct app contributors merely because their tools or guidance were used.

Add verified contributor history and project-specific credits, and acknowledge applicable upstream projects, third-party libraries and assets separately. Preserve original credits and legally required notices for existing apps and forks. Include an accessible, localized About/Credits entry in the finished new app with actual installed version, authorized developer attribution, applicable notices and approved support/privacy links. This starter does not yet implement that product-specific UI.

## Contributing

Document actual project conventions and authorized issue/PR channels. Use focused changes, Conventional Commits, semantic versioning, reproducible tests and reviewed release evidence. Do not disclose secrets or private data. Android compilation and Android Gradle tests are allowed only in authorized GitHub Actions; local non-Android tooling checks remain permitted.

## Support and licensing

No product-specific support channels, privacy policy, license or distribution rights have been established by this starter. Confirm these with the project owner, preserve applicable third-party notices and link the actual approved documents before publication. Do not invent contact information, grant a license without authority or claim store approval.

Maintain the app's own changelog and release notes. Documentation-only edits do not require rebuilding the APK. Follow the skill's application documentation and attribution policy, versioning policy and release contract.
