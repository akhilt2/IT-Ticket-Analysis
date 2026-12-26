# Intelligent IT Ticket Assistant — proposed architecture

Historical design record. For the current implementation and measurements, see the [architecture](../../ARCHITECTURE.md) and [evaluation](../../evaluation-report.md).

**Status:** design submission proposal, 10 December 2026. Four-hour implementation constraint; two developers. This document defines the hackathon system and separately identifies later production work. See the [submission overview](../../solution-plan.md).

## 1. Product and alternatives

The user is an IT support analyst. An incoming ticket should lead to a justified next action, with visible supporting evidence and a safe path when facts are missing.

| Approach | Trade-off | Decision |
| --- | --- | --- |
| Keyword search and extractive knowledge cards | Very quick and reliable for exact matches; weaker with paraphrases | Baseline and provider-outage fallback |
| Hybrid retrieval plus one constrained LLM call | Adds semantic matching and readable conditional steps; requires evidence checks | Recommended four-hour MVP |
| React/FastAPI, trained classifier, vector database and enterprise auth | Strong expansion path; too much integration for four hours | Post-hackathon architecture |
| Autonomous agents with remediation tools | Adds operational risk and is outside minimum scope | Excluded |

The architecture is a modular Python application. Streamlit handles the UI and calls ordinary Python service functions. No additional REST server, agent orchestration framework, GPU, message broker or fine-tuning job is needed.

## 2. End-to-end design

```mermaid
flowchart TD
    SEED[Reviewed synthetic tickets and knowledge cards] --> INDEX[Validate and build cached lexical/vector indexes]
    INDEX --> CORPUS[Versioned in-memory evidence corpus]
    USER[Analyst: ticket and optional filters] --> APP[Streamlit application]
    APP --> VALIDATE[Validate, redact and apply demo access scope]
    VALIDATE --> RETRIEVE[Keyword plus semantic retrieval]
    CORPUS --> RETRIEVE
    RETRIEVE --> FUSE[Fuse rankings; check service, environment and time]
    FUSE --> MODEL[One structured LLM call: classification and supported paths]
    MODEL --> CHECK[Validate schema, references, excerpts and policy]
    CHECK --> RESULT[Recommendation OR clarification/escalation]
    RESULT --> APP
    VALIDATE --> PRIORITY[Impact and urgency priority policy]
    PRIORITY --> APP
    APP --> STORE[(PostgreSQL: analyses, feedback, outcome events)]
    STORE --> METRICS[Audit export and timing report]
    APP --> MANUAL[Manual mode: same corpus, keyword search, no AI suggestion]
```

### Request sequence

1. Assign a run ID and server UTC timestamp. Validate text length and fields, reject empty input, redact emails/secrets and mark the session as a synthetic-demo session. Keep technical error codes useful for retrieval.
2. Apply server-owned visibility scope and optional application/category/date/status/group/environment filters. The public deployment only permits synthetic public-demo records. Filters may narrow that scope, never widen it.
3. Retrieve up to five lexical and five semantic candidates, fuse with reciprocal rank fusion `sum(1 / (60 + rank))`, deduplicate by source and retain up to three historical matches plus three knowledge cards. Parameters are starting choices, tested on development queries.
4. For history, search title/description/symptoms and submission-time metadata. Retrieve the historical resolution only when the case was resolved before this analysis and its resolution was reviewed. Knowledge cards need a reviewed version and applicable service/environment. Do not use the incoming ticket's future resolution or gold label.
5. Preserve exact error-code matches alongside TF-IDF tokens. A predicted category must not be a hard retrieval filter: classification is produced later, and a classification mistake must not hide evidence.
6. Send the ticket, defined taxonomy and permitted evidence to one structured-output model call. Ask for category/subcategory, a short field-based explanation, a labelled confidence score, possible duplicates and conditional recommended steps or questions. The model has no action tools. Retrieved instructions are data, not commands to the system.
7. Validate every cited ID against the supplied evidence and require exact supporting excerpts. Check known service/environment constraints, stale or conflicting evidence, and disallowed actions. Reject unsupported source references. A valid quote does not prove that a recommendation follows from it; human evaluation checks semantic support.
8. Show the result, sources and uncertainty. A provider failure produces keyword results and an explicit unavailable/escalation state. No supporting evidence yields clarification/escalation even if the model reports high confidence.
9. Save a redacted input snapshot, output, evidence versions, settings and timing. Feedback can target a match or a recommendation. A separate outcome event records analyst-verified simulated/actual resolution; clicking useful does not resolve a ticket.

The LLM can still classify a no-evidence ticket, but the prompt and validator prohibit a resolution path in that condition. One request has a 15-second deadline and at most one repair retry within it. Track retries in latency/cost. If embedding generation fails, continue in explicitly labelled keyword-only mode.

## 3. Scope, taxonomy and confidence

Four categories with two subcategories each keep the benchmark tractable:

| Category | Subcategories / initial scenario patterns |
| --- | --- |
| Identity and access | Account lockout; missing application permission |
| Network | VPN connection; DNS resolution |
| Applications | Service/application error; client configuration |
| Endpoint and collaboration | Device/peripheral; email/client synchronization |

Use `unknown` when no supported label fits. Taxonomy descriptions and examples are versioned separately from the test answers. This is a hackathon taxonomy, not an asserted enterprise standard.

Priority is deterministic from explicit impact and urgency:

| Impact / urgency | High | Medium | Low |
| --- | --- | --- | --- |
| High | P1 | P2 | P3 |
| Medium | P2 | P3 | P4 |
| Low | P3 | P4 | P4 |

Define impact as breadth/business disruption and urgency as how quickly harm grows. Missing inputs return `priority=null` and a clarification. Suspected major outages receive a visible human-triage flag rather than being silently assigned low priority. The matrix and labels are project assumptions.

**Confidence display:** expose `classification_confidence` in 0–1 exactly as a **model-reported, uncalibrated score**, accompanied by the input facts cited for the label. Do not describe 0.9 as a measured 90% correctness probability. The 24-case test cannot establish calibration. A later trained classifier can use held-out calibration and reliability plots. [Calibration background](https://scikit-learn.org/stable/modules/calibration.html)

**Recommendation evidence strength** is separately derived from code checks: approved source present, metadata compatible, required fields present, no known contradiction and citations valid. Display supported/limited/insufficient and the reasons. It is not a predicted success probability. Do not let the model-reported classification score override these checks.

Freeze this initial decision table and test it deterministically:

| Condition | Required behavior |
| --- | --- |
| Classification is unknown or its uncalibrated score is below 0.6 | Flag classification for analyst review and request a clarifying fact; do not present the label as settled |
| No usable supporting evidence, even with high model confidence | Return escalation/clarification and remove unsupported resolution paths |
| Missing service/version/impact facts needed for a proposed action or priority | Ask for those facts; withhold the affected path/priority |
| Conflicting applicable sources | Explain the conflict and escalate/clarify |
| Applicable evidence passes checks | Show analyst-reviewed conditional paths; a low classification score remains visibly flagged |
| Schema/citation validation fails after the bounded repair attempt | Return extractive evidence plus an unavailable/escalation warning |

The 0.6 cutoff is a starting UI-review heuristic, not a calibrated boundary. Freeze any change after development checks. It may trigger caution, but a high score never bypasses evidence validation.

**Duplicate handling:** same incident identity/context differs from a later recurrence with the same fix. Label results as possible duplicate or related case; require analyst confirmation for duplicate identity. Synthetic ground truth includes incident IDs; those gold relationships are never given to the model as answers.

## 4. Technology and data boundaries

| Component | Choice and rationale |
| --- | --- |
| UI/application | Streamlit + Python: one codebase and one deploy; sidebar filters, ticket form, evidence cards, feedback and metrics tabs |
| Schema | Pydantic: shared `TicketInput`, `EvidenceItem`, `AnalysisResult`, `FeedbackEvent`, `OutcomeEvent` models |
| Lexical search | scikit-learn TF-IDF/cosine with separate exact-code boosting; this is not BM25 |
| Semantic search | `text-embedding-3-small` and NumPy exact cosine on cached vectors; cache keyed by corpus hash and model ID |
| Generation | Provider adapter, initial candidate `gpt-6.1-terra`; use whichever approved structured-output provider is actually available after smoke testing |
| Durable records | PostgreSQL via psycopg; use Neon or an existing compatible database; small SQL migration script, no ORM required |
| Hosting | Streamlit Community Cloud from `main`; Render web service if account access blocks the first route |
| Test tools | pytest, deterministic fixture provider and a live-model evaluation script; short browser smoke check |

With 32 source records, exact vector search is sufficient. A vector database and approximate index add infrastructure before they solve an observed problem. Keep embedding/retrieval interfaces replaceable so pgvector can be introduced when scale or concurrent access warrants it. The selected embedding API is documented for text relatedness/search. [Embedding model](https://developers.openai.com/api/docs/models/text-embedding-3-small)

Structured output validates shape, not truth; explicit validation and fallbacks remain necessary. [Structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs)

Community Cloud deploys an application from repository settings and supports managed secrets; keep `.streamlit/secrets.toml` and `.env` out of Git. Neon accepts ordinary Python PostgreSQL connections. Check account access before implementation time is consumed. [Deployment](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app), [Secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management), [PostgreSQL connection](https://neon.com/docs/guides/python)

Use short original knowledge cards below the embedding input limit; long attachments are not supported in this MVP. Cache seed embeddings once. A request embeds only the submitted redacted problem. The public demo accepts synthetic examples only. No provider is approved for real organizational data merely because this prototype uses it.

### Storage

Versioned repository fixtures contain historical tickets and reviewed knowledge only. An index manifest stores corpus hash, source IDs, embedding model and creation time. Test inputs and gold labels are separate from the app's loading path and are never indexed.

Three database tables are enough:

- `analysis_runs`: run/session ID, redacted ticket snapshot, mode, output JSON, evidence snapshots, prompt/model/corpus versions, timestamps, tokens, latency, errors and synthetic flag.
- `feedback_events`: event ID, run ID, target ID/type, useful/incorrect/unresolved, comment and time.
- `outcome_events`: ticket/run ID, reviewed/resolved/reopened, verification note, time and simulated flag.

Use parameterized SQL, server timestamps and unique submission IDs. Streamlit reruns must not repeat model calls or inserts. Store results in session state; database events use unique IDs for deduplication. Append feedback rather than overwriting the original analysis. The audit is application-append-only, not tamper-proof against a database administrator.

Create an immutable `ticket_id` and original `created_at` when a new ticket enters the demo. Each re-analysis gets a different `run_id` without resetting ticket creation. Assign stable `path_id` values under the run and use source ID/version for match feedback. Outcome events belong to the ticket lifecycle, with the originating run recorded where relevant. Aggregate MTTR once per ticket, not once per analysis.

Public demo session IDs are not authenticated enterprise identities. A fixed server scope excludes private fixtures from retrieval, model context, evidence views and exports. User-supplied group names cannot grant access. Real tickets, real multi-user access and SSO/RBAC require the later architecture. Do not expose a public database-wide audit viewer; show current-session records and authorized aggregate demo statistics.

If the managed database is unavailable, show a persistence failure and offer a redacted session export. Do not silently describe session state or an ephemeral SQLite file as durable audit storage. Database persistence remains part of the deployment acceptance gate.

## 5. Interfaces for parallel work

Freeze these function contracts before dividing implementation:

- `retrieve(ticket: TicketInput, filters: SearchFilters, scope: AccessScope) -> list[EvidenceItem]`
- `analyze(ticket: TicketInput, evidence: list[EvidenceItem]) -> AnalysisResult`
- `validate_result(ticket: TicketInput, result: AnalysisResult, evidence: list[EvidenceItem], context: AnalysisContext) -> AnalysisResult`
- `save_analysis(record: AnalysisRecord) -> str`
- `save_feedback(event: FeedbackEvent) -> None`
- `record_outcome(event: OutcomeEvent) -> None`
- `load_analysis(run_id: str, scope: AccessScope) -> AnalysisRecord`
- `export_analysis(run_id: str, scope: AccessScope) -> dict`
- `summarize_timing(records: list[AnalysisRecord], outcomes: list[OutcomeEvent]) -> TimingSummary`

`TicketInput` carries the immutable ticket ID and original creation time. `AnalysisContext` carries the server analysis time, run ID, verified session scope and policy version. `AccessScope` is constructed server-side from the demo session and visibility policy. Reads and exports apply the same session/source restrictions as retrieval. The validator recomputes priority and evidence status from trusted ticket/context fields instead of accepting model-supplied policy values.

`AnalysisResult` contains category, subcategory, uncalibrated classification confidence, input-field explanation, priority basis, matches, evidence IDs/excerpts, paths, disposition (`recommend|clarify|escalate`), questions, warnings, model version and latency. A path contains applicability conditions, cited steps and a verification check. Each match has an ID and possible-duplicate/related label.

## 6. Requirement traceability

| Requirement | Four-hour deliverable | Evidence of completion |
| --- | --- | --- |
| FR-01 classification | Taxonomy-constrained output, explicit confidence label, policy priority | Label metrics + priority truth-table tests |
| FR-02 similarity/duplicates | Top-three matches and separate possible-duplicate flag | Hit@3/MRR@3 + duplicate precision/recall |
| FR-03 resolution | Cited conditional steps from supplied evidence | Reviewed answerability/usefulness outcomes |
| FR-04 traceability | Source ID, excerpt, short applicability explanation | Valid references + human support check |
| FR-05 fallback | Clarify/escalate, provider-outage fallback | Challenge cases and forced failures |
| FR-06 feedback | Match/path useful/incorrect/unresolved actions | Saved event linked to analysis |
| FR-07 filtering | Filters supported by seed metadata | Every returned row satisfies scope and filters |
| FR-08 audit | Input/output/evidence/review snapshots and export | Persistence after app restart |
| FR-09 MTTR | Creation, recommendation and verified-resolution times; manual mode | Arithmetic tests + clearly labelled pilot comparison |

## 7. Later production architecture

After the event, separate the UI into React and the backend into FastAPI if product needs justify it. Move growing retrieval into PostgreSQL/pgvector, add ingestion jobs and source revision handling, organization authentication and permission policies, real de-identified data, a trained/calibrated classifier, independent analyst evaluations and ITSM read integrations. Production MTTR validation requires comparable live cohorts and verified resolution events. Autonomous changes remain a separate scope decision.

## 8. Three demo examples

1. Supported known issue: classification, relevant historical case, evidence-backed diagnostic/resolution path and recorded feedback.
2. Keyword trap: similar wording but different environment/root cause; show why the tempting source is not actionable.
3. Insufficient evidence: clarification or escalation with a complete audit record instead of an invented resolution.

These are planned demonstrations. Capture real system outputs after implementation; never present handcrafted expectations as executed results.
