# Relay — IT ticket analysis and resolution assistant

Relay helps a support analyst investigate an incident, find relevant history and check whether a documented fix applies. The demo uses the balanced v2 synthetic dataset.

Consider a VPN connection that comes up while the internal portal keeps timing out. Relay can suggest Network / VPN, find similar incidents, and ask whether the client still lists a previous gateway. When the workspace, version and diagnostic evidence match, it shows the approved procedure with a citation for each step. The analyst records whether the fix worked. [Worked incidents](docs/examples.md)

## Try it locally

Use Python 3.13 and Node.js 22 or newer. Start in the root of this checkout, which contains the v2 corpus and classifier.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.lock
APP_MODE=demo DATABASE_URL= OPENAI_API_KEY= uvicorn backend.ticket_api.main:create_app --factory --host 127.0.0.1 --port 8000
```

In a second terminal at the same repository root, start the frontend.

```bash
cd frontend
npm ci
cp .env.example .env.local
npm run dev
```

Open [Relay](http://localhost:3000), start a demo session and choose **New ticket**. Try an assisted ticket for Corporate Workspace, version 5.2, in production. Enter “Private sites are unreachable. VPN-201.” Analyze the ticket, answer the gateway question, and inspect the cited steps before recording feedback or a verified outcome. The in-memory API clears sessions and tickets on restart. [Persistent setup and API configuration](docs/DEPLOYMENT.md)

## Inside the workspace

The home page starts or resumes a demo session. The queue, intake form, knowledge search and resolution metrics share the `/workspace/` route. Manual tickets support evidence search without running classification. Analyst corrections remain separate from the original prediction in the audit export.

![Resolution metrics showing manual and assisted outcomes in a synthetic session](screenshots/metrics-desktop.png)

Inspect the full [desktop classification review](screenshots/classification-review-desktop.png), [mobile classification review](screenshots/classification-review-mobile.png), and [mobile evidence search](screenshots/search-mobile.png). These captures come from the local browser tests.

## How it works

| Component | Responsibility |
| --- | --- |
| Next.js static frontend | Sends ticket and review requests to FastAPI using a session token and idempotency keys. |
| Frozen Naive Bayes classifier | Scores the intake title and description. Its snapshot covers 912 eligible historical tickets across 19 of the 20 labels. Every suggestion requires review. |
| Evidence retrieval | Searches the active corpus of 1,000 historical tickets and 178 workspace-specific KB records. Memory uses BM25 and PostgreSQL uses full-text search under the current lexical policy. |
| Resolution and outcomes | Checks source applicability, diagnostics and permissions before returning cited steps. Records feedback, verification and reopening independently. |

OpenAI classification and source-step selection are optional server-side integrations. Migration 004 lets PostgreSQL activate a complete evidence corpus in one transaction. [Architecture and API contracts](docs/ARCHITECTURE.md) · [Classifier and retrieval experiments](docs/classifier-rag-implementation.md)

## Evaluation

On the same 176 accessible synthetic test tickets, subcategory macro-F1 was **0.947 with memory retrieval** and **0.926 with PostgreSQL retrieval**. Both runs routed 138 tickets to the local classifier and 38 to retrieval. Neither accepted a classification automatically. These exposed, authored examples measure regression behavior. Real incident accuracy and analyst time savings require independent evaluation. [Results and reproduction](docs/evaluation-report.md)

[Documentation index](docs/README.md) · [Verification record](docs/IMPLEMENTATION_STATUS.md) · [Team handoff](docs/project-plan.md)
