# Intelligent IT Ticket Assistant — design submission

> Historical proposal: the [current five-person project plan](project-plan.md) supersedes this document's two-person Streamlit stack, hosting and ownership. This version is retained for reference.

**Proposal dated 10 December 2026.** Team: Devyansh and Akhil. Design submission now; coding begins after the design window. The implementation plan reserves four hours for build, deployment, evaluation and demo. A compressed 200-minute alternative is included if the initial 40 minutes count inside the event.

## Proposed solution

Build a Python/Streamlit analyst workbench that classifies an incoming IT ticket, retrieves similar historical incidents and approved knowledge, and drafts a resolution with verifiable source references. The analyst reviews the suggestion, supplies feedback and records a verified outcome. The product recommends; it does not execute remediation or automatically close tickets.

A small hybrid retrieval pipeline combines exact terms/error codes with semantic similarity. One structured LLM call proposes category/subcategory and supported resolution paths. Priority follows a documented impact–urgency policy. Source validation, permission filtering and explicit clarification/escalation are implemented in code.

## Scope and stack

| Concern | Four-hour choice | Reason |
| --- | --- | --- |
| Interface and application | Python + Streamlit | One language, one deploy, immediate forms/evidence panels |
| Contracts | Pydantic models | Shared interfaces for parallel work and validated model output |
| Search | scikit-learn TF-IDF + NumPy cosine over cached API embeddings; rank fusion | Exact identifiers and paraphrases, without a vector database |
| Generation | One structured-output hosted model; initial candidate GPT-6.1 Terra | Bounded, inspectable pipeline; provider selected by access and a short smoke test |
| Embeddings | `text-embedding-3-small`, precomputed for the seed corpus | Avoid downloading a large local inference runtime during the event |
| Audit/feedback | Managed PostgreSQL through psycopg; Neon candidate | Records survive app restarts; existing hosted Postgres is equally suitable |
| Deployment | Streamlit Community Cloud from `main`; Render fallback | Publish a working URL early and iterate |
| Verification | pytest + a reviewed JSONL benchmark + a small human timing exercise | Demonstrate correctness, limitations and possible time savings |

These are design recommendations, not provisioned services. API access, deployment account access and database connectivity are preflight checks. Current model capabilities, hosting and database integration were checked against [OpenAI model documentation](https://developers.openai.com/api/docs/models/gpt-6.1-terra), [Streamlit deployment documentation](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app) and [Neon's Python guide](https://neon.com/docs/guides/python).

## Deliverables

1. A deployed workbench with classification, similar cases, evidence, fallback, feedback, filtering and audit/timing capture.
2. A small reviewed synthetic dataset: target 24 historical tickets, 8 knowledge cards, 12 development queries and 24 locked test queries.
3. An evaluation report with actual counts, errors, limitations and an honest manual-versus-assisted timing comparison where verified completion is available.
4. Three captured end-to-end examples and a README with setup, architecture and trade-offs.

No scores or time savings have been measured yet. All dataset sizes, acceptance targets and timings below are proposed. Sensitive production data is outside the public demo.

## Detailed documents

- [System architecture and requirement coverage](superpowers/specs/2026-12-10-it-ticket-assistant-design.md)
- [Data acquisition, test cases and evaluation](data-and-evaluation.md)
- [Four-hour execution and deployment roadmap](execution-roadmap.md)
- [Decision register and presentation rationale](decision-register.md)

The proposal derives requirements from the supplied `ITTicketAnalysis&Resolution_AIEngineer_Usecase1.docx`. The [source brief](ITTicketAnalysis%26Resolution_AIEngineer_Usecase1.docx) is included in this checkout. The prior seven-day assumption has been replaced by the team's four-hour constraint. Product code and infrastructure changes begin only in the implementation phase.
