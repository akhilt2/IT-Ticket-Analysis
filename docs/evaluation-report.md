# Evaluation report — balanced synthetic v2

Replayed on 26 December 2026 using both the in-memory store and an isolated PostgreSQL 17 database with migrations 001–004. Both used the same frozen classifier and v2 corpus, lexical retrieval and zero provider calls. Historical v1 results are preserved in [evaluation-report-v1.md](evaluation-report-v1.md) and `eval/hosted/`.

| Store and split | Normal-access queries | Subcategory macro-F1 | Priority accuracy | Duplicate Recall@5 | Root-cause Recall@5 | Recommendation abstention |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Memory validation | 95 | 0.958 | 1.000 | 0.921 | 0.840 | 0.589 |
| Memory test | 176 | 0.947 | 1.000 | 0.947 | 0.888 | 0.574 |
| PostgreSQL validation | 95 | 0.958 | 1.000 | 0.862 | 0.769 | 0.589 |
| PostgreSQL test | 176 | 0.926 | 1.000 | 0.868 | 0.770 | 0.574 |

On test, both stores routed 138 classifications to the frozen model and 38 to retrieved evidence. Both required analyst review for all 176. The two stores use different lexical rankings. The following breakdown describes the memory run. [PostgreSQL validation output](../eval/synthetic-v2/validation-postgres.json) · [PostgreSQL test output](../eval/synthetic-v2/test-postgres.json)

## Interpretation

- Complete splits remain balanced by subcategory and priority. Normal-access scoring excludes 5 Validation and 24 Test rows; this filtered cohort is not perfectly balanced.
- Test category macro-F1 is 0.994. Subcategory performance is lower because independent split wording and shared applications remove easy shortcuts. Scores on different dataset versions are not a controlled model comparison.
- The baseline and hybrid route scored 0.942 and 0.947 subcategory macro-F1 respectively. Application-only subcategory lookup scores 15% on Validation and 8.5% on Test, compared with 100% on both v1 splits.
- Every classification requires review: no threshold met the unchanged validation reliability criterion. Zero automatically accepted mistakes is not evidence of perfect accuracy because zero classifications were accepted.
- The classifier has 912 eligible historical training tickets. The replay records the confidence type and review decision for each ticket.
- Duplicate metrics cover 38 Test queries with eligible historical positives. Hit@5 and MRR@5 are both 1.000. A known-incident follow-up is not independent new-outage generalization.
- Root-cause metrics cover 136 Test queries with eligible positives; 40 have none. Eligibility requires matching workspace/environment, access, and time. The application redesign changes this denominator, so do not attribute the change in recall solely to retrieval quality.
- Every emitted step has an exact citation (rate 1.000). This establishes source matching, not correctness or operational usefulness.

## Test scenario slices

| Primary scenario | Queries | Recommendation abstention |
| --- | ---: | ---: |
| clarification needed | 18 | 1.000 |
| failed prior attempt | 18 | 1.000 |
| knowledge gap | 7 | 1.000 |
| known incident follow-up | 38 | 0.447 |
| routine | 75 | 0.280 |
| unseen cause | 20 | 1.000 |

All 20 unseen-cause queries withhold resolution recommendations; this is a small authored challenge suite, not an independent safety guarantee. Failed-prior-attempt and routine cases still require human assessment: emitting or withholding a path alone is not a usefulness score.

## Reproduction and limits

Use the bundled frozen classifier. Run `python -m backend.scripts.evaluate --split validation`, then `python -m backend.scripts.evaluate --split test`. For the PostgreSQL rows, set `DATABASE_URL` to a migrated, seeded disposable database and append `--postgres` to both commands. Outputs are in `eval/synthetic-v2/`. Each report records the dataset version, manifest hash, policy/corpus hash, per-case results and exclusions. Test scoring requires a matching validation fingerprint; the fingerprint includes the raw-data manifest.

The [dataset improvement report](dataset-v2-report.md) documents the data contract, quality checks and reproduction. Exact-string separation does not eliminate semantic/template dependence. All examples, labels, source approvals and lifecycle timings are synthetic; test content was authored and inspected during development. No real analyst feedback, verified enterprise resolution, or manual-versus-assisted MTTR improvement has been measured. Live-model accuracy, production confidence, multilingual quality and dense/fused retrieval quality remain unmeasured.
