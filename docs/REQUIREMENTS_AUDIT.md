# Requirements and architecture audit

Baseline: `4dfec7e`. Reviewed application modules, API, Streamlit UI, ingestion, evaluation scripts, tests, dependencies and deployment docs. The original brief permits rules/ML/GenAI; it does not mandate a provider or automatic remediation. The agreed architecture requires Next.js/Tailwind/shadcn, FastAPI, Cloudflare, Render and Supabase PostgreSQL/pgvector.

| Requirement | Existing evidence / gap | Implementation response |
| --- | --- | --- |
| FR-01 | `app/pipeline.py` guesses priority from text and defaults unknowns to Inquiry; confidence mixes incompatible signals | Frozen historical-text classifier with mandatory review on v2, selective structured OpenAI fallback, taxonomy checks, explicit impact/urgency policy and analyst confirmation/correction |
| FR-02 | `app/retriever.py` uses local Chroma/BM25; pipeline marks same-category similarity as duplicate | PostgreSQL full-text + pgvector with source filters; only possible duplicates, never confirmation |
| FR-03/04 | `app/validator.py` validates a quote anywhere in a path but accepts arbitrary unrelated steps; KB has no review/version metadata | Eligible versioned sources and per-step evidence; extractive approved steps to avoid unsupported generated actions |
| FR-05 | Escalated pipeline results can still contain paths; fallback may use weak KB matches | Explicit recommendation gating; clear insufficient/provider-unavailable states |
| FR-06 | `/feedback` accepts arbitrary item IDs for any existing analysis | Session ownership and target membership validation; idempotent events |
| FR-07 | `/search` applies filters only to ticket results; KB retrieval has no access scope | Consistent applicable filters and server-owned evidence scope |
| FR-08 | SQLite has no caller scope, complete evidence snapshot or durable hosted storage; global audit export exposes all runs | Scoped PostgreSQL audit snapshots, retry-safe operations and authorized exports |
| FR-09 | No ticket lifecycle, resolution endpoint, manual mode or MTTR metric; average latency is not MTTR | Stable tickets, server timestamped review/resolve/reopen events and separate cohort metrics |

## Architecture mismatch and extra scope

Streamlit, local Chroma/SQLite, automatic local UI fallback, CPU reranking and mandatory Groq/Gemini are implementation choices, not brief requirements. Legacy code remains in the upstream reference repository; the production modules here are separate. Generic hackathon materials and banking/library/churn briefs under `learning/`, `PROMPT.md`, and `HACKATHON_study_copy.zip` are unrelated reference material; they are not implemented as product features or deployed as web assets. LightGBM, SHAP, statsmodels and document-ingestion dependencies are not needed in the deployed service.

## Evaluation limitations

`eval/run_eval.py` calls same-subcategory Hit@5 “Recall@5”; relevance is not independently judged. Random splits of templated data can overstate generalization. Existing reported scores are historical and do not validate this migration. Baseline run: 23 passed, 6 skipped (missing index), one Starlette/httpx deprecation warning. New backend tests must run without the legacy index or live API keys.

## Integration choices

The legacy app and tests remain available in the upstream reference repository for comparison. This branch includes a separately named `backend.ticket_api` package, a Next.js static-export frontend, versioned SQL migrations, seed/evaluation commands and Render configuration. PostgreSQL is mandatory in hosted mode; an explicit in-memory demo mode is for local development and tests and is visibly labelled. No cloud credentials or provider access are assumed. The frontend combines BoardUI dashboards with local intake and classification-review components. The [implemented architecture](ARCHITECTURE.md) describes the serving path and the [verification record](IMPLEMENTATION_STATUS.md) covers the current branch.
