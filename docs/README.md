# Relay documentation

These guides describe the local balanced-dataset-v2 working tree. Start with the [demo and screenshots](../README.md) or follow an incident through the [worked examples](examples.md).

| Question | Where to look |
| --- | --- |
| What happens between ticket intake and verified resolution? | [Architecture, API contracts and storage](ARCHITECTURE.md) |
| Which model serves requests and why does every prediction need review? | [Hybrid classification](HYBRID_CLASSIFICATION.md) and [training experiments](classifier-rag-implementation.md) |
| What is in the corpus? | [Balanced v2 dataset](dataset-v2-report.md) and [runtime manifest](../backend/data/supplied/manifest.json) |
| How do memory and PostgreSQL compare? | [Evaluation report](evaluation-report.md) and [per-query results](../eval/synthetic-v2/) |
| How do I run, test or deploy the app? | [Deployment guide](DEPLOYMENT.md), [verification record](IMPLEMENTATION_STATUS.md) and [Git workflow](git-workflow.md) |
| What remains for the team? | [Handoff](project-plan.md), [requirements audit](REQUIREMENTS_AUDIT.md) and [external dataset review](real-dataset-review.md) |
| Which files can we remove? | [Cleanup candidates and dependencies](cleanup-review.md) |

## Historical records

The [original proposal](solution-plan.md), [data plan](data-and-evaluation.md), [implementation plans](superpowers/plans/) and [design specifications](superpowers/specs/) record earlier decisions. The [v1 evaluation](evaluation-report-v1.md) and [v1 worked examples](examples-v1.md) use the archived corpus. The [implementation ledger](implementation/classifier-rag-progress.md) records the retraining work that followed.
