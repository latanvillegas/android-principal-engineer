# Finding record format
`findings.json` is a JSON array. Required keys for each record:

| Key | Meaning |
|---|---|
| id | Unique nonempty identifier |
| unit | One ledger coverage unit |
| verdict | confirmed, needs_validation, or rejected |
| finder | Real finder ID (lowercase ASCII letters, digits, hyphens, underscores) |
| verifier | Distinct real verifier ID, or null for unresolved leads |
| severity | critical/high/medium/low only for confirmed; otherwise null |
| impact | Concrete observed impact for confirmed records |
| boundary | Actor, entry surface, protected resource and boundary |
| evidence | Nonempty array of objects with path, start and end (inclusive 1-based source line numbers) |
| observed | Redacted observed result for confirmed or independently disproved records |
| unresolved | Exact blocker for pending records; empty string for confirmed/rejected |
| rationale | Explanation of review verdict |

Use real source paths from the current inventory. Do not insert an example record into a real report. A pending finding can have a null verifier. A rejected record requires a distinct verifier and an observed disproof. Evidence must be verified by an actual reviewer; schema consistency is not security proof.
