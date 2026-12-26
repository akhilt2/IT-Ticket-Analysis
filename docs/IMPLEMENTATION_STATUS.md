# Verification record

On 26 December 2026 the local balanced-dataset-v2 working tree, including its uncommitted model, corpus and frontend, was copied into an isolated checkout for verification. All inputs were synthetic.

| Check | Result |
| --- | --- |
| Backend tests | 88 passed on Python 3.13, including all eight PostgreSQL integration tests. FastAPI’s test client emitted one dependency deprecation warning. |
| PostgreSQL setup | Applied migrations 001–004 to a disposable pgvector PostgreSQL 17 instance and seeded 1,178 sources. Tests covered replay-safe writes, session isolation, runtime permissions, and exclusion of stale source IDs after activation. |
| Frontend | Next.js production build and TypeScript check passed. The static export contains the application at `/`. |
| Browser workflows | Three Chrome workflows passed against the built frontend and a local memory API. They exercised diagnostic follow-up, citations, feedback, audit export, resolve/reopen, mobile manual search, and classification correction after reload. |
| Evaluation | Validation and test replays completed against both memory and PostgreSQL with lexical retrieval. The [report](evaluation-report.md) gives scores and denominators. |

The four [screenshots](../screenshots/) were taken by these browser workflows. To refresh them, build the frontend, run its [Playwright suite](../frontend/e2e/workflow.spec.ts), inspect the PNGs in `frontend/test-results/`, then copy the four matching images into `screenshots/`. [Setup and test commands](DEPLOYMENT.md#verification-commands)

Hosted availability, live OpenAI quality, dense/fused retrieval quality and real-world MTTR remain unverified.
