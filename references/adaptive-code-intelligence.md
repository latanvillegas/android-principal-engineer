# Adaptive Code Intelligence (ACI)

Optional, first-party, task-scoped code retrieval within the existing 13-module contract. It grants no permissions and is not a new role, skill, mandatory index, daemon or build/release gate. Never install or execute SpannerCG or CodeGraph, even temporarily. They remain research references only; no upstream implementation, binary, parser bundle or dependency is embedded.

## Select the least expensive available method

1. Small edit or exact symbol: use existing Git, ripgrep and direct source inspection. No ACI invocation is required.
2. Cross-file question: identify the authorized repository root, branch, HEAD, worktree, dirty/untracked scope and relevant files with available host tools. Pass only the relevant explicit relative paths to ACI. No automatic filesystem crawl, Git checkout, build or network access.
3. If repeated analysis of the same scope is useful, optionally persist and reuse private ACI state. Each selected file is actually reread and SHA-256 checked; unchanged records are reused, changed records reparsed and relationships recomputed. Omitted/deleted paths are not carried forward. The cache is scoped by canonical root, observed Git worktree and HEAD, format/extractor schema and record limit. Bump the schema when extraction semantics change. Scope or state mismatch means reparse, not a trusted hit.
4. If a compatible, reviewed, already available LSP/SCIP/AST or host semantic tool covers the question more accurately, use it without installation. ACI does not read SCIP or start LSP/MCP. Otherwise fall back to existing Git, ripgrep, source reading and authorized Android-specific analysis. No graph relationship is definitive.

## Local CLI (Python 3; version catalogs require Python 3.11+)

Run against the complete reviewed skill checkout or installed core, using the actual available authorized terminal. On POSIX the engine uses descriptor-relative no-follow reads. If that feature is absent (including Windows hosts without a compatible POSIX layer), use host source search rather than insecure file-read fallbacks. The existing Python runtime is sufficient; no Node/npm, SQLite/FTS5, native kernel, root or new package is needed.

Example (paths are illustrative; replace after locating real files):

    python3 scripts/code_intelligence.py /path/to/repo --path app/src/main/java/Main.kt --path app/src/main/res/layout/home.xml --query home --verify-answer

Reverse file impact (not a resolved call graph):

    python3 scripts/code_intelligence.py /path/to/repo --path app/src/main/java/Main.kt --path app/src/main/res/layout/home.xml --impact app/src/main/res/layout/home.xml --depth 2

Use a private, user-owned directory (0700) outside both source and skill trees only with authorization for local persistence. Save each snapshot to a fresh filename (0600); no overwrite or automatic cache cleanup. To reuse, add `--previous /private/cache/first.json --save-state /private/cache/second.json`. Do not import untrusted cache files: validated schemas and content hashes do not authenticate cached records. State contains file paths, symbol names, lines and hashes, not source bodies. It may still be sensitive. Do not share or persist it outside the authorized private location.

For context deduplication use `--span-path PATH --span 1:100 --served 20:50 --served-sha256 HASH` with the same scanned PATH. Ranges are sorted, disjoint and inclusive. The actual file is rechecked; only previously served ranges with the same full SHA-256 can be omitted. If changed or unknown, return the requested ranges. The caller must have actually read the omitted ranges at that digest in the same task context.

## Evidence and bounds

- Python definitions/call candidates/import-from references are AST-derived. Java/Kotlin/Smali definitions and call candidates are conservative lexical hints; comments/string literals are masked where supported. Kotlin complex declarations, overloads, inheritance and dynamic/JNI/reflective bindings are not resolved. Generic references only link to a unique observed definition; unresolved or ambiguous references remain explicit.
- Android XML uses the existing bounded safe parser (DTDs/entities prohibited). Resource declarations, XML resource references, id definitions and selected manifest component names are linked heuristically. Resource qualifiers are retained as distinct files; prefer candidates within the same observed source-set prefix. Module/package namespaces, actual merge/overlay priority, custom views, Compose navigation and generated bindings require source/authorized semantic inspection. XML locators are file-level (null line); no invented line locations. Gradle catalog aliases are parsed with the standard TOML parser and matched to lexical libs references; no dependency resolution or Gradle execution.
- `SCOPED` means processed within explicit paths, never repository-wide completeness. `PARTIAL` means some selected files/records/relationships were skipped or bounded. `STALE` means observed scope changed or requested final validation failed. For critical conclusions use `--verify-answer` or reread authoritative source: `CURRENT_AT_CHECK` is a point-in-time content check, never a lock against later concurrent edits. Unknown/mismatched final checks suppress the graph. Unresolved references and partial coverage are not proof of no impact.
- Defaults: 128 explicit files, 256 KiB per file, 8 MiB total source reads per scan, 256 records per file, 4,096 total records, 2,048 combined edges/unresolved entries and a cooperative 5-second scan budget. Optional final verification has its own bounded reread budget. Git scope probes use a bounded existing helper with a two-second limit each. No promises of hard real-time cancellation of Python/OS parsing; use smaller scope on constrained devices. CLI query output is capped at 50 matches; impact is bounded by depth and number of paths. No background workers.
- Reuse existing `engines/bounded_capture.py`, `engines/safe_xml.py` and `engines/resource_paths.py`. Path allowlist is intentionally conservative; unknown/sensitive/oversized, nonregular, traversal, hardlinked or symlinked sources are excluded. This is not a sandbox nor a secret detector; authorize the selected scope and avoid sensitive content. An unsupported host or unsupported language is a reason to use existing tools, not to install anything.
- AntiGem native Markdown exports this guide and existing contracts only; CLI use requires an already available trusted checkout/core and authorized terminal. Codex may invoke the script from its actual workspace. ChatGPT hosted skill may only invoke tools it actually has; use GitHub connector or direct source retrieval when local execution is unavailable. No local device access or MCP server is implied.

Follow DEV_FIRST, BRANCH_FAST, CI Economy, signing, security, verification and authorization contracts unchanged. Measure actual paired tasks before claiming speed, token, memory or precision gains; tests on fixtures do not certify Android runtime compatibility or parity with upstream graph tools.
