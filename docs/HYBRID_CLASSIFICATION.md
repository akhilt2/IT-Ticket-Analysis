# Hybrid ticket classification

Implemented for the agreed FR-01/FR-05 improvement. The existing classification output remains in each immutable analysis snapshot. Priority still comes from the impact/urgency matrix; resolution safeguards remain independent.

## Decision flow

1. Fit/cache the local Naive Bayes classifier using only visible, resolved historical ticket text available at the ticket's intake time. No validation/test tickets or reviewer answers are training inputs.
2. Produce normalized class probabilities and compare the top label with the highest-ranked eligible historical/approved-KB evidence.
3. Apply the versioned confidence policy only when the training corpus and taxonomy hashes match and its calibration timestamp precedes the ticket. A supported prediction above the validation-selected threshold stays local.
4. Otherwise, request one structured OpenAI classification if explicitly configured and within budget. Send only allowlisted ticket fields, the taxonomy definitions/exclusions and at most five short evidence excerpts. Classification does not depend on an available resolution article.
5. Validate the taxonomy pair, source IDs and exact ticket excerpt. Refusal, incomplete/invalid output, timeout or exhausted budget leaves the local suggestion flagged for review. Unknown information remains unknown. OpenAI predictions always require analyst review until their confidence is independently calibrated.
6. The analyst confirms, corrects or requests information. Reviews are appended separately; original predictions, priority, ticket state and resolution timestamps are unchanged. Corrections do not silently retrain the classifier.

## Confidence and thresholds

`backend/data/taxonomy.json` defines the 20 supplied category/subcategory pairs. Its explanatory definitions/exclusions are implementation assumptions for team review, not additional ground-truth labels supplied by HCLTech.

`python -m backend.scripts.calibrate_classifier` reproducibly creates `backend/data/classification_policy.json` using 912 Normal historical tickets and 57 Normal validation tickets created after the final historical resolution. Forty-three validation rows are excluded for time or scope. Test labels are not used for fitting.

The policy reports smoothed observed accuracy within five probability bins; at least 20 validation observations are required to use a bin. It chooses the lowest observed score threshold whose supported validation predictions have a 95% Wilson lower precision bound of at least 0.90 and at least 20 observations. Those are provisional demo acceptance criteria, not a production SLA. If no threshold meets them, every classification requires review.

The current selected threshold is about 0.9982; the populated confidence bin has 57 correct observations and a smoothed estimate of 58/59 (about 0.983). These templated examples do not establish generalization. Threshold selection and bin fitting share a small validation set, so their apparent accuracy is optimistic. The test set has been inspected in prior work; it is a regression set, not a fresh final holdout.

Replay assumes labels were available by the last validation creation/resolution timestamp because actual annotation times are absent. Before that timestamp the policy is disabled. Changes to the training corpus or taxonomy invalidate it automatically. Changes to classifier logic must bump `VERSION` and rerun calibration. Do not retrofit calibration to earlier evaluation tickets or loosen thresholds based on test errors.

Returned confidence types distinguish:

- `validation-bin estimate (synthetic)`: aggregate empirical local reliability, not certainty for the individual ticket.
- `uncalibrated local probability`: normalized Naive Bayes score, not measured accuracy.
- `uncalibrated model self-report`: OpenAI's stated confidence; never auto-accepted.
- `not available`: insufficient classifier evidence.

`requires_review=false` means the local routing gate passed, not that an analyst verified the ticket. All resolution paths still require human review.

## OpenAI configuration and cost controls

Apply migration 003 before enabling paid classification. On Render set:

```dotenv
ENABLE_OPENAI_CLASSIFICATION=true
OPENAI_CLASSIFICATION_MODEL=YOUR_ACCOUNT_SUPPORTED_STRUCTURED_OUTPUT_MODEL
CLASSIFICATION_DAILY_TOKEN_BUDGET=100000
# Optional; only set an effort supported by your selected model.
OPENAI_CLASSIFICATION_REASONING_EFFORT=low
```

Also provide `OPENAI_API_KEY` as a backend secret. No live model has been benchmarked for this feature; choose an account-supported low-cost model using the evaluation below. An explicit model and positive token budget are required. Defaults disable paid classification. Resolution generation now requires the separate `ENABLE_OPENAI_RESOLUTIONS=true` flag; approved extractive resolution steps remain the default. Embeddings remain independently optional.

Each classification has no SDK retries, a 20-second timeout, at most 800 output/reasoning tokens and a 24,000-byte prompt/schema limit. Daily reservations conservatively use prompt UTF-8 bytes plus output/envelope allowance. Reservations are retained on failures, so the cap is deliberately more restrictive than actual billed token counts. Successful usage and model identity are captured in the analysis audit.

PostgreSQL reservations are shared across workers/sessions and survive an analysis rollback. They use a short separate database connection to avoid deadlocking a fully occupied application pool; allow connection headroom above the five application connections. The memory demo budget resets on restart. This cap applies only to classification, not optional embedding/resolution calls or other applications using the key. Convert the token cap to a spending allowance using the chosen model's actual current prices; it is not a dollar billing guarantee.

## APIs and analyst review

- `GET /api/v1/taxonomy`: session-authorized label definitions.
- `POST /api/v1/analyses/{id}/classification-reviews`: `decision` (`confirmed`, `corrected`, `needs_information`), `note`, and category/subcategory only for a correction. Requires an idempotency key.
- `GET /api/v1/analyses/{id}/classification-reviews`: review history scoped to the owning session.
- Existing audit export includes the original prediction and review events with predicted/confirmed labels. Generic Useful feedback is distinct from an explicit confirmation.

The Next.js classification card displays route, confidence type, supporting IDs/excerpt and review status. The review form validates category/subcategory choices and reloads saved decisions.

## Evaluation

Run the normal validation/test commands in `DEPLOYMENT.md`. Reports now include category/subcategory macro-F1, review rate, accepted errors, confidence bins by type, error cases and API usage. `--classification-mode local` provides a local-only comparison. Offline hybrid calls no provider.

For an explicitly authorized paid experiment, configure the variables above, then run validation before test with identical model/configuration:

```bash
python -m backend.scripts.evaluate --split validation --classification-mode openai --allow-paid-api --max-live-calls 100
python -m backend.scripts.evaluate --split test --classification-mode openai --allow-paid-api --max-live-calls 200
```

Use `--classification-mode hybrid` to compare selective routing. The process call limit and daily token cap both apply. Any cap/failure leaves fallback rows; inspect routes and usage before treating a run as a full OpenAI comparison. Prefer a dedicated test key/database. No paid runs were performed during implementation. HTTP-mocked SDK tests establish request/validation behavior, not model quality.

Still required before production confidence claims: an independently labelled challenge set, a live local/OpenAI/hybrid comparison, analyst usefulness review, and the separate counterbalanced MTTR study. An LLM judge and fine-tuning are not enabled.
