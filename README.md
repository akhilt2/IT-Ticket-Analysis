# Intelligent IT Ticket Analysis & Resolution Assistant

An analyst workbench built with **Next.js, Tailwind, FastAPI and PostgreSQL/pgvector**, configured for **Cloudflare Pages, Render and Supabase**.

The app classifies tickets, retrieves historical incidents and knowledge articles, asks for diagnostic confirmation, displays source-cited steps, collects feedback, and tracks verified resolution/reopening separately from recommendations. It includes manual/assisted MTTR comparison and session-scoped JSON audit export. No operational actions are executed automatically.

The supplied synthetic dataset is integrated: **1,000 historical tickets, 100 validation inputs, 200 test inputs and 48 KB articles**. Historical labels train the local classifier; 57 eligible validation labels fit its confidence policy; test labels never enter prediction. Article approval, exact versions, access restrictions, availability times and unsuccessful prior outcomes are checked.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.lock
APP_MODE=demo uvicorn backend.ticket_api.main:create_app --factory --port 8000
```

In a second terminal, with Node 22+:

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:3000` and start a demo session. Memory mode is disposable; see the deployment guide for PostgreSQL. OpenAI is optional and its key belongs only on the backend. No cloud credentials are committed and no live deployment is claimed.

## Documentation

- [Implemented architecture, stack, data flow and five-person work split](docs/ARCHITECTURE.md)
- [Local setup and Cloudflare / Render / Supabase deployment](docs/DEPLOYMENT.md)
- [Requirements audit against the reference repository](docs/REQUIREMENTS_AUDIT.md)
- [Hybrid classification, confidence, analyst review and API budgets](docs/HYBRID_CLASSIFICATION.md)
- [Evaluation report](docs/evaluation-report.md) and [worked examples](docs/examples.md)
- [Team handoff and remaining account setup](docs/project-plan.md)
- [Git workflow](docs/git-workflow.md)

The interface uses local shadcn-style primitives. BoardUI's exact product/package remains unidentified; no guessed integration is installed. This prototype supports synthetic/deidentified data and scoped demo sessions, not enterprise authentication.

Development is on `akhil`; integrate through `working` before promoting a verified release to `main`. Commits use clear messages and `git commit -S`.
