# Hybrid classification implementation record

Historical design record. For the current implementation and measurements, see the [architecture](../../ARCHITECTURE.md) and [evaluation](../../evaluation-report.md).

User approved implementation of the proposed hybrid approach after reviewing the plan. ECC evaluation and cost-control guidance was applied. No live paid API invocation or cloud rollout is included in this checkpoint.

## Acceptance criteria and work

- [x] Normalize historical Naive Bayes class scores; preserve unknown-input abstention and exclude private/future training records.
- [x] Define supplied taxonomy pairs with explicit explanatory definitions and exclusions. Fit a reproducible validation-only bin/threshold policy; disable it for mismatching corpora/taxonomies or earlier tickets.
- [x] Separate classification from resolution selection. Skip OpenAI for supported local predictions; validate structured model pairs, source IDs and exact input excerpts; require review for uncalibrated model results.
- [x] Bound prompt/output size, disable retries and enforce shared daily token reservations that survive analysis rollback. Keep paid calls opt-in.
- [x] Preserve original analysis snapshots while recording analyst confirmations, corrections and information requests. Test ownership, idempotency, unchanged lifecycle and audit inclusion.
- [x] Show classification route/confidence/review state and editable analyst decisions in Next.js. Verify correction persistence and existing workflows in the browser.
- [x] Report category/subcategory metrics, confusion counts, review coverage, accepted errors, confidence bins and token usage. Publish the overlapping-date assumption and reused-test-data limitation.
Delivery: sign the verified change with `git commit -S`, push `akhil`, and check CI for that exact commit. Report the remote result in the task.

## Verification and scope limits

Backend tests cover classifier routing, temporal/access boundaries, calibration sample sufficiency, provider schema/allowlisting/failure/budget behavior using mocked HTTP, and PostgreSQL concurrency. Browser tests cover assisted, manual/mobile and corrected-classification audit/reload flows. CI verifies deterministic calibration artifacts.

A fresh independently labelled challenge set, account-supported model selection with live evaluation, analyst usefulness ratings and a controlled MTTR study remain external validation work. This implementation does not present mocks or synthetic confidence bins as evidence of live OpenAI accuracy or production calibration.
