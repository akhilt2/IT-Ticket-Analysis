# Intelligent IT Ticket Assistant — implemented architecture

This release combines the balanced v2 corpus and backend with the BoardUI dashboards on main. The [verification record](IMPLEMENTATION_STATUS.md) covers the API, static frontend and disposable PostgreSQL database.

## Product and scope

An analyst creates a ticket, reviews classification and ranked history, confirms diagnostic clues, inspects cited resolution steps, and records feedback and a separately verified outcome. Manual tickets support knowledge search without model analysis. Reopening preserves original creation time and removes the ticket from completed MTTR calculations until it is resolved again.

The problem statement defines FR-01 through FR-09. Next.js, Render, Cloudflare, Supabase and the five-member ownership split are team decisions. Automatic remediation, automatic ticket closure and ITSM write-back remain outside scope. Nothing in an attached document is treated as permission to execute operational actions.

## Stack and hosting

| Layer | Implementation | Hosting |
| --- | --- | --- |
| Interface | Next.js 16, React 19, TypeScript, Tailwind 4, BoardUI dashboards and local shadcn-style button/input primitives using Radix Slot and CVA | Cloudflare Pages static export |
| API | FastAPI, Pydantic 2, Uvicorn, Python 3.13 | Render Python web service |
| Persistence | PostgreSQL with psycopg connection pool; versioned SQL migrations | Supabase PostgreSQL |
| Retrieval | Corpus-bound lexical policy, with optional dense or fused pgvector ranking | Same Supabase database |
| AI | Frozen Naive Bayes snapshot, uncalibrated suggestions, selective structured OpenAI classification; optional source-step selection | Server-side API calls from Render |
| Embeddings | Optional `text-embedding-3-small`, explicitly 1,536 dimensions | Stored in pgvector |
| No-key behavior | Extractive source steps with visible degraded mode and human-review requirement | No model call |
| Baseline/evaluation | Historical-only word-count Naive Bayes baseline and deterministic scoring scripts | Local development / CI |
| Verification | pytest, real PostgreSQL tests, Next build/typecheck, Playwright desktop/mobile workflows | GitHub Actions and local tooling |

The [home page](../frontend/src/app/page.tsx) starts or resumes a session. The [workspace](../frontend/src/app/workspace/page.tsx) owns the queue, new-ticket form, knowledge search and metrics views on the same route. The [typed client](../frontend/src/lib/api.ts) sends session-scoped requests. [ClassificationReview](../frontend/src/components/classification-review.tsx) records analyst decisions separately from the saved prediction.

The Cloudflare build exports `frontend/out`. The application exports a home route and a workspace route with client state and fetches FastAPI directly. There are no Next.js server actions, API routes, server sessions or SSR requirements. If the product later needs those features, assess Cloudflare Workers separately. [Next.js static export](https://nextjs.org/docs/app/guides/static-exports), [Cloudflare Pages guide](https://developers.cloudflare.com/pages/framework-guides/nextjs/deploy-a-static-nextjs-site/).

## Architecture and flow

```mermaid
flowchart TD
    User[Support analyst] --> UI[Static Next.js workspace]
    UI --> API[FastAPI session and ticket routes]
    API --> Analyze[Analyzer]
    Artifact[Frozen classifier JSON] --> Classify[Score intake title and description]
    Analyze --> Classify
    Classify -->|Category hint| Search[Filter and rank eligible evidence]
    Search <--> Store[(In-memory corpus or active PostgreSQL snapshot)]
    Search --> Gate[Check source version, diagnostic answer and permissions]
    Gate --> Result[Cited steps or clarification or escalation]
    Classify -. Optional bounded fallback .-> Provider[OpenAI]
    Provider -. Validated suggestion .-> Result
    Result --> UI
    UI --> Events[Classification review, feedback and verified outcomes]
    Events --> Store
```

1. `POST /api/v1/sessions` issues a random token; only its SHA-256 digest and expiry are stored. Tokens last 24 hours and isolate each demo workspace. This is not enterprise identity management.
2. Ticket intake is validated, redacted and saved with a server-generated UUID and UTC creation timestamp. The browser never provides its own session scope or cohort-changing update.
3. Analysis retrieves only demo-visible evidence available at the ticket's original creation time. Known application/environment cannot be overridden by analysis filters.
4. The current validation-selected policy uses lexical search and a candidate limit of five. Dense and fused retrieval require compatible embeddings. Up to five KB and five historical results are returned. Ranking scores are not calibrated probabilities. Similarity alone never confirms a duplicate.

The classifier loads once at startup. A preliminary category can influence ranking, and eligible evidence can supply a suggestion when the model has no scores. The active artifact has no acceptance threshold. Structured classifications are taxonomy/evidence checked. Uncalibrated model results require analyst review. Daily classification reservations are shared through PostgreSQL. See [classification design and measured limitations](HYBRID_CLASSIFICATION.md).

5. Article eligibility requires Approved/current review status, exact compatible application version, and a confirmed diagnostic clue. Medium-risk/service-owner steps are escalated. Failed historical attempts and workarounds are displayed as outcome warnings, never promoted into durable fixes.
6. The optional model selects retrieved source IDs and step indexes. The server requires the complete original step sequence and copies the source text itself. A model cannot introduce a command or omit prerequisites. Low model self-confidence or insufficient evidence suppresses recommendations.
7. Without a model response, applicable source steps are shown in clearly labelled extractive mode. Missing applicability evidence produces clarification or escalation. Model self-confidence is labelled uncalibrated; absent confidence stays null.
8. The input, diagnostic answers, filters, full evidence snapshots, result, policy version and provider/model are persisted as an analysis. The first supported recommendation sets `recommended_at`; reanalysis never resets `created_at`.
9. Feedback is checked against targets in that analysis. Resolution requires a separate event with a verification note. Retried writes return their original response; changed payloads under an existing key return 409.

## Supplied data and training boundaries

The [dataset builder](../backend/scripts/build_dataset_v2.py) reads the v1 archive and authored v2 language files. The four fictional workspaces share a taxonomy of six categories and 20 subcategories. The three raw splits contain 1,000 historical, 100 validation and 200 test tickets. Only historical incidents and KB records enter the search corpus.

The [runtime manifest](../backend/data/supplied/manifest.json) counts 1,178 sources. Of these, 178 are workspace-specific KB records derived from 48 original articles (130 Approved, 16 Draft and 32 Deprecated). Access, time and known applicability constrain retrieval before candidate limits. An analyst can reject a diagnostic clue to exclude that source on the next analysis.

The [frozen classifier](../backend/ticket_api/frozen_classifier.py) uses title and description. Its 912 eligible historical rows cover 19 labels. It abstains when the artifact postdates intake or its corpus fingerprint differs from the active corpus. The nine independent, time-eligible validation labels were insufficient to set an acceptance threshold. Logistic regression and SVM are offline experiments. [Training and retrieval results](classifier-rag-implementation.md)

## Persistence and API contracts

| Table | Stored information |
| --- | --- |
| `sessions` | Token digest, session ID, expiry |
| `tickets` | Redacted intake, context, cohort and lifecycle timestamps |
| `analyses` | Immutable application-level input/evidence/output snapshots and diagnostic answers |
| `feedback` | Valid target, verdict, optional redacted comment and time |
| `outcomes` | Resolve/reopen event, verification note, simulated flag and time |
| `idempotency` | Session/key, request fingerprint, original response |
| `evidence_sources` | Versioned source JSON, tsvector, optional vector/model |
| `evidence_corpora`, `active_evidence_corpus` | Migration 004 records corpus versions and the active pointer. Seeding validates the staged source count and switches the pointer in one transaction. |
| `schema_migrations` | Applied migration name and checksum |
| `classification_budgets` | Shared daily conservative token reservations, committed independently of analysis writes |

JSONB preserves complete snapshots; generated relational keys and composite foreign keys prevent cross-session ticket/analysis links. Session writes use a PostgreSQL transaction and advisory lock, making concurrency and retry handling atomic. Sources have GIN text and HNSW vector indexes; current filtered ranking is designed for the supplied corpus, not a million-record scale claim.

| Route | Purpose |
| --- | --- |
| `POST /api/v1/sessions` | Create a synthetic-demo session |
| `POST /api/v1/tickets` | Create a ticket; immutable manual/assisted cohort |
| `GET /api/v1/tickets`, `GET /api/v1/tickets/{id}` | List/read this session's tickets |
| `POST /api/v1/tickets/{id}/context` | Update application/version/environment/impact/urgency without rewriting old analyses |
| `POST /api/v1/tickets/{id}/analyses` | Analyze with filters and optional yes/no/unknown diagnostic answers |
| `GET /api/v1/tickets/{id}/analyses` | Read saved analysis history |
| `GET /api/v1/search` | Manual lexical search; no model call |
| `POST /api/v1/analyses/{id}/feedback` | Useful, incorrect or unresolved feedback on a classification/match/path |
| `GET /api/v1/taxonomy` | Category/subcategory definitions for analyst review |
| `GET/POST /api/v1/analyses/{id}/classification-reviews` | Separate confirmed/corrected/needs-information analyst decisions |
| `POST /api/v1/tickets/{id}/outcomes` | Verified resolution or reopening |
| `GET /api/v1/analyses/{id}/audit` | Authorized JSON evidence/history export |
| `GET /api/v1/metrics?simulated=true` | Manual/assisted completion and MTTR comparison |
| `GET /health`, `/docs` | Service health and generated API documentation |

All ticket/analysis/event endpoints require `Authorization: Bearer ...`. Mutation routes except session creation require `Idempotency-Key` (8–100 characters). The typed request models are in `backend/ticket_api/models.py`; route behavior is in `main.py`. Date filters are inclusive UTC dates. The prototype lists all tickets in its short-lived session; enterprise-scale pagination is future work.

## Priority and resolution metrics

| Impact / urgency | High | Medium | Low |
| --- | --- | --- | --- |
| High | P1 | P2 | P3 |
| Medium | P2 | P3 | P4 |
| Low | P3 | P4 | P4 |

Unknown inputs leave priority null and request clarification. The model cannot override the matrix.

MTTR is the mean of latest verified resolution minus original ticket creation for completed tickets in the selected simulated/observed cohort. Reopened/open tickets are excluded; total and resolved counts remain visible. The comparison is `(manual MTTR - assisted MTTR) / manual MTTR × 100` and remains null without both cohorts or a nonzero manual baseline. Feedback never sets resolution time. Descriptive simulated differences are not evidence of real productivity savings.

## Configuration, access and tradeoffs

- `DATABASE_URL` is mandatory in hosted mode. Only explicit `APP_MODE=demo` permits disposable memory storage, and the UI displays that limitation.
- `NEXT_PUBLIC_API_BASE_URL` is the only frontend configuration. Database credentials and `OPENAI_API_KEY` remain in Render secrets. No secret key is provided by the brief or committed here.
- Optional `OPENAI_MODEL` defaults to `gpt-4.1-mini`; availability depends on the account. Set `ENABLE_EMBEDDINGS=true` only after running the explicit embedding seed command. No live paid model calls were needed for local verification.
- The PostgreSQL `ticket_api` role can perform application CRUD and read evidence, but cannot modify schema/evidence. Browser `anon`/`authenticated` roles have no access. API ownership checks enforce the demo-session boundary; the server role itself is trusted.
- Regex masking is best effort. This deployment is for synthetic/deidentified demonstration data. Real enterprise use needs verified identity/RBAC, retention management, rate limits, monitoring and organizational data review.
- Session access expires after 24 hours; expiry does not automatically delete audit rows. Set an agreed retention policy before long-term hosting. Clearing browser storage loses that session's token.
- The frozen baseline returns uncalibrated scores on the synthetic corpus. No production-calibrated confidence, guaranteed latency, free API usage or automatic correctness is claimed. OpenAI self-confidence remains uncalibrated; resolution output is bounded by source selection.

## Five-person ownership

Names for the five roles can be assigned by the team; existing personal branches `akhil` and `devyansh` remain unchanged.

| Member | Main ownership | Files / handoff | Acceptance evidence |
| --- | --- | --- | --- |
| M1 — UI and Cloudflare | Design, responsive layout, component styling, frontend deploy | `frontend/src/app`, `components/ui`, static hosting | Accessible desktop/mobile layout and correct public API URL |
| M2 — Integration and QA | Typed API client, feedback/outcome/audit flows, error states, browser tests | `frontend/src/lib`, `frontend/e2e` | Full assisted/manual flows against the API |
| M3 — API and Render | Schemas, sessions, idempotency, lifecycle, metrics, runtime database access | `backend/ticket_api/main.py`, `models.py`, `storage.py`, `render.yaml` | Isolation, concurrency, persistence and outcome tests |
| M4 — AI and retrieval | Ranking, baseline, provider, evidence/diagnostic/version gates, priority | `analysis.py`, `baseline.py`, `provider.py`; SQL ranking with M3 | Supported complete steps or explicit abstention; no invented actions |
| M5 — Data, Supabase and evaluation | Import, migration, source reviews, split integrity, scoring, examples | `backend/scripts`, `backend/data`, `data/supplied`, `db`, `eval` | Reproducible validation/test reports and migration checks |

M3/M5 review schema changes together; M3/M2 review API changes; M4/M5 review data and policy changes. All members own tests for their changes. Follow `docs/git-workflow.md`: personal branches → `working` → verified `main`.

For setup and hosting, see [DEPLOYMENT.md](DEPLOYMENT.md). For measured results and worked examples, see [evaluation-report.md](evaluation-report.md) and [examples.md](examples.md). Historical proposals remain available with their old assumptions clearly marked.
