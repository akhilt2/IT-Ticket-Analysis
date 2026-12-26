# File cleanup review

Reviewed the local balanced-dataset-v2 checkout on 26 December 2026. No project files were deleted.

| Candidate | Why it can go | When to remove |
| --- | --- | --- |
| `frontend/.next/`, `frontend/tsconfig.tsbuildinfo` | Compiler output and incremental cache. The build recreates them. | Between builds, with the dev server stopped. |
| `frontend/out/` | Generated static site. The browser tests and static host serve this directory. | After a build or deployment that no longer needs this copy. Rebuild before the next browser test. |
| `frontend/test-results/` | Playwright output. The four selected screenshots now live in `screenshots/`. | After reviewing any failure traces worth keeping. |
| `.pytest_cache/`, Python `__pycache__/` | Test metadata and Python bytecode. | Between test runs. |
| `.playwright-mcp/console-2026-12-10T08-32-21-682Z.log` | Old local browser console log. | Once the original debugging session is closed. |

## Tracked planning documents

The original [solution proposal](solution-plan.md), [execution roadmap](execution-roadmap.md), [decision register](decision-register.md), [data plan](data-and-evaluation.md) and [Streamlit specification](superpowers/specs/2026-12-10-it-ticket-assistant-design.md) form a linked historical set. They can be retired together if the team no longer needs its design submission. Update inbound documentation links in the same change. The current architecture and benchmark are documented separately.

## Files with active dependencies

- Keep `data/archive/synthetic-v1.zip`, `data/authoring/`, and the historical evaluation artifacts. The dataset builder uses the archive and authoring inputs. The v1 report renderer reads archived inputs and saved results.
- Keep `data/supplied/` and `backend/data/supplied/`. The former supplies CSVs and scoring keys. The latter supplies the normalized runtime corpus.
- Keep `backend/data/classifier.json`, `backend/data/retrieval_policy.json` and migration 004. Serving and database initialization depend on them. The legacy classification policy also has test and compatibility callers.
- Keep `backend/artifacts/retraining/` if a configured classifier or an experiment depends on a bundle there. Rebuilding a model is a different operation from clearing a compiler cache.
- Keep the source brief and the four documentation screenshots. Keep `relay-deployment/` and `.worktrees/relay-main/` out of cleanup commands. They are separate Git checkouts with their own histories or local changes.
