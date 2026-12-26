# Decision register — how we justify the solution

Historical design record. For the current implementation and measurements, see the [architecture](ARCHITECTURE.md) and [evaluation](evaluation-report.md).

**Status:** proposed decisions under a four-hour constraint. Fill the evidence column with actual results after implementation. No performance claim is established by this document.

## Decision method

For every important choice, record the requirement, realistic alternative, reason, measurement and limitation. The presentation should distinguish **engineering rationale** (why the choice was sensible before testing) from **observed evidence** (what happened when tested).

| ID | Choice and alternative | Rationale tied to this brief | Evidence to collect / when to reconsider |
| --- | --- | --- | --- |
| D01 | Streamlit/Python instead of React plus a separate API | Two people must deliver UI, AI, evaluation and deployment in four hours | Time to first live URL and completed FRs; split UI/API when product interaction or integration needs justify it |
| D02 | Controlled retrieve–generate–validate pipeline instead of autonomous agents | Analysis and recommendations are required; production remediation is outside minimum scope | Every recommendation's sources and fallback behavior; expand tools only under a separately defined scope |
| D03 | TF-IDF plus semantic vectors instead of keywords alone | Error identifiers need literal matching; paraphrases need meaning-based retrieval | Compare Hit@3/MRR@3 on the same cases; retain keyword-only if hybrid adds no useful improvement |
| D04 | NumPy exact search on 32 source records instead of a vector DB | Small corpus fits in memory; fewer provisioning and deployment dependencies | Startup/query time and memory; move to pgvector when corpus size, updates or concurrency warrant it |
| D05 | Precomputed hosted embeddings instead of local transformer runtime | Avoid model downloads and large inference dependencies during the event | Access, cost, latency and outage tests; reconsider for privacy/offline requirements |
| D06 | One structured LLM call instead of fine-tuning/training | Little reviewed data and no training time; taxonomy and evidence can be supplied explicitly | Classification and usefulness scores, invalid-output rate, cost; train/calibrate later with sufficient labels |
| D07 | Impact–urgency matrix instead of asking the LLM to invent priority | Priority should follow an explainable policy; missing facts must be visible | Nine-cell policy truth table and critical downgrade cases; replace matrix if organizers provide their policy |
| D08 | Label confidence as uncalibrated; independent evidence gates | A model's confidence number is not proof of correctness or safety | Confidence-bin counts and false-confident cases; calibrate only with adequate held-out data |
| D09 | Original reviewed synthetic corpus instead of an unreviewed public ticket dump | Brief allows synthetic data; gold resolutions, permissions and duplicates must be known | Review records, provenance and error cases; add real de-identified external validation after the event |
| D10 | Separate query/gold files and a frozen test split | Prevent easy generated paraphrases or answer leakage from inflating scores | Hashes, template grouping and evidence eligibility tests; disclose all post-test fixes and reruns |
| D11 | PostgreSQL audit storage instead of ephemeral app files | Feedback and timestamp records must survive hosted app restarts | Write/restart/read test; session exports are only a declared degraded fallback |
| D12 | Human review instead of an LLM-only judge | Usefulness and source applicability require semantic judgment; only a few dozen cases | Six double-scored examples, agreement and disagreements; independent analysts in the next stage |
| D13 | Matched manual/assisted pilot instead of fabricated MTTR savings | FR-09 requires an explicit baseline; faster generation is not necessarily faster resolution | Actual endpoint/timing/correctness; claim production MTTR effects only after a suitable live study |
| D14 | Public synthetic-demo scope instead of claiming enterprise access readiness | Enables a safe live demonstration within the time limit | Unauthorized fixture exclusion and scoped exports; real data requires authenticated identities and access policies |
| D15 | Deploy early from `main` and integrate through `working` | Hosting is a required deliverable and both developers work concurrently | Live smoke checks and deployed commit; keep a rollback to the last working release |

## Evidence ledger to complete during the event

| Experiment | Hypothesis | Result to record | Decision consequence |
| --- | --- | --- | --- |
| Keyword vs hybrid | Hybrid finds more relevant evidence on paraphrases while retaining exact codes | Same-query Hit@3/MRR@3, errors and added latency | Keep or simplify retrieval |
| Known issue vs keyword trap | Metadata checks prevent misleading reuse | Correct cited action or fallback per case | Retain/adjust compatibility validation |
| Supported vs no-answer cases | Evidence checks reduce unsupported recommendations | Useful outputs, coverage, inappropriate recommendations | Tune only on development cases |
| Provider unavailable | Evidence-only fallback remains usable | Forced timeout/error result and audit entry | Demonstrate graceful degradation |
| App restart | Audit survives process/session loss | Stored analysis/feedback/outcome retrieved after restart | Confirm durability |
| Manual vs assisted | Assistance reduces time without harming correctness | Actual durations, endpoint, correctness and completion counts | State a limited pilot finding or no improvement |

Record code SHA, dataset hash, prompt/model version, reviewer, date, actual sample size and failures with each result. Do not silently switch metrics when a preferred result is missed.

## Cost assumption

The initial generation candidate currently lists US$1 per million input tokens and US$5 per million output tokens. An illustrative 4,000-input/1,000-output call therefore costs about US$0.009 before retries or other billable usage; 100 such calls would be about US$0.90. The embedding candidate lists US$0.02 per million input tokens. These are planning estimates from the checked documentation, not measured project cost or an assurance of account eligibility. Record actual usage, keep prompts bounded, and confirm the available API budget in preflight. Hosting/database costs are separate. [Generation pricing](https://developers.openai.com/api/docs/models/gpt-6.1-terra), [Embedding pricing](https://developers.openai.com/api/docs/models/text-embedding-3-small)

## Presentation-ready justification

Before measurements: “We chose a small evidence-backed assistant because the brief asks analysts to review recommendations, and our four-hour window makes a single deployable Python app the most feasible way to demonstrate every requirement.”

After measurements, fill in actual values: “On our **N reviewed synthetic cases**, keyword retrieval found a designated source in **A/N**, and hybrid found one in **B/N**. We therefore **kept/simplified** the retrieval design. **C/N** recommendations were correct, actionable and supported; the failures were mainly **observed failure types**.”

Timing: “Our **eight-session internal pilot** measured **the actual endpoint used**. Manual and assisted conditions took **observed durations**, with **observed completion/correctness counts**. This is preliminary evidence from two builders and synthetic tasks; it does not establish enterprise MTTR reduction.” If the pilot was not run, say so and demonstrate the implemented timestamp calculation separately.

## Expected limitations to disclose

- Small synthetic corpus, narrow English taxonomy and likely familiar issue families.
- Model-reported confidence is uncalibrated.
- Source/excerpt validation establishes reference integrity; human review still determines semantic support.
- Builders review their own system; they are not an independent analyst panel.
- Public synthetic scope is not enterprise authentication or production ITSM integration.
- Hosted model/network dependence and a tiny latency sample.
- MTTR instrumentation may be complete before a valid comparative outcome study is available.

These limits guide the next validation phase: de-identified real tickets, documented taxonomy mapping, calibrated classification, larger independent retrieval judgments, real analyst review and a prospective MTTR pilot.
