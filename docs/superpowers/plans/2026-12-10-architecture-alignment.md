# Architecture alignment implementation plan

Historical design record. For the current implementation and measurements, see the [architecture](../../ARCHITECTURE.md) and [evaluation](../../evaluation-report.md).

Goal: implement the agreed Next.js/FastAPI/Supabase product and missing FR-01–09 behaviors while retaining useful legacy reference code.
Architecture: Next.js static client on Cloudflare Pages; versioned FastAPI routes on Render; PostgreSQL/pgvector source retrieval and lifecycle storage. Legacy Streamlit/Chroma code remains non-production reference.
Spec: the conversation's approved architecture and docs/REQUIREMENTS_AUDIT.md. User explicitly requested implementation and continued after scope was described.

## Constraints

- GitHub operations use gh. Every commit uses git commit -S with a clear message.
- User updated destination: continue in akhilt2/IT-Ticket-Analysis on akhil; checkpoint signed and pushed.
- No privileged remediation or automatic closure; no undisclosed simulated MTTR or performance claims.
- Hosted mode must fail closed if database/session configuration is absent; demo memory mode explicit.
- Use per-session access, idempotent writes, source versions, independent outcome events and labelled uncertainty.

## Tasks

- [x] 1. Add failing lifecycle/API tests: session isolation, feedback target validation, duplicate submissions, manual/assisted timing and reopened outcomes. Implement models, storage, metrics and routes.
- [x] 2. Add failing evidence tests: inaccessible/future/unreviewed sources, missing metadata, unsupported generation, duplicate semantics, provider failures. Implement retrieval, provider and evidence-gated analysis.
- [x] 3. Implement PostgreSQL schema, repository, pgvector retrieval, reviewed synthetic demo seed and local integration verification. Prove persistence and constraints against a real local database where available.
- [x] 4. Build static Next.js/Tailwind/shadcn interface: ticket create/list, analysis/evidence, feedback, manual workflow, outcomes, metrics and authorized audit. Verify build and browser flow.
- [x] 5. Add Render/Cloudflare configuration, setup guide, correct evaluation and examples; run all applicable checks, review the final diff and fix material failures.

## Review focus

- Session/ID tampering must not expose another analyst's records.
- Retries and concurrent requests must not duplicate tickets, analysis calls or resolution events.
- Useful feedback must not set resolution time; reopening must remove the ticket from completed cohorts until resolved again.
- Similarity and a valid quote do not prove a generated action; use explicit eligible source steps.
- Missing database/provider configuration must be visible, with no silent memory persistence in production.

## Ledger

- Baseline: 23 tests passed, 6 skipped because no legacy index exists. No product changes yet.
- Parallel audit workers unavailable due usage limits; continuing direct inspection and implementation.

- Working checkpoint: 30 PostgreSQL-backed tests pass; Next static build and two Chrome browser workflows pass. Supplied data/evaluation and deployment documentation are implemented; final CI review remains.
- Final review: checkpoint GitHub CI passed both jobs. Retrieval reporting now requires actual semantic contribution, vector tests roll back temporary data, and the backend suite passes 31 tests. Validation/test reports refreshed for both retrieval implementations; cloud rollout and exact BoardUI integration await external inputs listed in the implementation status.
