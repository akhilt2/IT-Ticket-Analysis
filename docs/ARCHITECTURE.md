# System Architecture: Intelligent IT Ticket Analysis and Resolution Assistant

**Updated:** 10 December 2026. **Team:** five members. **Status:** proposed implementation contract; no deployment, performance result or provider access is implied.

Adapted from the supplied `ARCHITECTURE.md` and the HCLTech problem statement to the agreed Next.js / FastAPI / Supabase stack. The [project plan](project-plan.md) remains the delivery overview; this document is the detailed architecture reference. Member numbers below match that plan. Names are not assigned yet.

## 1. Design goals and changes from the supplied architecture

Build an analyst workbench that classifies tickets, retrieves similar incidents, and proposes supported resolution paths. An analyst reviews the evidence, supplies feedback and records a verified outcome. Automatic closure, privileged remediation and production ITSM changes are outside the minimum scope.

| Goal | Design response |
| --- | --- |
| Evidence-backed recommendations | Use reviewed historical resolutions or applicable knowledge articles; preserve IDs, versions, excerpts and explanations. Tickets without resolutions support classification/retrieval, not invented fixes. |
| Honest uncertainty | Separate classification confidence, retrieval scores and evidence sufficiency. These signals are not assumed independent or calibrated. |
| Human control | Show clarification/escalation states and require analyst judgment. A useful-feedback click does not resolve a ticket. |
| Persistent audit | Store analysis, evidence, feedback and lifecycle events in Supabase rather than API-local files. |
| Measurable quality | Evaluate each stage, record failures and compare manual and assisted handling using the same endpoint definition. |
| Practical parallel work | Freeze shared interfaces and give all five members distinct implementation ownership. |

| Supplied design | Adapted decision |
| --- | --- |
| Streamlit interface | Next.js + TypeScript + Tailwind CSS + shadcn/ui; BoardUI as the selected UI resource |
| Embedded ChromaDB and SQLite | Supabase PostgreSQL + pgvector, including durable audit and feedback |
| Three teammates A/B/C | Five roles with separate UI, integration, API, AI and data/evaluation ownership |
| Mandatory Groq → Gemini chain | Provider adapter; OpenAI, Groq and Gemini are options until credentials, model and budget are selected |
| Guaranteed free operation and sub-four-second responses | Account-dependent costs/limits and measured latency; no unsupported guarantees |
| Similarity threshold establishes a duplicate | Similarity identifies candidates; same-incident context and analyst confirmation determine duplicates |
| Weighted confidence presented as certainty | Clearly labelled scores plus explicit evidence gates |
| Audit without a complete resolution lifecycle | Stable ticket IDs, separate analysis IDs, outcome events and FR-09 MTTR comparison |

## 2. Technology stack and product design

| Layer | Technology | Purpose |
| --- | --- | --- |
| Web application | Next.js, React, TypeScript | Ticket workspace, navigation and typed API integration |
| Styling and components | Tailwind CSS, shadcn/ui, BoardUI | Forms, tables, evidence cards, status indicators and responsive layout |
| API | Python, FastAPI, Pydantic, Uvicorn | HTTP contracts, validation, pipeline orchestration and serving |
| Database | Supabase PostgreSQL | Tickets, KB, analysis snapshots, feedback, outcomes and metrics |
| Retrieval | pgvector + PostgreSQL full-text search and exact-code matching | Semantic and lexical retrieval with consistent metadata/access filters |
| Database client | psycopg with a bounded connection pool | Parameterized SQL; versioned SQL migrations owned by the data lead |
| AI | Hosted provider adapter; exact provider/model pending | Taxonomy-constrained classification and evidence-grounded generation |
| Embeddings | Dedicated embedding adapter; OpenAI embeddings are one candidate | Corpus/query vectors with a fixed model and dimension |
| Evaluation | Python scripts, pytest, frontend type/build checks, browser workflow checks | Requirement validation and reproducible reports |
| Hosting | Cloudflare frontend, Render backend, Supabase database | Three agreed deployment services |

BoardUI's exact URL/package and permitted usage remain to be confirmed by Member 1 before importing components. Do not guess a package from the name. Supabase supports pgvector for vector storage and similarity search. [Supabase pgvector documentation](https://supabase.com/docs/guides/database/extensions/pgvector)

### Analyst experience

Use a compact sidebar with Tickets, Analyze, Metrics and Audit views. The analysis view has the submitted ticket on the left and classification, similar cases, resolution paths and evidence on the right. On smaller screens, stack these panels in that order.

| View | Required content and interactions |
| --- | --- |
| Ticket form | Title, description, application, environment, impact and urgency; synthetic example picker; validation |
| Ticket list | Search, pagination and available category/date/status/group/environment filters |
| Analysis | Category/subcategory, priority basis, confidence label, ranked matches, conditional steps, source excerpts and questions |
| Feedback and outcome | Useful/incorrect/unresolved per match or path; separate reviewed/resolved/reopened action with verification note |
| Metrics | Manual/assisted cohorts, completion counts, MTTR and recommendation latency |
| Audit | Authorized analysis history, source versions, reviewer decisions and export |

Handle loading, empty, invalid input, no evidence, provider failure and persistence failure explicitly. Use labelled controls, visible focus, keyboard access and text alongside status colors. For static hosting, use fixed routes such as `/analysis?ticketId=...` instead of requiring a new server-rendered route per ticket.

## 3. High-level architecture

```mermaid
flowchart TD
    ANALYST[Support analyst] --> UI[Next.js on Cloudflare]
    UI --> API[FastAPI on Render]
    API --> INPUT[Validate, redact and establish access scope]
    INPUT --> RETRIEVE[Hybrid retrieval and optional baseline]
    DB[(Supabase PostgreSQL + pgvector)] --> RETRIEVE
    RETRIEVE --> MODEL[Provider adapter: classify and synthesize]
    MODEL <--> LLM[Selected hosted AI provider]
    MODEL --> CHECK[Validate references, applicability and priority]
    CHECK --> GATE[Recommend, clarify, escalate or unavailable]
    GATE --> API
    API --> UI
    API --> DB
    UI --> EVENTS[Feedback and outcome endpoints]
    EVENTS --> DB
    DB --> REPORT[Audit and MTTR endpoints]
    REPORT --> UI
    SEED[Reviewed tickets and KB] --> INGEST[Normalize, redact, version and embed]
    INGEST --> DB
```

**Runtime:** one web frontend and one Python API service. Durable storage lives in Supabase. The browser calls FastAPI; only the backend accesses the AI provider and privileged database connection. No local ChromaDB, SQLite audit store, GPU or agent orchestration service is required.

## 4. Components and request sequence

| Component | Proposed path | Owner | Contract |
| --- | --- | --- | --- |
| Dataset adapter and ingestion | `scripts/seed.py`, `scripts/build_embeddings.py` | M5, with M4 | CSV/JSONL → validated, versioned sources and embeddings |
| Redaction and access scope | `backend/app/services/access.py`, `redact.py` | M3 | Input/session → sanitized ticket and server-owned scope |
| Baseline classifier | `backend/app/ai/baseline.py` | M4 | Ticket → label, explanation and labelled score or unknown |
| Hybrid retriever | `backend/app/ai/retriever.py` | M4 | Ticket + filters + scope → ranked evidence |
| Provider and generation | `backend/app/ai/provider.py`, `reasoner.py` | M4 | Ticket + permitted evidence → validated model-output shape |
| Evidence and confidence checks | `backend/app/ai/validator.py`, `confidence.py` | M4 | Candidate output + evidence → disposition and reasons |
| Pipeline and API | `backend/app/services/pipeline.py`, `backend/app/api/` | M3 | HTTP request → stored analysis result |
| Storage and timing | `backend/app/db/`, `backend/app/services/metrics.py` | M3 | Scoped records/events → durable writes and aggregates |
| Schema and migrations | `db/migrations/` | M5 | Versioned PostgreSQL schema, constraints and seed records |
| Frontend layout/components | `frontend/app/`, `frontend/components/` | M1 | API-compatible fixture → analyst interface |
| Frontend integration | `frontend/lib/api/`, feature views | M2 | Typed API responses → working browser workflow |
| Evaluation | `evals/`, `scripts/evaluate.py` | M5 | Frozen cases + actual predictions → report and examples |

### Analysis sequence

1. `POST /api/v1/tickets` validates input, redacts it and creates an immutable ticket ID and server UTC creation timestamp. An imported historical creation time has explicit provenance.
2. `POST /api/v1/tickets/{id}/analyses` verifies session ownership and accepts an idempotency key. Reanalysis gets a new run ID without resetting ticket creation.
3. Establish permitted evidence, apply user filters and retrieve lexical/vector candidates. Classification hints must not hard-exclude evidence for other categories.
4. Retrieve historical problem fields for similarity; use only reviewed, already available historical resolutions or applicable KB text to support fixes.
5. Call the selected model with the ticket, taxonomy and evidence. Parse the result using Pydantic; allow at most one repair attempt within a common request deadline.
6. Validate references, excerpts, applicability and required facts. Compute priority from policy. Return supported paths or clarification/escalation with reasons.
7. Persist the sanitized input, model result, evidence snapshots, versions, timing and errors. Report a storage failure explicitly rather than claiming a successful audit write.
8. Return the result. Feedback and verified outcome events are separate subsequent requests.

Start with a configurable 15-second analysis deadline as an engineering target, not a measured SLA. Record latency per stage and separate cold starts from warm requests. Bound retries across providers so failover cannot multiply the deadline indefinitely.

## 5. Data model and API contracts

### Dataset and taxonomy

Start with the existing planning targets: **24 reviewed historical tickets, 8 KB cards, 12 development queries and 24 locked test queries**. These are proposed counts, not hackathon requirements. Reduce to a smaller reviewed set if needed; report actual counts. The initial public demo uses synthetic records.

The dataset adapter maps supplied columns to the canonical schema; missing values remain null. Preserve `synthetic_fields`, source provenance, generation/template family, reviewer and version. Do not manufacture resolution labels for an imported classification-only dataset. KB cards contain symptoms, applicability, diagnostic checks, supported steps, verification and escalation criteria. Mark project review accurately; it is not enterprise approval.

Use four initial categories: Identity/access, Network, Applications, and Endpoint/collaboration, with two subcategories each and an `unknown` option. Map any supplied labels explicitly into a versioned taxonomy. Freeze the taxonomy before final testing; never learn labels from held-out answers.

### Persistent entities

| Entity/table | Core fields |
| --- | --- |
| `tickets` | ID, title, description, symptoms, application, environment, assignment group, category/subcategory, impact, urgency, priority, lifecycle status, handling mode (manual/assisted), original creation time, visibility/session scope, provenance, synthetic fields |
| `ticket_resolutions` | ID, ticket ID, reviewed resolution text, version, verification note, reviewer, resolved/available timestamps |
| `knowledge_articles` | ID, version, title, content, symptoms, applicability, source URL, review status/reviewer/time, available timestamp, visibility |
| `evidence_chunks` | ID, exactly one ticket/article reference, optional reviewed resolution reference for ticket evidence, source version, redacted text, search text, embedding, model, dimension, content hash |
| `analysis_runs` | Run ID, ticket ID, session scope, idempotency key/request hash, input/output/evidence snapshots, disposition, provider/model/prompt/corpus versions, timestamps, latency, errors, cache/degraded flags |
| `feedback_events` | ID, run ID, target type and stable target ID, useful/incorrect/unresolved, corrected label if supplied, note, actor/session, event time |
| `outcome_events` | ID, ticket ID, optional run ID, reviewed/resolved/reopened, verification note, event time, simulated flag |
| `kb_gaps` (optional) | ID, run ID, missing topic, reviewer status, time; can initially be derived from escalation records |

Enforce foreign keys, valid event order and scoped unique idempotency constraints. Preserve an immutable input/output snapshot for every run. Feedback changes do not overwrite the original recommendation. Audit records are append-only at the application level, not tamper-proof against database administrators.

### Public API

| Method and route | Purpose |
| --- | --- |
| `POST /api/v1/tickets` | Create a sanitized ticket |
| `GET /api/v1/tickets` | Scoped list/search with filters and pagination |
| `POST /api/v1/tickets/{id}/analyses` | Analyze an existing ticket |
| `GET /api/v1/analyses/{id}` | Fetch a stored result |
| `GET /api/v1/search` | Manual keyword search over the same permitted corpus; no AI recommendation |
| `POST /api/v1/analyses/{id}/feedback` | Record feedback on a match or path |
| `POST /api/v1/tickets/{id}/outcomes` | Record reviewed/resolved/reopened events |
| `GET /api/v1/metrics` | Scoped manual/assisted aggregate metrics |
| `GET /api/v1/analyses/{id}/audit` | Authorized JSON/CSV audit export |
| `GET /health` | Basic health without sensitive configuration |

`TicketCreate` contains title, description, application/environment, impact/urgency and any optional metadata. `AnalysisRequest` contains filters; the ticket is identified by the route. IDs, access scope and timestamps are server-controlled. Dates are timezone-aware UTC. Filter dates have documented inclusive/exclusive boundaries.

`AnalysisResult` contains:

```text
analysis_id, ticket_id
disposition: recommend | clarify | escalate | unavailable
classification: category, subcategory, confidence, confidence_kind, rationale
priority: P1 | P2 | P3 | P4 | null; priority_basis, policy_version
similar_tickets[]: source_id, version, rank, score_breakdown, relation, snippet
kb_matches[]: source_id, version, rank, snippet
resolution_paths[]: path_id, title, conditions, steps[], verification
  each step: step_id, text, evidence[]
  each evidence: source_id, source_version, excerpt, applicability_reason
evidence_strength: supported | limited | insufficient
questions[], warnings[], redaction_types[], dropped_claims
provider, model, cache_hit, degraded_mode, timings_ms, timestamps
```

Use nullable classification confidence when the baseline has no defensible score. Retrieval rank/score is not a correctness probability. A relation is `related` or `possible_duplicate`; confirmation is a reviewer event. Feedback references stable source/path IDs. Freeze one example result and the OpenAPI contract before M2 connects the interface.

## 6. Classification, priority and evidence gates

Use an LLM constrained to the taxonomy for initial classification. Keep a simple rule/keyword baseline for comparison and outage handling. The supplied TF-IDF + logistic-regression option is appropriate only after enough reviewed training examples exist per class; fit it exclusively on training data and report its actual quality. Its `predict_proba` output is not automatically calibrated.

Proposed priority policy, subject to replacement by an organizer-supplied policy:

| Impact / urgency | High | Medium | Low |
| --- | --- | --- | --- |
| High | P1 | P2 | P3 |
| Medium | P2 | P3 | P4 |
| Low | P3 | P4 | P4 |

Impact measures business/user scope; urgency measures how quickly harm grows. Missing required facts produce null priority and a question. Critical outage/security indicators trigger visible human triage; keyword presence alone does not prove severity. The model cannot override the policy silently.

Do not reuse the supplied weighted confidence formula as a success probability. LLM scores, retrieval scores and baseline agreement can be correlated and on different scales. Show the model's uncalibrated classification score, any baseline disagreement and separately computed evidence strength.

| Condition | Required result |
| --- | --- |
| No applicable resolution evidence | Clarify/escalate, even if classification confidence is high |
| Missing facts required by a source | Ask targeted questions; withhold the affected resolution path |
| Contradictory or obsolete sources | Show the conflict and escalate/clarify |
| Invalid IDs, invented excerpts or malformed output | Repair once within deadline, then return evidence-only fallback or escalation |
| Weak classification or baseline disagreement | Flag the label for review; do not hide otherwise valid evidence |
| Supported paths with sufficient context | Present steps for analyst review; never execute them |

Validate each actionable step's citations, not just one citation somewhere in the path. Exact source IDs and matching quotes establish reference integrity, not logical correctness. Metadata checks and human grading must also assess whether the evidence supports the proposed step. Any numeric review cutoff is a development-tuned heuristic with its version recorded.

## 7. Hybrid retrieval and duplicate detection

Store both historical ticket and KB evidence in Supabase with separate source types. Search problem descriptions/symptoms for related cases; attach reviewed resolution content only when it is eligible evidence. Apply visibility, source availability and user filters to both lexical and semantic candidates before fusion.

1. Retrieve candidates using PostgreSQL full-text search plus exact error-code matching.
2. Retrieve candidates using pgvector distance with the same filters.
3. Combine rankings with reciprocal rank fusion, initially `sum(1 / (60 + rank))`; preserve component ranks and scores. RRF scores are not probabilities and need not span 0–1.
4. Deduplicate by source/version and return an initial top three historical tickets plus up to three KB articles. Tune candidate limits on the development set.
5. Check service, environment, version and incident context before reusing a source's resolution.

For a small seed corpus, use exact vector search before adding approximate indexes. Precompute embeddings at ingestion. Store model, dimensions and content hash; queries must use the same embedding space. A local sentence-transformer is an optional alternative only after testing Render memory, startup and model-download requirements. Do not silently use lexical similarity as if it were semantic search when embeddings fail.

High cosine similarity identifies a potential duplicate, not proof of the same incident. Evaluate duplicate decisions using independently reviewed incident relationships, service/time context and analyst confirmation. Same-category or same-subcategory membership alone is not a relevance label.

## 8. AI provider, credentials and fallback

No AI provider has been finalized. Keep the supplied provider abstraction, but select one working primary provider before adding failover. Generation and embeddings are separate choices; a compatible chat API does not establish embedding support or identical structured-output behavior.

| Option | Setup | Decision |
| --- | --- | --- |
| OpenAI | Backend API key and selected generation model; embeddings can use a separately configured embedding model | Candidate from the project discussion |
| Groq | Groq key and an available model through its documented API/compatibility interface | Alternative from the supplied architecture |
| Gemini | Gemini key and an available model through its native or compatibility interface | Alternative or explicitly configured fallback |
| No generation API | Keyword/baseline classification and applicable reviewed evidence | Degraded demonstration mode; not equivalent to measured full AI performance |

OpenAI documents server-side key setup; Groq and Gemini document OpenAI-compatible interfaces with provider-specific behavior. Using the OpenAI SDK against another provider does not require an OpenAI key. [OpenAI setup](https://developers.openai.com/api/docs/quickstart), [Groq compatibility](https://console.groq.com/docs/openai), [Gemini compatibility](https://aistudio.google.com/docs/openai)

Select models using actual account access, output validation, budget and a smoke test. Do not carry over old model IDs, prices or latency assertions as verified facts. Limits are account/project/model dependent; extra keys do not guarantee independent quotas. Respect provider limits with bounded concurrency and backoff. [Groq limits](https://console.groq.com/docs/rate-limits), [Gemini limits](https://aistudio.google.com/docs/rate-limits)

| Failure | Behavior |
| --- | --- |
| Invalid model output | Pydantic validation and at most one repair attempt inside the deadline |
| Rate limit/timeout | Optional approved provider failover inside the same deadline; otherwise show unavailable/degraded state |
| Embedding service unavailable | Explicitly labelled lexical-only retrieval |
| No relevant evidence | Clarification/escalation; do not attach the top unrelated KB article as a fix |
| All generation providers unavailable | Baseline or unknown classification, permitted evidence excerpts, analyst review required |
| Supabase unavailable | Explicit persistence/search failure; never imply a successful saved analysis |

An optional response cache belongs in durable storage and uses sanitized input, access scope, provider/model, prompt/schema version, filters and evidence IDs/versions in its key. Recheck source eligibility on cache hits and invalidate changed sources. Record cache hits separately in latency results. A saved demo replay must be labelled; it does not prove live provider availability. A local disk cache cannot make the Cloudflare–Render–Supabase application work offline.

## 9. Hosting options and configuration

The selected hosts remain **Cloudflare, Render and Supabase**. These deployment variants stay within that choice.

| Service | Recommended MVP path | Alternative and trigger |
| --- | --- | --- |
| Frontend | Cloudflare Pages, Next.js static export, API calls from client components | Cloudflare Workers if runtime SSR, Server Actions or other request-time Next.js features are needed |
| Backend | Render Python Web Service | Render Docker Web Service if native dependencies require it |
| Database | Supabase hosted PostgreSQL + pgvector | Local PostgreSQL + pgvector for development, not the hosted production store |
| Plan/tier | Fit actual account quota and demo needs | Choose a suitable paid tier if startup/usage constraints justify it; costs are not assumed zero |

**Pages:** configure Next.js `output: "export"`, build the frontend and publish `out`. Static export has no request-time SSR or Server Actions. Use fixed pages that fetch ticket data from FastAPI. [Cloudflare static Next.js guide](https://developers.cloudflare.com/pages/framework-guides/nextjs/deploy-a-static-nextjs-site/), [Next.js export limitations](https://nextjs.org/docs/app/guides/static-exports)

**Workers:** select a compatible deployment path and test the required Next.js features before relying on them. Cloudflare's current guide recommends vinext and labels it beta; it also links other Next.js deployment paths. This is an option to assess, not an automatic framework migration. [Cloudflare Next.js guide](https://developers.cloudflare.com/workers/framework-guides/web-apps/nextjs/)

**Render:** proposed root `backend`, build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health path `/health`. Confirm cold-start behavior on the selected tier; free services have idle spin-down limitations. [Render FastAPI deployment](https://render.com/docs/deploy-fastapi), [Free-service limits](https://render.com/docs/free)

**Supabase:** enable pgvector, apply versioned migrations and seed reviewed evidence. Use a TLS database connection and a restricted runtime role. For persistent FastAPI, use direct connectivity where supported or the session pooler where IPv4 connectivity requires it. Transaction pooling has additional driver/session restrictions. Keep migration credentials separate and cap the API pool within the connection budget. [Supabase connection guide](https://supabase.com/docs/guides/database/connecting-to-postgres)

| Configuration | Location | Notes |
| --- | --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | Cloudflare frontend build | Public Render URL; never a secret |
| `DATABASE_URL` | Render secret / ignored local environment | Restricted Supabase runtime connection |
| `MIGRATION_DATABASE_URL` | Controlled migration environment | Schema changes; not browser-accessible |
| `AI_PROVIDER`, `AI_MODEL`, `EMBEDDING_PROVIDER`, `EMBEDDING_MODEL` | Backend configuration | Versions recorded with each run |
| `OPENAI_API_KEY`, `GROQ_API_KEY`, `GEMINI_API_KEY` | Render secrets, only for selected providers | No requirement to obtain all three |
| `CORS_ALLOWED_ORIGINS` | Backend configuration | Explicit local and deployed frontend origins |
| Session signing/server secret | Render secret | If signed demo-session tokens are used |

Commit placeholders only in `.env.example`. A PostgreSQL connection does not itself require a Supabase service-role API key. No cloud resource creation or purchase is performed by this document.

Deploy the database, a minimal API and frontend shell early. Prove a hosted input → retrieval → recommendation → feedback persistence flow before expanding. Keep durable records off Render's local filesystem, choose nearby API/database regions where available, and deploy verified releases from `main`.

## 10. Sensitive data and access boundaries

Use synthetic data for the initial public demo. Redact sensitive patterns before ingestion, model calls, persistence and export; preserve useful error codes and record redaction types, not original secrets. Regex redaction is incomplete protection and does not authorize use of real private ticket data.

Issue server-owned opaque/signed demo-session tokens. Scope new tickets, analysis, feedback, outcomes and audit reads/writes to that session; shared demo history is read-only. A client-supplied role/group header cannot grant access. Apply source permissions before model context construction, display, cache reuse and export. CORS is not authorization. Real enterprise data requires verified identity and an appropriate authorization model.

Treat all ticket/KB text as untrusted data. Prompt delimiters and citation validation reduce risk but do not prove immunity to prompt injection. Keep the model without remediation tools, validate outputs and test malicious text cases. Do not include secrets in prompts or public logs. Limit input sizes and public analysis request rates to bound resource use.

## 11. Evaluation and MTTR

Freeze reviewed gold labels and evidence relationships before final testing. Training/development/test queries are separate from the runtime evidence corpus. Keep generated-template variants together and exclude query gold answers and future resolutions from retrieval. Record actual dataset counts, code/prompt/model/corpus versions, failures and reruns.

| Dimension | Measurement |
| --- | --- |
| Classification | Category/subcategory accuracy, macro-F1 and confusion matrix; compare the same cases with the baseline |
| Priority | Policy truth-table checks, missing-input handling and critical-case downgrades |
| Retrieval | Hit@3 and MRR@3 against reviewed relevant sources; keyword-only versus hybrid on the same cases |
| Duplicates | Precision/recall using same-incident gold, separate from related recurring issues |
| Usefulness | Human review of relevance, actionability and support; report answerable cases withheld as well as incorrect outputs |
| Traceability | Valid IDs/excerpts per citation plus semantic support review |
| Fallback/access | No-answer, contradiction, wrong environment, inaccessible source, malicious text and provider-error cases |
| Operations | Warm/cold latency, errors, cache hits, usage and durable writes after restart |
| Confidence | Exploratory confidence-bin results and disagreement cases; no calibration claim from a tiny sample |

Same-subcategory retrieval is not a substitute for relevance judgments. Use Recall@k only if the relevant-source set is sufficiently labelled; otherwise report Hit@k. Have two team members independently grade a shared subset and record disagreements. Report the actual model used for each result rather than presenting a cheaper evaluation model's results as the deployed model's quality.

### FR-09 lifecycle and baseline

Capture server UTC `created_at`, `analysis_started_at`, `recommendation_ready_at`, `reviewed_at` and verified `resolved_at`, plus handling mode and evaluation cohort/task ID. Manual mode provides the same evidence corpus and keyword search without generated recommendations; its recommendation timestamp is null. Preserve original ticket creation time across reanalysis, count each lifecycle once, and use a documented final verified resolution rule for reopened tickets.

```text
MTTR = mean(verified resolved_at - original created_at)
Recommendation latency = recommendation_ready_at - analysis_started_at
Improvement (%) = 100 * (manual MTTR - assisted MTTR) / manual MTTR
```

Compute improvement only with a positive manual baseline and comparable endpoints/cohorts. Report unresolved cases, timeouts and completion rates beside durations. Counterbalance manual/assisted tasks using matched variants and avoid having a participant repeat the exact case. If only a resolution plan is approved, measure time to validated recommendation and leave `resolved_at` unset. Label simulated incident outcomes and fixture timestamps. Neither faster model responses nor fabricated historical dates prove reduced MTTR.

Submit a working prototype, measured evaluation report, at least three actual worked examples, and setup/architecture documentation. Demo examples should cover a supported issue, a misleading similar ticket and insufficient evidence.

## 12. Work division for five teammates

Names remain open; M1–M5 match the [project plan](project-plan.md). Each member owns tests and setup notes for their component.

| Member | Main responsibilities | Deliverables and completion check |
| --- | --- | --- |
| **M1 — UI/design and Cloudflare** | BoardUI assessment; Next.js shell; Tailwind/shadcn components; forms, evidence layout and responsive behavior; frontend deployment | Deployed UI shell that renders the shared fixture and exposes loading/error/empty states |
| **M2 — Frontend integration and workflow QA** | Typed API client; ticket list/filters; result rendering; feedback/outcomes; metrics/audit screens; browser checks | Hosted full workflow works against M3's API, including failed requests and saved feedback |
| **M3 — Backend/API and Render** | FastAPI schemas/routes; session scope/redaction; idempotency; orchestration; DB access; audit, outcome and timing APIs; deployment | API persists a complete lifecycle, enforces scope and survives retries/restarts without duplicate records |
| **M4 — AI and retrieval** | Baseline; embeddings; hybrid ranking; provider adapter/prompts; evidence validation; confidence/fallback; priority policy | Tested analysis module returns supported paths or explicit fallback with traceable source versions |
| **M5 — Data, Supabase and evaluation** | SQL migrations; reviewed corpus/KB; ingestion with M4; held-out gold; evaluation harness/report; worked-example evidence | Versioned dataset and schema, reproducible metrics and three captured examples with limitations |

**Handoffs:** M3 supplies the API contract to M2; M1 supplies components to M2; M5 supplies source schemas/fixtures to M4; M4 supplies `analyze(ticket, filters, scope) -> AnalysisResult` to M3. M3 and M5 agree on database writes before either implements persistence. M4 defines output schemas with M3, and M2 reviews frontend usability of those schemas.

M5 coordinates evaluation but all members review assigned data/results. M2 and M5 coordinate the timing exercise. M1 owns frontend dependency changes, M3 owns API contracts, M4 owns taxonomy/model policy, and M5 owns migrations; affected owners review shared changes. This avoids making one person responsible for UI, API, deployment and audit as in the supplied three-person split.

### Proposed repository structure

```text
frontend/app/                 # M1 shell, M2 connected views
frontend/components/          # M1
frontend/lib/api/             # M2
backend/app/main.py           # M3
backend/app/api/              # M3 contracts/routes
backend/app/services/         # M3 orchestration, scope, timing
backend/app/db/               # M3 runtime queries
backend/app/ai/               # M4 retrieval, provider, validation
backend/requirements.txt      # M3 maintains; contributors coordinate
db/migrations/               # M5, reviewed by M3
data/history.jsonl           # M5; reviewed synthetic evidence
data/knowledge.jsonl         # M5; reviewed KB
evals/dev.jsonl              # M5; never indexed
evals/test.jsonl             # M5; locked, never indexed
scripts/                    # M4 embedding logic, M5 ingestion/evaluation
tests/                      # Each component owner
docs/ARCHITECTURE.md         # This contract
docs/evaluation-report.md   # M5, populated after execution
docs/examples.md            # M2 + M5, actual system outputs
```

These are planned paths, not implemented files. Retain `devyansh` and `akhil` for their existing owners; choose personal branches for the other three members after assigning names. Integrate through `working` and promote verified releases to `main`, following the existing [Git workflow](git-workflow.md). Do not adopt the supplied file's direct-to-main contract commits or its three-member branch allocation.

## 13. Milestones and requirement ownership

The repository's earlier four-hour coding window is retained only as a planning assumption; the supplied five-hour checkpoints are not an agreed deadline.

| Window | Joint exit criterion |
| --- | --- |
| 0–20 minutes | Names/owners, schema fixture, taxonomy, deployment access and provider choice agreed |
| 20–60 minutes | One hosted ticket reaches retrieval/generation and persists an analysis and feedback |
| 60–120 minutes | Filters, evidence, fallback, audit and outcome flow integrated; reviewed dataset expanded |
| 120–180 minutes | Frozen evaluation, failure checks, browser checks and persistence verification executed |
| 180–220 minutes | Blockers fixed; actual report and three worked examples prepared |
| 220–240 minutes | Hosted rehearsal, README/setup and submission complete |

If time is shorter, reduce visual polish, corpus expansion and optional charts first. Preserve evidence, fallback, feedback, audit and lifecycle timing. Report incomplete comparative evaluation honestly.

| Requirement | Primary owner | Supporting owners |
| --- | --- | --- |
| FR-01 classification | M4 | M5 labels/evaluation; M2 display |
| FR-02 similarity/duplicates | M4 | M5 relationships; M2 results |
| FR-03 resolution | M4 | M5 reviewed KB; M1–M2 presentation |
| FR-04 evidence | M4 | M3 snapshots; M2 source view |
| FR-05 confidence/fallback | M4 | M3 errors; M2 UI; M5 challenge cases |
| FR-06 feedback | M3 | M2 workflow; M5 schema |
| FR-07 filtering | M3 | M4 retrieval; M2 controls |
| FR-08 audit | M3 | M5 schema; M2 export |
| FR-09 MTTR | M3 instrumentation | M5 method/report; M2 dashboard/pilot |

## 14. Decisions and completion checklist

Before implementation: assign member names; identify BoardUI; confirm Pages export versus Workers; select generation and embedding providers/models; verify accounts and budget; agree taxonomy/priority policy and the event deadline. No API key is included in the problem statement or this plan.

- [ ] Freeze a representative API result, source schema and policy version with the affected owners.
- [ ] Deploy Cloudflare → Render → Supabase connectivity and one real scenario early.
- [ ] Keep all provider/database secrets server-side; verify session-scoped access and exports.
- [ ] Demonstrate classification, similar cases, cited recommendations and explicit uncertainty.
- [ ] Save useful/incorrect/unresolved feedback separately from verified resolution events.
- [ ] Verify idempotency, invalid evidence, provider failure, database failure and restart persistence.
- [ ] Freeze and run the benchmark; record denominators, model versions, errors and limitations.
- [ ] Capture three actual end-to-end examples and an honest manual-baseline/MTTR status.
- [ ] Publish setup/run instructions, selected hosting configuration and observed results in the submission.

This adaptation preserves the supplied document's modular pipeline, typed contracts, evidence validation, provider abstraction and evaluation structure. Stack, ownership, storage, hosting, confidence interpretation and timing claims have been revised for the current project.
