# Principal refinement validation — 2026-12-03

Scope: local Python and metadata validation of the supplied repository snapshot (released metadata 6.1.2; changes remain under proposed 7.0.0 / Unreleased). No Android build or CI dispatch.

| Check | Actual result |
|---|---|
| Original Python suite | 207 tests, all passed |
| New focused suite | 7 tests, all passed |
| Full modified Python suite | 214 tests, all passed (17.693 s) |
| `python3 scripts/skill_engine.py validate .` | VALIDATED; local metadata/reference checks |

Commands: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v` and `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p test_principal_refinement.py -v`.

New coverage: profile requirement, SVG structure/paint inventory, missing viewBox, active/external constructs, DTD/entity/processing instruction rejection, malformed/oversized/deep inputs, CLI exit codes and non-mutation, routing/source catalog. The tests include fixtures and simulations from the original suite; they are not real APK, signer, device, CI or external plugin evidence. No live agent adherence, SVG rendering, visual identity approval, benchmark savings or upstream runtime compatibility has been tested. No upstream code was installed or executed. Original release metadata and build policies remain unchanged.
