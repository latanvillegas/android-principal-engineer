# Validation report — Android Principal Engineer 6.0.0

- Baseline: 119/119 inherited tests passed locally.
- Full local suite: 133/133 Python unittest tests passed, including 14 new v6 tests (6.255 seconds).
- Tested manifest flags, exported component detection, rejection of XML entity declarations, workflow pattern detection including pinned versus tagged actions, source candidate classification, absence of raw log lines, symlink rejection, before/after candidate counts, stale ledger rejection, incomplete-coverage blocking, advisory gate behavior, evidence integrity, path traversal rejection, refusal to write reports inside the target and optional tool inventory.
- Test fixtures are synthetic and not evidence of actual vulnerable applications. No external scanners or independent agents were executed.
- Existing Android compilation, isolated signing, release controller and workflow templates were not changed. No Android build, GitHub Actions dispatch, real device test, store submission or approval was performed.
- Candidate scanning is limited to text patterns and source XML; it is not complete security coverage. Bug records validate evidence digests, not correctness of repairs. The gate checks declared records and is advisory; it is not an enforcement hook. External tools are detected, not integrated or automatically run. No raw evidence sanitizer or automatic remediation is claimed.
- The v5 validation record remains historical evidence. See [security v6](../references/security-v6.md) and [v5 validation](validation.md).

Reproduce from repository root using Python 3.11+ and the existing local tooling dependencies:

```sh
python3 -m unittest discover -s tests -v
```
