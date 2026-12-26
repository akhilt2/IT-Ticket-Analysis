# Five-person project handoff

The implementation, data import and deployment configuration live in `akhilt2/IT-Ticket-Analysis`, local development branch `codex/balanced-dataset-v2`. [ARCHITECTURE.md](ARCHITECTURE.md) describes the implemented design and contracts. [DEPLOYMENT.md](DEPLOYMENT.md) contains runnable setup commands.

## Team responsibilities

| Member | Owns | Immediate handoff / acceptance |
| --- | --- | --- |
| M1: UI and Cloudflare | Next.js shell, Tailwind/shadcn styling, responsive behavior, the single-route analyst workspace | Review the rendered desktop/mobile UI; configure Pages root `frontend`, output `out`, and API URL |
| M2: Integration and QA | Typed API calls, analysis history, diagnostics, feedback, outcomes, exports, browser tests | Run Playwright; repeat assisted/manual workflows against hosted endpoints |
| M3: API and Render | Session scoping, schemas, transactions, lifecycle, metrics, runtime SQL access | Configure Render secrets/CORS; verify restart persistence and session isolation |
| M4: AI and retrieval | Classification, priority, ranking, model adapter, evidence/version/diagnostic gates | Review policy and prompt; optionally enable/evaluate a provider and embeddings with the agreed budget |
| M5: Data, Supabase and evaluation | Supplied CSVs, importer, migrations, seed, split integrity, baseline/evaluation | Apply migrations with admin credentials, seed sources, create runtime login, review evaluation and examples |

Keep existing `akhil` and `devyansh` branches for their owners. Assign the other three names/branches when the team chooses roles; the implementation does not invent teammate identities. M3/M5 jointly review migrations, M3/M2 API changes, and M4/M5 data/policy changes. Each member owns tests for their changes.

## Implemented workstreams

1. **API and data:** durable PostgreSQL records, idempotent writes, source snapshots, scoped feedback/audit, original creation time, resolve/reopen events and separate manual/assisted cohorts.
2. **AI and evidence:** historical/KB retrieval, optional model/embedding adapter, exact source steps, approval/version/diagnostic checks, uncertainty, failure/workaround warnings, no automatic remediation.
3. **Frontend:** create/select tickets, update context, analyze/answer questions, inspect citations/history, rate results, record outcomes, search manually, export audit and compare MTTR.
4. **Dataset/evaluation:** original split boundaries, Normal-only access, historical availability cutoffs, independently supplied duplicate/root-cause labels for scoring only, baseline training and validation/test reports.
5. **Delivery:** static export, Render blueprint, Supabase migrations, locked dependencies, CI and browser tests.

## Account-dependent completion

- Assign team members to M1–M5.
- Select/create Supabase, Render and Cloudflare projects. No cloud resources have been provisioned here.
- Apply migrations through 004, activate the corpus matching the frozen classifier, and configure runtime credentials, frontend API URL and exact CORS origins.
- If using OpenAI, provide the backend key and agree model/embedding cost limits. No key is required for extractive mode.
- Run the hosted acceptance flow and a counterbalanced human timing exercise before claiming real MTTR savings.

## Review and release

Use signed, understandable commits. Review `akhil` into `working`; promote to `main` only after shared acceptance. Do not merge directly or enable automatic deployments merely because local tests pass. The included evaluation is synthetic and templated; it validates behavior and scoring machinery, not enterprise generalization.

Optional later work: enterprise identity/RBAC, retention automation, global rate limits, calibrated confidence, larger-scale search optimization, external ITSM integrations and organization-reviewed operational runbooks. These are separate from the current synthetic prototype scope.
