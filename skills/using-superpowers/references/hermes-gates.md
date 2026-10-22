## Code-fix gates (Hermes)

Code changes on Hermes follow these gates on top of `test-driven-development`
and `requesting-code-review`. They exist because same-session self-review
misses bugs and "fixes" them into worse ones; the mechanical gates below are
what actually catch it.

1. **Red loop first.** Write a failing test and *watch it fail* for the right
   reason before touching production code. No patch without a watched red.
2. **Mutation check.** After the fix is green, revert the fix in a scratch
   copy and confirm the new test goes red. A test that passes without the fix
   is dead weight.
3. **Coverage counts.** If the `ocr` CLI is available, run
   `ocr delegate preview --format json` over the change and give every
   `reviewable_files` entry an explicit verdict — that list is a hard
   coverage assertion, not a sample.
4. **Independent review.** Review the diff with a fresh context, never your
   own session history: `omp -p --no-session` (or a dispatched reviewer)
   given the diff plus a written contract. A fresh context on the same model
   removes context bias, not model bias — gates 1–3 carry the real protection.
5. **Two-round cap.** One finding, one change. After two fix rounds that each
   still produce findings, stop and report to your human partner instead of
   thrashing; do not ship with open findings.

Separation of duties applies to review, not to red/green: the implementer
watches the tests fail and pass (gates 1–2 are the implementer's job), but
the same session must not independently review its own diff — gate 4's
review belongs to a fresh context or a separate session.
