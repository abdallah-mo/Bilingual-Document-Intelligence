# DI-001 · independent review disposition

The user approved a fresh-context, read-only reviewer. Review was performed on this local implementation without a Git commit. The initial static findings are in `initial-review.md`.

The subsequent independent code review examined the source, test harness, test results, screenshot and memory report, then requested changes:

- **Arabic times:** confirmed by reproducing `الوقت: ٣٤:١٢` from the visual string for `الوقت: ١٢:٣٤`. Added a regression using the visual characters and another using a newly generated PDF. Preserve colon-separated digit runs.
- **Memory interpretation:** the reviewer asked whether process RSS must stay below *current* available RAM minus 1 GiB. S8 sets the cap from preflight and separately checks the actual free reserve during the run. Subtracting the app's working set from already reduced free memory again would double-count in-use pages. The guard comment now explicitly names both checks.

Nonblocking limitations: browser trials reload between uploads. Replacing an active document, concurrent sessions and delayed callbacks belong to DI-003. Position-spaced text without explicit space glyphs may not be reconstructed correctly outside the controlled trial domain.

On recheck the reviewer accepted the Arabic time fix and withdrew the live recalculation request. The reviewer also identified a stricter interpretation of “declared upper bound”. The resolution is to record both the available allowance and the declared ceiling, and enforce the smaller of the two along with the live 1 GiB reserve. This keeps the original preflight tests for the dynamic allowance and adds a separate runtime cap regression.

Final static confirmation: the reviewer closed the S8 finding after inspecting `Watch.budget`, `within_limit` and the regression that rejects 1.5 GiB against a 1 GiB declaration even when 3 GiB would be available. All reported review blockers are closed. Execution evidence is from the separate verification harness.
