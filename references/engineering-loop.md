# Requirements, implementation and feedback
Use the repository's existing glossary and architecture decisions. If none exist, record important domain terms and decisions only as needed. Use the templates in `../templates/engineering/` for material changes; do not create unnecessary documents. Ask a concise Spanish question only when a missing product or security decision prevents correct work. State safe defaults for other choices.

## Vertical delivery
1. State the user-visible acceptance criterion and public test boundary (UI action, use case, repository interface, API contract). Identify what is not covered.
2. Add one behavior test for that criterion, with an expected result derived from the requirement rather than duplicated implementation. Run the test using trusted local tooling or authorized CI; capture the failing result. If no execution environment is available, label the baseline unexecuted rather than pretending RED occurred.
3. Make the smallest implementation that meets the criterion. Rerun the same release test and record the result. Add error and boundary cases as separate slices. Do not mock the behavior being verified.
4. Review dependencies, error handling, maintainability and the public interface; refactor with passing tests as a guard. Preserve existing architecture when suitable.

## Defects and performance regressions
Capture the precise symptom and build a repeatable signal before editing. Minimize inputs, identify a small set of ranked, falsifiable explanations, vary one relevant condition at a time and keep redacted evidence. Fix the cause and run the original reproduction and the relevant regression suite. If reproduction is unavailable, report the blocker, avoid speculative changes and propose the smallest safe next check. Retry within reasonable resource limits, stop on unresolved repeated failure or missing authority. Local release diagnosis is permitted; debug requires explicit request.

## Review
Compare the patch to the acceptance criteria and baseline, check lifecycle, concurrency, data migration, localization, accessibility, security and performance as applicable. A separate reviewer can inspect the exact changed commit if the runtime supports delegation. An ordinary self-review is useful but is not independent verification. Report the distinction.

Use [principal refinement](principal-refinement.md) for reuse-first implementation, risk-based diff review, measured optimization and deferred debt tracking.

Follow [DEV_FIRST](../policies/git-branch-policy.md) before repository changes. Work on dev by default; recommend promotion only, and never modify main or open a promotion PR without explicit authorization.

For CodeRabbit, Copilot and other external reviewers, apply [independent review](../policies/independent-review.md) to bind findings to the reviewed revision, reconcile evidence, preserve the owner's correction-authorization boundary and report measurable acceptance without extra mandatory builds.
