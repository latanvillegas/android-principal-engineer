# Multi-store release preparation

Use this procedure for new and maintained applications. Build once using trusted local tooling or authorized CI and distribute the exact verified APK whenever the destination accepts it. For the default request, the sole Android binary is `app-release.apk`. Store listing material is documentation, not an extra Android binary. Do not generate alternate formats without explicit request, change signing identity, or rebuild merely to change a listing.

## Gate before publication
1. Review distribution rights, license notices, source and asset authorship, privacy disclosures, data collection, account deletion where applicable, permissions, age/content rating, advertising and billing. Register developer identity and package ownership where required by Android developer verification. Check the live destination policy and account eligibility; requirements vary by region and product.
2. Preserve the existing application ID, production signing certificate and data compatibility. Set a monotonically increasing versionCode for each update; compare against the highest distributed version across channels. Do not rotate keys or create a competing package without explicit authorization. Test upgrade from the actual previously distributed APK and clean installation. Review compatibility with the latest supported Android versions; include 16 KB page-size and ABI gates for native code. The starter still rejects native binaries until a verified ELF gate is integrated.
3. Collect genuine screenshots from the actual release, a 512x512 PNG icon (internal baseline, adapt to each store), localized description, support contact, official website, privacy policy URL, and release notes. Do not fabricate screenshots or privacy claims. Verify data handling against implementation, SDKs and backend behavior.
4. Before dispatch, use the GitHub UI or `gh run list --workflow android-release.yml --commit <reviewed-commit>` to locate a successful run with a still-available verified APK. Reuse it when its package, version, signer, hash and gates match. If the run is pending, monitor rather than starting another. If only listing text changed, do not build again. A missing or obsolete artifact requires an authorized new run.
5. Download the successful run's `app-release-apk` artifact. Copy the JSON from the verified CI summary to `evidence.json`; check run conclusion, commit, approved signer and intended repository independently. Fill `templates/engineering/store-listing.json` with actual values and real assets relative to that file. `previous_release: null` is exclusively for a confirmed first release. Run the offline checker:

```sh
python3 scripts/store_ready.py --listing /path/to/listing.json --evidence /path/to/evidence.json --apk /path/to/app-release.apk
```

`LOCAL_PREFLIGHT_PASSED` means only that required declarations, decoded PNG files, provided evidence, version continuity and APK hash/size are consistent. It does not verify a real signature, authenticate CI, certify privacy, prove ownership, inspect screenshots or submit an app. Review destination-specific gates manually and record the result. Do not mark a review true if unperformed.

## Application documentation and attribution
Review the [application documentation and attribution policy](../policies/app-documentation.md) before publishing. Confirm the actual developer/maintainer, contributor attribution, upstream and dependency notices, license and distribution rights, support/privacy links, product README, release notes and applicable in-app About/Credits. Preserve existing app identity and credits. Verify real store approval before adding store badges. Do not rebuild a verified APK merely to change README, credits documentation or listing text; app UI changes require the next authorized release with independent app versioning.

## Stable GitHub Release for Orion
Orion resolves releases from public source repositories. A temporary Actions artifact is not the public stable APK URL. Only from reviewed main, with explicit authorization and verified build provenance, create a **draft GitHub Release** (never a prerelease) associated with the verified commit/tag. Attach only the previously downloaded `app-release.apk` as the Android binary. Include release notes and the SHA-256 in the text. Check the downloaded asset hash, confirm the tag points at the tested commit, and publish after review. Prefer immutable releases; never silently overwrite an existing release or move its tag. Ensure the public repository and release asset can be accessed without credentials. Do not expose a private repository without authorization. The GitHub UI or CLI can create the release without another Actions build. Check other configured workflows for release/tag triggers before publishing to avoid accidental rebuilds.

Submit the public repository through the official Orion client or repository submission form. Wait for actual catalog approval before adding Orion's developer badge. Orbit source tracking and catalog approval are different. Do not invent submission endpoints or send automatically.

## Destination matrix
| Destination | Policy under APK-only constraint |
|---|---|
| GitHub Releases | Publish the verified APK after approval; no second compilation. |
| Orion Store | Submit public source/release through supported interface; catalog approval separate. |
| Uptodown | Upload verified APK and accurate listing through Developers Console; review required. |
| Aptoide Connect | Signed APK supported; check billing, partner and account restrictions. |
| Samsung Galaxy Store | APK supported; check device, seller, SDK and distribution rules. |
| Amazon Appstore | APK accepted for Fire OS; check device/platform and account eligibility. |
| F-Droid official catalog | Source and license review and store-side builds usually required; conditional, not guaranteed by one upstream APK. |
| Google Play new apps | Requires AAB; generate only when explicitly requested, through a separate authorized flow. |
| Other stores | Verify current official format, signing and account requirements before offering support. |

Sources (reviewed 2026-11-29):
- https://github.com/RookieEnough/Orion-Store
- https://orionstore.net/faq/
- https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository
- https://support.uptodown.com/hc/en-us/articles/360053260491-How-to-publish-an-app-on-Uptodown
- https://docs.connect.aptoide.com/docs/app-submission-overview
- https://developer.samsung.com/galaxy-store/launch.html
- https://developer.amazon.com/docs/app-submission/submitting-apps-to-amazon-appstore
- https://f-droid.org/en/docs/Inclusion_Policy/
- https://support.google.com/googleplay/android-developer/answer/9844279
- https://developer.android.com/developer-verification/guides/faq
- https://developer.android.com/guide/practices/page-sizes

For requested listing optimization, market research and factual content review, see [product lifecycle](product-lifecycle.md). No mandatory analytics or additional Android builds for listing changes. Verify current channel billing policy with [payments](payments.md).
