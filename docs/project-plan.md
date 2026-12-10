# IT Ticket Analysis and Resolution Assistant — project plan

Updated: 10 December 2026. Team size: **five**. Status: **design and implementation plan; application and deployments are not yet verified**.

This is the current plan for the agreed Next.js / FastAPI / Supabase architecture. It supersedes the older two-person Streamlit proposal for stack, hosting, ownership and implementation structure. Requirements come from `ITTicketAnalysis&Resolution_AIEngineer_Usecase1.docx`; specific tools, dataset sizes and milestones below are project decisions or proposals, not organizer requirements.

For the detailed adaptation of the supplied architecture reference, see [ARCHITECTURE.md](ARCHITECTURE.md). It expands the contracts, evidence checks, provider options and five-person implementation ownership in this plan.

## 1. Product and scope

Build an analyst workbench that receives an IT ticket, classifies it, retrieves similar historical incidents, and recommends a resolution with visible supporting evidence. The analyst reviews the recommendation, records feedback, and separately records a verified outcome.

| Requirement | Planned behavior |
| --- | --- |
| FR-01: Classification | Category, subcategory, priority, confidence and supporting input facts |
| FR-02: Similarity and duplicates | Ranked historical cases; distinguish related problems from possible same-incident duplicates |
| FR-03: Resolution | Conditional, actionable steps grounded in reviewed resolutions or approved knowledge |
| FR-04: Traceability | Source ID, version, excerpt and explanation of relevance for each recommendation |
| FR-05: Fallback | Clarification or escalation for weak, missing or contradictory evidence |
| FR-06: Feedback | Useful, incorrect or unresolved feedback on a match or recommendation |
| FR-07: Filters | Application, category, date, status, group and environment where data exists |
| FR-08: Audit | Persist input, classification, evidence, output and reviewer decisions |
| FR-09: MTTR | Record lifecycle timestamps and compare assisted handling with a manual baseline |

The prototype recommends actions. Automatic closure, privileged remediation and production ITSM changes are outside minimum scope. The initial public demo uses synthetic data only. Real enterprise data and enterprise identity integration require a separately validated access model.

## 2. Technology stack

| Layer | Choice | Responsibility / status |
| --- | --- | --- |
| Frontend | Next.js + React + TypeScript | Agreed application framework; client-side calls to FastAPI |
| Styling | Tailwind CSS | Agreed styling system |
| Components | shadcn/ui | Agreed reusable form, table, dialog, tab and badge components |
| UI design resource | BoardUI | User-selected; exact product URL/package, license and compatibility remain to be confirmed before installation |
| Backend | Python + FastAPI + Pydantic + Uvicorn | API contracts, validation, orchestration and HTTP serving |
| Persistence | Supabase PostgreSQL | Tickets, evidence, analyses, feedback and lifecycle events |
| Similarity search | pgvector plus PostgreSQL lexical search | Semantic retrieval with exact-term/error-code matching |
| Database access | psycopg with a small connection pool; versioned SQL migrations | Proposed simple Python database layer |
| AI generation | Hosted text model behind a provider adapter | Provider and exact model remain open; OpenAI is a candidate |
| Embeddings | Provider adapter; `text-embedding-3-small` if OpenAI is selected | Precompute corpus vectors; embed each new query |
| Verification | pytest, frontend type/build checks, browser workflow checks | Proposed test tooling; focused on requirement behavior |
| Hosting | Cloudflare frontend, Render API, Supabase database | Agreed providers |

Use one frontend and one backend service. Implement a bounded retrieve–generate–validate pipeline; fine-tuning and autonomous agents are not needed for the initial scope. Supabase supports the `vector` extension for embedding storage and similarity queries. [Supabase pgvector documentation](https://supabase.com/docs/guides/database/extensions/pgvector)

## 3. Interface and interaction design

The default screen is an analyst workspace with a compact navigation sidebar, ticket input/list area, and a larger analysis panel. Use readable text, restrained status colors and clear labels. Evidence should remain visible beside the recommendation on desktop; stack panels on mobile.

| Screen | Main contents | Key actions |
| --- | --- | --- |
| Ticket workspace | Title, description, service, environment, impact, urgency; synthetic example picker | Create ticket, analyze, request clarification |
| Ticket list | Search, filters, category, priority and lifecycle status | Open ticket, narrow results |
| Analysis detail | Classification, confidence explanation, ranked cases, resolution steps and evidence | Inspect source, mark feedback, record reviewed outcome |
| Metrics | Manual/assisted cohorts, resolution durations, recommendation latency and completion counts | Filter cohort, export authorized results |
| Audit detail | One ticket's input snapshots, analysis runs, source versions and reviewer events | Review history, export authorized record |

Use fixed routes such as `/tickets`, `/analysis?ticketId=...`, `/metrics` and `/audit?runId=...` if choosing static export; this avoids requiring build-time generation of a route for every future ticket.

Required states: empty, loading, completed, insufficient evidence, provider unavailable, persistence failure and invalid input. Disable duplicate submissions while a request is pending. Show textual status alongside color; provide labelled inputs, visible keyboard focus and accessible error messages.

Display classification confidence as **model-reported and uncalibrated** until calibration has been demonstrated. Show recommendation evidence strength separately. A useful-feedback click must not silently mark a ticket resolved.

## 4. Architecture and flow

```mermaid
flowchart TD
    USER[Support analyst] --> UI[Next.js frontend on Cloudflare]
    UI --> API[FastAPI on Render]
    API --> VALIDATE[Validate input and server-owned access scope]
    VALIDATE --> SEARCH[Lexical and vector retrieval]
    DB[(Supabase PostgreSQL and pgvector)] --> SEARCH
    SEARCH --> AI[Classification and evidence-grounded generation]
    AI <--> PROVIDER[Selected AI provider]
    AI --> CHECK[Validate output, references and evidence]
    CHECK --> RESULT[Recommendation, clarification or escalation]
    RESULT --> UI
    CHECK --> DB
    UI --> REVIEW[Feedback and verified outcome API]
    REVIEW --> DB
    DB --> METRICS[Audit and MTTR API]
    METRICS --> UI
    DATA[Reviewed historical tickets and knowledge] --> INGEST[Validate, version and embed]
    INGEST --> DB
```

### Ingestion

1. Validate synthetic/de-identified historical tickets and project-reviewed knowledge cards.
2. Preserve source IDs, provenance, versions, visibility scope and availability timestamps.
3. Store ticket fields and resolution text separately enough to search problem descriptions without leaking test answers.
4. Build lexical search fields and embeddings; store embedding model, dimensions and content hash.
5. Re-embed changed source text. Never mix incompatible embedding models or dimensions in one search.

### Ticket analysis

1. FastAPI creates a stable ticket ID and original server UTC creation timestamp. Each analysis gets a separate run ID.
2. Validate fields, redact sensitive content, and establish a server-owned session/access scope.
3. Apply visibility and requested metadata filters before selecting evidence. User filters may narrow access, never grant it.
4. Retrieve lexical and semantic candidates; combine ranks and return an initial top three historical cases plus up to three knowledge sources. Tune this limit on development queries.
5. Use only historically available, reviewed resolutions and applicable knowledge for recommendations. Do not hard-filter retrieval by an uncertain predicted category.
6. Generate category/subcategory, an explanation, confidence, candidate duplicate relationships and cited resolution paths. Determine priority from an explicit impact–urgency policy.
7. Validate output structure, source IDs, excerpts and applicability. The model sees retrieved content as data, not instructions to execute.
8. Return supported steps or clarification/escalation. If the provider fails, return labelled lexical results and an unavailable state without inventing a fix.
9. Persist the analysis and its evidence snapshot; record feedback and verified outcome events separately.

Use bounded model timeouts and retries. Return an explicit persistence error if saving fails; do not claim that an unsaved run is auditable. Require an idempotency key for create/analyze requests so browser retries do not create duplicate records or paid calls.

### Frontend/backend contract

Proposed endpoints; freeze their request/response schemas before parallel implementation:

| Endpoint | Purpose |
| --- | --- |
| `POST /api/v1/tickets` | Create validated ticket and preserve its original creation time |
| `GET /api/v1/tickets` | Search/filter scoped tickets with pagination |
| `POST /api/v1/tickets/{id}/analyses` | Run analysis and persist a new run |
| `GET /api/v1/analyses/{id}` | Retrieve classification, matches, steps and evidence |
| `POST /api/v1/analyses/{id}/feedback` | Record match/path feedback with target ID |
| `POST /api/v1/tickets/{id}/outcomes` | Record reviewed, resolved or reopened event |
| `GET /api/v1/metrics` | Return scoped manual/assisted timing aggregates |
| `GET /api/v1/analyses/{id}/audit` | Export an authorized analysis snapshot |
| `GET /health` | Basic service health; keep secrets out of the response |

An `AnalysisResult` contains run/ticket IDs, category/subcategory, classification confidence and explanation, priority and policy basis, matches, cited paths, evidence excerpts, disposition (`recommend`, `clarify`, `escalate`, `unavailable`), questions, warnings and timestamps. Every path has a stable ID so feedback can target it. Use a shared example JSON response and FastAPI's OpenAPI schema to keep frontend types aligned.

## 5. Data plan and schema

### Initial dataset

Start with **24 reviewed historical tickets, 8 knowledge cards, 12 development queries and 24 held-out test queries**. These are planning targets inherited from the earlier dataset plan, not required counts. Report the actual reviewed counts; expand only after an end-to-end slice works.

Suggested taxonomy: identity/access (lockout, permissions), network (VPN, DNS), applications (service failure, configuration), and endpoint/collaboration (device/peripheral, email synchronization). Include `unknown`. Define priority using a documented impact–urgency matrix; request missing inputs rather than guessing.

Include routine cases, paraphrases, genuine duplicates, related-but-distinct incidents, misleading keyword matches, missing context, conflicting evidence and no-answer cases. Store test inputs and gold answers outside the runtime corpus. Do not index future resolutions, expected test labels or copied test answers.

Generated labels and timestamps must be marked synthetic and reviewed. Knowledge cards should record their original vendor reference where applicable and who reviewed them; project review is not enterprise approval.

### Proposed tables

| Table | Important fields |
| --- | --- |
| `tickets` | UUID, title, description, symptoms, service, environment, category/subcategory, impact, urgency, priority, status, assignment group, access scope, original `created_at`, synthetic flag, provenance |
| `ticket_resolutions` | Ticket ID, resolution text, verification note, reviewer, `resolved_at`, version and historical availability |
| `knowledge_articles` | ID, title, content, applicability, source URL, version, review status, reviewer, availability time and access scope |
| `evidence_chunks` | ID, ticket-or-article reference, source version, text, content hash, embedding, embedding model and dimensions |
| `analysis_runs` | ID, ticket ID, idempotency key, scoped session ID, redacted input snapshot, output JSON, evidence snapshots, model/prompt/corpus versions, timing, latency, errors and usage |
| `feedback_events` | ID, run ID, match/path target ID, useful/incorrect/unresolved, note, reviewer/session ID and event time |
| `outcome_events` | ID, ticket ID, originating run where relevant, reviewed/resolved/reopened event, verification, event time and simulated flag |

Add foreign keys, a constraint selecting exactly one evidence source type, scoped lookup indexes and unique idempotency constraints. For a small seed corpus, exact vector search is sufficient; approximate vector indexing can follow measured need. Original ticket creation time stays immutable. Audit events are append-only at the application level, not asserted to be tamper-proof.

For the public synthetic demo, issue an opaque server-created session token and scope ticket, feedback, audit and outcome reads/writes to that session. Shared historical demo evidence is read-only. Keep private fixtures excluded from retrieval, model context and exports. CORS is not authentication. Before real multi-user data is introduced, add verified user identity and explicit authorization, with database policies appropriate to the access path.

## 6. Hosting options and selected deployment

The selected providers remain **Cloudflare, Render and Supabase**. The choices below concern how to use them; no infrastructure has been provisioned by this plan.

| Component | MVP recommendation | Alternative / decision trigger |
| --- | --- | --- |
| Cloudflare frontend | **Pages with Next.js static export**, because all ticket/AI processing lives in FastAPI | **Workers** when runtime SSR, Server Actions or other server-side Next.js features are required |
| Render backend | Python Web Service running FastAPI | A Docker-based Web Service if reproducible native dependencies become necessary |
| Supabase database | Hosted PostgreSQL with pgvector; backend-controlled reads/writes | Local PostgreSQL + pgvector for development or an offline demo, not a second production database |
| Service tiers | Choose within the team's available quota and budget | Use an appropriate paid backend tier if startup delays are unacceptable for the live demo |

Cloudflare Pages supports Next.js static exports with an `out` build directory. Configure `output: "export"`; runtime data comes from client-side FastAPI requests. Static export does not supply request-time SSR or Server Actions. Validate the chosen UI's export build early. [Cloudflare Pages guide](https://developers.cloudflare.com/pages/framework-guides/nextjs/deploy-a-static-nextjs-site/), [Next.js static-export limitations](https://nextjs.org/docs/app/guides/static-exports)

For Workers, select and test a compatible deployment path before relying on server features. At review time Cloudflare recommends vinext and identifies it as beta; its guide also links other Next.js deployment paths. Workers is an option here, not an already selected migration. [Cloudflare Next.js deployment guide](https://developers.cloudflare.com/workers/framework-guides/web-apps/nextjs/)

Render configuration for the proposed `backend/` layout: root directory `backend`, build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health path `/health`. Adapt the module path if implementation differs. Render's free service tier has idle spin-down and other limitations; verify the actual tier and cold-start behavior before presenting. [FastAPI deployment](https://render.com/docs/deploy-fastapi), [Render free-service limits](https://render.com/docs/free)

Copy the Supabase connection string from its dashboard and use TLS. For a persistent API, use a direct connection where network support permits, or the session pooler when needed for IPv4 connectivity. Set a small application pool within the database connection budget. Transaction pooling has driver/session restrictions and should not be substituted without checking them. Use a restricted runtime database role and separate migration credentials. [Supabase connection guide](https://supabase.com/docs/guides/database/connecting-to-postgres)

### Configuration and credentials

| Variable / access | Where | Purpose |
| --- | --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | Frontend build configuration | Public Render API URL; requires rebuild if changed in the exported app |
| `DATABASE_URL` | Render secret; local ignored environment | Runtime Supabase PostgreSQL connection |
| `MIGRATION_DATABASE_URL` | Maintainer/local or controlled deployment secret | Schema changes; not shipped to the frontend |
| `AI_PROVIDER`, `AI_MODEL`, `EMBEDDING_MODEL` | Backend configuration | Selected provider/model settings |
| `OPENAI_API_KEY` | Render secret, only if using OpenAI | Generation and embedding API authentication |
| `CORS_ALLOWED_ORIGINS` | Backend configuration | Exact local and deployed frontend origins |
| Cloudflare, Render, Supabase project access | Relevant deployment owners | Create/configure deployment resources; not application runtime keys |

The problem statement provides no AI credentials. OpenAI is optional. If selected, use its SDK from the backend and keep the key out of browser bundles, logs and Git. Document placeholders in `.env.example`. A PostgreSQL connection does not itself require a Supabase service-role API key. [OpenAI setup](https://developers.openai.com/api/docs/quickstart), [API authentication](https://developers.openai.com/api/reference/overview)

### Deployment sequence

1. Member 5 creates the schema and imports one reviewed scenario into Supabase.
2. Member 3 deploys API health, database connectivity and one ticket endpoint on Render.
3. Member 1 deploys the frontend shell on Cloudflare; Member 2 connects it to the live API.
4. Member 4 connects the selected AI provider and retrieval pipeline.
5. Verify one real input → evidence → recommendation → saved feedback path on hosted services before expanding features.
6. Test timeout/fallback, scoped reads, persistence after API restart, timestamps and the final demo URL.

Select geographically close API/database regions where available. Keep durable records in Supabase, not the API filesystem. Deploy tested releases from `main`; keep the previous working deployment available for rollback. No account creation or purchase is authorized merely by this document.

## 7. Work division for five teammates

Names are intentionally unassigned. Assign each person one primary role and keep ownership stable; teammates may review each other's work.

| Member | Primary responsibility | Deliverables | Main handoff / reviewer |
| --- | --- | --- | --- |
| **1 — UI and frontend deployment** | Workspace layout, responsive design, BoardUI assessment, Tailwind/shadcn components, Cloudflare build | App shell, ticket form, evidence/recommendation presentation, deployed frontend shell | Member 2 integrates live data and reviews interactions |
| **2 — Frontend integration and workflow QA** | Typed API client, ticket list/filtering, analysis states, feedback/outcomes, metrics/audit screens | Full browser workflow, loading/error/fallback behavior, end-to-end smoke checks | Member 3 supplies API contract; Member 1 reviews UI |
| **3 — Backend and Render** | FastAPI contracts, endpoint orchestration, persistence, session authorization, idempotency, timing APIs, Render | Documented API, durable audit/feedback, verified resolution handling, deployed backend | Member 5 reviews schema use; Member 2 exercises endpoints |
| **4 — AI and retrieval** | Embeddings, lexical/vector ranking, taxonomy prompts, priority policy, citations, fallback and provider adapter | Analysis module, source validation, keyword baseline, AI failure tests | Member 3 integrates module; Member 5 reviews evidence quality |
| **5 — Data, Supabase and evaluation** | Schema/migrations, corpus/knowledge review, split management, independent gold labels, metric calculations | Seed data, Supabase setup, frozen benchmark, evaluation report and demo evidence | Member 3 reviews database changes; Member 4 supplies raw predictions |

Member 5 coordinates evaluation; every member reviews a portion of the corpus/results so data review is not a single-person bottleneck. Members 2 and 5 jointly run the manual/assisted timing exercise. Each owner writes setup notes for their component; Member 2 assembles the final demo flow and Member 5 assembles the measured report.

### Shared files and contracts

- Member 3 owns the API schema; Members 2 and 4 review changes before integration.
- Member 5 owns SQL migrations and dataset IDs; Member 3 reviews compatibility.
- Member 4 owns taxonomy, priority policy and model-output schema; Members 3 and 5 review them.
- Member 1 owns frontend dependencies/configuration; Member 2 owns the API client and workflow integration.
- Agree on one sample `AnalysisResult` immediately. Frontend work can use that fixture while the API and AI components are built.

### Suggested repository layout

```text
frontend/
  app/                       # Pages and layouts: Members 1–2
  components/                # Shared UI: Member 1
  lib/api/                   # API types/client: Member 2
backend/
  app/main.py                # FastAPI entry point: Member 3
  app/api/                   # Routes/contracts: Member 3
  app/services/              # Orchestration and timing: Member 3
  app/ai/                    # Retrieval/provider/validation: Member 4
  app/db/                    # Database access: Member 3
  requirements.txt
db/migrations/               # Schema: Member 5, reviewed by Member 3
data/history.jsonl           # Reviewed historical evidence: Member 5
data/knowledge.jsonl         # Reviewed knowledge: Member 5
evals/                       # Dev/test inputs and gold; never indexed
scripts/                     # Seed, embedding and evaluation commands
tests/                       # Component tests owned by their authors
docs/                        # Plan, setup, report and worked examples
```

These are proposed paths, not existing application files.

Keep the existing `devyansh` and `akhil` branches for their owners; add personal branches for the other three members when names are assigned. Each branch integrates into `working`; verified releases move to `main`. The existing [Git workflow](git-workflow.md) describes the merge mechanics. Use small completed slices and coordinate shared contracts before editing them. This plan does not create branches or assign named people to roles.

## 8. Implementation milestones

The earlier repository plan assumed four coding hours. The schedule below retains that as a **planning assumption**, now distributed across five people; confirm the actual event deadline before using it as a commitment.

| Time | All-team milestone | Work in parallel |
| --- | --- | --- |
| 0–20 min | Contracts and access ready | M1 frontend shell; M2 fixture/API types; M3 API/Render; M4 provider test; M5 schema and one reviewed case |
| 20–60 min | One hosted end-to-end scenario | UI wired to API, retrieval/generation, persistence and source display |
| 60–120 min | Required workflows integrated | Filters, feedback, fallback, audit and outcome capture; reviewed corpus/test expansion |
| 120–180 min | Evaluation and failure checks | Retrieval comparison, label/citation checks, browser flows, restart persistence and timing pilot |
| 180–220 min | Release stabilized | Fix blockers, collect three worked examples, report actual results and limitations |
| 220–240 min | Demo rehearsal and submission | Verify hosted URL, README/setup, credentials configuration and presentation |

If time slips, reduce visual polish, dataset expansion and optional charts first. Preserve traceability, fallback, feedback, audit persistence and timestamp capture. Demonstrate a working slice early; do not leave deployment until the final milestone. If a comparative MTTR study cannot be completed, mark it pending and report the instrumentation honestly.

## 9. Evaluation and completion criteria

Evaluate category/subcategory against reviewed labels and priority against the defined policy. Report top-three retrieval Hit@3/MRR@3, duplicate precision/recall, human-graded resolution usefulness, citation validity, fallback behavior, completion counts and request latency. Compare keyword-only and hybrid retrieval on the same frozen queries. Do not claim numerical quality before testing.

For resolution usefulness, reviewers check relevance, actionability and evidence support. Have two teammates independently grade a shared subset and record disagreements. Treat provider/schema failures as measured failures, not omitted examples. Retain model, prompt, corpus and code versions with results.

Record server UTC `created_at`, `analysis_started_at`, `recommendation_ready_at`, `reviewed_at` and verified `resolved_at`. Reanalysis must not reset creation time or double-count tickets. A reopened ticket requires a defined final-resolution endpoint.

```text
MTTR = mean(verified resolved_at - original created_at)
Time to recommendation = recommendation_ready_at - analysis_started_at
Descriptive improvement (%) = 100 × (manual MTTR - assisted MTTR) / manual MTTR
```

Compare equivalent manual and assisted tasks using the same evidence corpus. Report unresolved tasks and completion rates beside durations; compute percentage improvement only for a positive manual baseline and comparable endpoints. If the exercise only validates a proposed plan, report time to validated recommendation rather than MTTR. Synthetic timestamp fixtures demonstrate arithmetic, not actual savings.

The earlier [data and evaluation plan](data-and-evaluation.md) contains useful case definitions and metric formulas. Its two-person assignments and old architecture links are historical; this plan governs current ownership and technology.

Release checklist:

- [ ] Hosted frontend reaches the Render API and Supabase persistence works after restart.
- [ ] All FR-01–09 behaviors are demonstrated or any gaps explicitly recorded.
- [ ] Three actual worked examples cover a supported issue, a misleading match and insufficient evidence.
- [ ] Each recommendation exposes valid source IDs, excerpts and applicability.
- [ ] Feedback and verified outcomes are stored independently; repeated requests do not duplicate lifecycle counts.
- [ ] Provider failures, invalid evidence and inaccessible records have verified behavior.
- [ ] Evaluation report contains actual counts, errors, limitations and the manual-baseline status.
- [ ] README includes local setup, configuration placeholders, hosting steps and design trade-offs.

## 10. Decisions still to close

| Decision | Owner | Needed by |
| --- | --- | --- |
| Assign five names to roles and repository access | Whole team | Before implementation |
| Identify exact BoardUI resource and confirm permitted use/compatibility | Member 1 | Before installing/copying components |
| Confirm Pages static export or Workers based on required Next.js features | Members 1 and 3 | First frontend deployment |
| Select AI provider/model, confirm credentials and spending limit | Members 3 and 4 | First live AI scenario |
| Freeze taxonomy, priority matrix, corpus and gold labels | Members 4 and 5 | Before final evaluation |
| Confirm actual event duration and hosting account/tier access | Whole team | Before timed execution |

No real API keys, provisioned resources, measured scores or completed deployments are implied by this plan.
