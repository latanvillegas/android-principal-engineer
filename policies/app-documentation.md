# Android application documentation, attribution and community policy

Apply relevant parts proportionally; apply the full distribution documentation policy to Android applications prepared for distribution with this skill, including native Kotlin, Compose and existing cross-platform projects. A binary-only intake must first establish source access and authorization; do not modify or re-sign an existing APK merely to add documentation.

## Repository documentation

Prepare or improve a professional, product-specific README.md for the application source repository, independent of the skill repository. Preserve useful existing documentation, contributor credits, upstream notices and project identity. Do not blindly copy the skill's badges, authors, version, test counts or links.

Include, as applicable:

- Application name, purpose, actual features, supported Android versions, technical stack and authentic branding.
- Current released version and a stable download link to the exact approved release. Distinguish pending work from published versions. Display version, build and test badges only when their claims and destinations are verified.
- Installation and upgrade instructions for the single signed app-release.apk, including identity and SHA-256 verification guidance.
- Authentic screenshots from the actual release when available; label concepts or prototypes clearly. Do not fabricate screenshots, store approval badges or performance results.
- Architecture, repository structure, build and signing guidance, actual local or authorized CI release process, verification results and limitations.
- Project owner, maintainers and direct contributors based on verified project records and permission to disclose identities. Include collaborators only as confirmed, publicly shareable roles; repository permissions are not inferred from contributions.
- Contribution instructions, issue reporting, support, security reporting, releases and changelog links. For private or proprietary apps use authorized channels instead of public links. Do not promise services or community channels that are unavailable.
- Acknowledgements, upstream projects, third-party assets, libraries and legally required attribution or notices. Distinguish inspiration, dependency authors, direct contributors and maintainers. Preserve fork attribution and original licenses.
- Applicable project license, distribution rights, privacy policy and support contacts. Do not choose a license, invent contact details, disclose private collaborators or claim rights without authority. Mark unresolved fields explicitly and block publication where required rights or disclosures remain unverified.

Use readable Markdown, accessible headings and alt text, compact navigation, tables and optional diagrams. Prefer verified project-relative or official links. Keep documentation accurate over decoration. Technical documentation is English unless the existing project's localization or an explicit product requirement specifies otherwise. User-facing communication remains Spanish.

## In-app credits and notices

For new application deliverables, provide an accessible About / Credits entry within an appropriate existing navigation pattern (for example Settings, About or Help). Localize it according to the product's supported languages. Display actual product name and installed versionName, verified developer or maintainer identity, applicable credits and third-party license notices, and relevant approved support/privacy links. Include versionCode when useful for diagnostics. Read the installed version from authoritative package/build metadata rather than hard-coding a second version source. Keep required notices accessible offline if license terms require it.

For existing apps, inspect their current About, Settings, Legal and Credits UI; preserve attribution, license notices, identities and existing behavior. Integrate missing credits into the existing design when an authorized app change is in scope. Do not remove valid credits, duplicate screens, impose a new navigation structure, add unnecessary permissions or dependencies, or rebuild a verified APK only because its repository README or listing changed. Defer a new in-app screen to the next authorized binary release if the current task is documentation-only. Record missing required notices and resolve them before distribution where applicable.

Do not present upstream authors, AI assistants, role profiles or the skill maintainer as app contributors unless the attribution is factually appropriate and authorized. Do not expose personal contact information, private collaborator identities, signing secrets or private logs. Do not add trackers or network requests merely for credits or version information.

## Publication acceptance

Before release, review actual app metadata, README, release notes, versionName/versionCode, project and dependency licenses, credits, store listing, support and privacy disclosures for consistency. Verify applicable rights and preserve original upstream notices; SBOM and dependency inventory are inputs, not proof of license compliance. Check actual signed release behavior and accessibility of the About/Credits UI when it has changed. Record missing evidence rather than mark it passed.

Trusted local tooling and authorized CI may compile Android. Keep the release-first contract, signed APK verification, versioning and distribution policies authoritative. Enterprise controller requirements are conditional. A README-only, attribution-documentation-only or listing-only correction does not itself require a new Android binary, versionCode or CI run. An actual app binary change follows the independent app's semantic versioning and monotonically increasing versionCode policy. Never replace or relabel an existing published APK or move its tag.

This is a documentation and delivery policy, not an automatic app UI generator or license scanner. A generated starter is not a finished product. Implement and verify any required app UI within the actual product scope before delivery.

For relevant documentation and localization edits, use ../references/product-lifecycle.md. Preserve factual claims, formatting and requested scope; no unrelated publication or build gate.
