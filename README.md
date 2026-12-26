# Relay — IT ticket analysis and resolution assistant

Relay helps an IT support analyst answer three questions about a new incident. What kind of issue is this? Which past tickets are relevant? What evidence supports the next step? The analyst reviews the sources, chooses a course of action, and records whether it worked.

[Run the local demo](#run-locally) · [See worked examples](docs/examples.md) · [Read the evaluation](docs/evaluation-report.md)

![Desktop ticket review showing the suggested classification, diagnostic questions, and supporting evidence](screenshots/classification-review-desktop.png)

## From symptom to decision

Consider a ticket that says the VPN connects but payroll times out. Several past incidents have the same symptom. One detail matters for this ticket: the client still lists the previous gateway.

1. **Classify the incident.** In the recorded example, Relay suggests Network / VPN and retrieves five historical tickets. Two describe fixes that gave only temporary relief.
2. **Check the source.** Knowledge article `KB0001` ties the old gateway to a specific resolution. The analyst can inspect the article version and the cited steps before choosing the fix.
3. **Verify the outcome.** The article asks the analyst to retry the original action. Reviewing a recommendation and recording a verified resolution are separate events, so feedback alone cannot close the ticket.

A second example shows what happens when a Wi-Fi ticket lacks a diagnostic detail. Relay asks a follow-up question and withholds the resolution path. Both examples use synthetic incidents. [Read the inputs, retrieved tickets, and outputs](docs/examples.md).

## Run locally

The in-memory demo requires Python 3.13 and Node.js 22 or newer. It runs without a database or an OpenAI key. Restarting the API clears the demo tickets.

Clone the repository and start the API in your first terminal.

```bash
git clone https://github.com/akhilt2/IT-Ticket-Analysis.git
cd IT-Ticket-Analysis
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.lock
APP_MODE=demo uvicorn backend.ticket_api.main:create_app --factory --host 127.0.0.1 --port 8000
```

Open a second terminal in the cloned repository and start the web app.

```bash
cd frontend
npm ci
cp .env.example .env.local
npm run dev
```

Open the [analyst workspace](http://localhost:3000), start a demo session, and create a ticket. Choose the assisted workflow to see a suggested classification, or use manual search to investigate the evidence yourself. The [interactive API docs](http://localhost:8000/docs) are available while the backend runs.

## How Relay works

| Component | Role |
| --- | --- |
| Next.js and React | Ticket intake, desktop and mobile evidence search, classification review, and outcome tracking |
| FastAPI | Session-scoped requests, ticket lifecycle, analyst feedback, and audit export |
| Local classifier | Suggests a category and subcategory using historical ticket text. A validation-based confidence policy flags uncertain results for review. |
| Evidence retrieval | Searches historical incidents available at intake and knowledge articles. The API checks version, permissions, and diagnostic clues before returning cited steps. |
| Storage and optional services | The local demo uses memory. Persistent deployments use PostgreSQL, with optional pgvector support. An optional server-side OpenAI fallback has a configurable classification budget. |

[Architecture](docs/ARCHITECTURE.md) · [Classification design](docs/HYBRID_CLASSIFICATION.md) · [Deployment and configuration](docs/DEPLOYMENT.md)

## Evaluation

The supplied dataset contains 1,000 synthetic historical tickets, 48 knowledge articles, 100 validation inputs, and 200 test inputs. In the PostgreSQL retrieval evaluation, the local classifier scored **0.994 subcategory macro-F1** on the **171 test tickets with Normal access**. It flagged **23.4%** of those classifications for analyst review.

The tickets follow templates inspected during development. Production accuracy and time saved by analysts remain open questions. [Evaluation methods, errors, and limitations](docs/evaluation-report.md)

## Project guide

- [Backend](backend/) and [frontend](frontend/) contain the API, web app, and their tests.
- [Database migrations](db/migrations/) and [supplied data](data/supplied/) support a persistent demo.
- [Mobile screenshot](screenshots/search-mobile.png) shows the evidence search on a smaller screen.
- [Project plan](docs/project-plan.md) covers team responsibilities and remaining acceptance work.
- [Git workflow](docs/git-workflow.md) describes how to contribute changes.
