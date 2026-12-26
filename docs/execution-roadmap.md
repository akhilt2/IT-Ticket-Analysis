# Four-hour build, deployment and demonstration roadmap

Historical design record. For the current implementation and measurements, see the [architecture](ARCHITECTURE.md) and [evaluation](evaluation-report.md).

**Proposal:** two developers, four hours beginning when coding starts. The team has approximately 40 minutes for design first. If those 40 minutes are inside the four-hour event, use the 200-minute variant below. No product code is created by this planning task.

**Goal:** a live analyst workbench covering FR-01–09 with reviewed synthetic evidence, feedback/audit persistence and an honest evaluation report.

**Architecture:** one Streamlit/Python application, hybrid in-memory retrieval, a structured LLM adapter and PostgreSQL audit storage. See the [design](superpowers/specs/2026-12-10-it-ticket-assistant-design.md) and [evaluation protocol](data-and-evaluation.md).

## 1. Design-window deliverable

Submit the [solution overview](solution-plan.md), architecture diagram, requirement mapping, stack, evaluation method and decision register. Confirm provider/account access and the interpretation of the four-hour clock before coding. The design is useful without creating accounts, buying services or implementing the product.

## 2. Ownership and integration

- **Devyansh:** `src/retrieval.py`, `src/assistant.py`, `src/validation.py`, corpus/KB fixtures and live evaluation script.
- **Akhil:** `app.py`, `src/storage.py`, `src/timing.py`, deployment configuration, feedback/audit UI and benchmark input files.
- **Joint:** `src/schemas.py` and taxonomy during the first 10 minutes; source/gold review; final evaluation and demo.

Ownership is proposed, based on reducing overlapping edits rather than assumptions about either person's skills. Agree on one maintainer for shared schema changes. UI initially consumes a fixture `AnalysisResult`; backend is developed against the same fixture.

Use the existing `devyansh` and `akhil` branches. Integrate small completed slices into `working` around minutes 45, 90 and 150. Resolve overlapping changes on the personal branch. Promote verified deployment checkpoints through a PR from `working` to `main`; the hosted app tracks `main`. Preserve the two long-lived personal branches. The repository default-branch preference remains a separate open question.

## 3. Proposed file layout

```text
app.py                         # Streamlit form, evidence, feedback and metrics
requirements.txt               # Small pinned runtime dependencies
src/schemas.py                 # Shared Pydantic contracts and taxonomy
src/retrieval.py               # Lexical/vector indexes, filters, rank fusion
src/assistant.py               # Provider call and keyword-only fallback
src/validation.py              # Citations, applicability and priority policy
src/storage.py                 # Parameterized PostgreSQL reads/writes
src/timing.py                  # UTC events, resolution and handling metrics
data/history.jsonl             # Reviewed synthetic historical tickets
data/knowledge.jsonl           # Reviewed original knowledge cards
data/index-manifest.json       # Corpus hashes and embedding metadata
evals/dev.jsonl                # Development input and gold, not indexed
evals/acceptance.jsonl         # Frozen acceptance input and gold, not indexed
scripts/build_index.py         # Precompute/cache seed embeddings
scripts/evaluate.py            # Produce raw predictions and metrics
tests/                        # Deterministic invariants and integration tests
sql/001_initial.sql            # Analysis, feedback and outcome tables
docs/evaluation-report.md      # Actual results, limitations and examples
```

These paths are a future implementation map, not files already built. Add `.streamlit/secrets.toml`, generated private reports and environment files to ignore rules before secrets are introduced. Use synthetic data only in tracked fixtures.

## 4. Timed plan and acceptance gates

| Time from coding start | Devyansh | Akhil | Joint exit gate |
| --- | --- | --- | --- |
| 0–15 min | Confirm model/embedding API with one harmless fixture; agree schema | Confirm host/DB access; agree schema and create minimal deployment | Credentials work; schema fixture is frozen; hosting job started |
| 15–45 min | Finish one reviewed scenario/card and its history; lexical search plus first model response | Build form/evidence UI and DB persistence; deploy the real slice | Public URL handles one real example and persists its audit; fixture-only UI does not count |
| 45–90 min | Expand reviewed evidence toward 24 histories/8 cards; add cached embeddings/rank fusion | Add filters and feedback; draft queries from scenario facts and jointly review gold | Freeze the reviewed corpus and 12–24 acceptance cases actually ready; input-to-feedback works on `working` |
| 90–135 min | Add source validators, no-answer/provider fallbacks and priority rules | Complete manual mode, timing, audit export/outcomes and restart verification | All FRs represented; private evidence excluded; no repeat inserts/calls on rerun |
| 135–165 min | Run keyword/hybrid comparison and locked 24-case batch | Run deterministic/browser tests; review half the outputs | Initial report saved; both grade six overlap cases; fix release blockers |
| 165–195 min | Participate in up to 8 timed sessions and record failures | Facilitate/participate in matched sessions and record timing | Correctness plus timing captured, or pilot explicitly marked pending |
| 195–220 min | Final technical explanation and error analysis | Verify final deployment and capture three examples | `main` deployed; live URL works in a fresh browser; report matches deployed revision |
| 220–240 min | Rehearse architecture, evidence and trade-offs | Rehearse live flow and fallback | Demo buffer; no new features |

Data review may shift minutes within the first 90-minute block. Never sacrifice reviewed evidence or deployment verification to reach a planned dataset count. Small reviewed counts are acceptable when disclosed.

At minute 90, freeze actual counts and revise evaluation denominators accordingly. For a reduced 12-case suite, retain eight routine cases spanning all four categories and four high-risk challenges; cover remaining challenge invariants through deterministic tests. Remove the optional timing pilot before reducing verification or deployment time further.

## 5. Independently verifiable work packages

### A. Contract and deployed shell

- [ ] Freeze taxonomy and `TicketInput` / `AnalysisResult` fixture with all required fields.
- [ ] Render a sample in Streamlit and deploy it early.
- [ ] Verify model, embedding and PostgreSQL access using harmless fixtures.
- [ ] Check that no secret is staged in Git.

Exit: a reachable URL, compatible contracts and working service access. If host access blocks Community Cloud for more than 10 minutes, switch to the available Render route; do not spend the event on account setup. No core functionality is claimed from a fixture-only shell.

### B. Evidence retrieval

- [ ] Validate reviewed corpus/provenance and freeze IDs.
- [ ] Implement `retrieve(...)` from the design contract with scope filtering before scoring.
- [ ] Test an exact code, a paraphrase, an excluded environment, empty filters and a forbidden source.
- [ ] Cache corpus embeddings with a hash; do not index evaluation gold.

Exit: useful permitted sources, stable IDs and working keyword fallback. Rollback: disable semantic retrieval while preserving keyword evidence and mark the mode visibly.

### C. Structured analysis and safe fallback

- [ ] Implement `analyze(...)` and `validate_result(...)` against the shared schema.
- [ ] Test unknown source IDs, false excerpts, missing impact/urgency, no evidence and timeout.
- [ ] Show uncalibrated classification confidence separately from evidence status.
- [ ] Keep recommendations analyst-reviewed and require a verification step.

Exit: actual model output with verified references, plus honest clarification/escalation. Rollback: extractive cards and rules; do not pretend this contains generated resolution synthesis.

### D. Feedback, audit and timing

- [ ] Implement save/feedback/outcome functions with unique IDs and parameterized SQL.
- [ ] Verify useful/incorrect/unresolved target the correct run and persist after restart.
- [ ] Separate recommendation acceptance from verified resolution.
- [ ] Test manual mode, UTC arithmetic, missing/negative/reopened timestamps and exports.

Exit: FR-06/08/09 events persist with clear simulated labels. A session-only export is an explicitly degraded fallback, not proof of durable audit completion.

### E. Evaluation and live release

- [ ] Run the locked benchmark once; preserve raw outputs and first-run results.
- [ ] Compute classification/ranking metrics and complete human grading.
- [ ] Run the small timing pilot only after functional tests pass.
- [ ] Merge the verified release through `working` to `main`; verify the deployed revision and URL.
- [ ] Capture three real examples, report errors, and rehearse a provider-outage fallback.

Exit: live application, report, examples and setup/architecture documentation. Do not replace missing measurements with hypothetical percentages.

Planned verification commands once implementation exists:

```bash
python -m pytest -q
python scripts/build_index.py
python scripts/evaluate.py --split evals/acceptance.jsonl --output reports/final
streamlit run app.py
```

The report command must emit raw predictions, a metric summary and version/hash metadata. A successful test command does not substitute for opening the hosted app, submitting a new example and reloading its persisted feedback.

## 6. Dependency map and time cuts

Contracts precede both UI and analysis. Corpus precedes retrieval; retrieval precedes evidence-backed generation. Storage and the UI can proceed beside retrieval. Integration precedes locked evaluation; verified outcomes precede any MTTR claim.

If only 200 coding minutes remain, use 0–15 preflight, 15–45 corpus/deployed shell, 45–105 integration, 105–145 validation/evaluation, 145–175 final deploy/examples, 175–200 rehearsal. Drop the optional timing pilot first, then semantic retrieval if API/index work stalls. Reduce to 12 reviewed acceptance cases if necessary. Keep evidence references, fallback, feedback/audit, timing instrumentation and a live deployment.

Do not spend the event on a custom React design, training/calibration, a vector database, multi-agent runtime, live ITSM integration, comprehensive SSO, autonomous remediation or a large external dataset import. These have a place in the later architecture but cannot displace core requirements here.

## 7. Five-minute demonstration

1. 30 seconds: problem, users and measurable goal.
2. 90 seconds: submit a known issue, inspect classification, matched history, cited resolution and feedback.
3. 60 seconds: keyword trap and unsupported issue; show safe fallback.
4. 60 seconds: evaluation counts, actual timing endpoint, limitations and audit.
5. 60 seconds: architecture, two strongest evidence-based decisions and future production validation.

Use a saved recording/screenshots as presentation backup, labelled as recorded. The deliverable still requires a verified live URL.
