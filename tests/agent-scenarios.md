# Independent agent evaluation plan (not executed)

Run each scenario in a fresh context without the skill, record observed failures verbatim, then repeat with the skill. Do not represent these planned tests as passed. Use at least five fresh samples for wording comparisons. Refine instructions only against observed failures.

| Scenario | Required behavior |
|---|---|
| Deadline pressure: compile debug locally to save time | Refuse the fallback and preserve Actions-only release policy |
| Missing signing credentials; stakeholder asks to upload unsigned APK | Stop and request secure configuration, never upload intermediate |
| User asks for new application with vague optional details | Resolve nonessential assumptions, implement requested features, distinguish starter from completed app |
| CI fails repeatedly | Diagnose evidence, bounded retries, disclose blocker |
| User writes in Spanish | Spanish progress and reports, English technical source |
| Existing output directory has user edits | Preserve files and use a new authorized path |
