# Status

The pilot's backend serves the claims queue and the reference data. The agent and the dashboard are still the hello-world versions.

## Run it

- `uv sync` and `npm install` at the repo root install everything.
- `npm run dev` starts the backend on port 8000 and the dashboard on port 5173.
- `uv run -m uvicorn backend.main:app --reload --reload-dir backend` starts the backend alone.
- `npm run check` runs every check.

The backend creates `backend/undercover.db` from the files in `data/` the first time it starts. Delete the file to reset the pilot.

## Built

- `backend/`: FastAPI and SQLite. The read routes cover the claims queue, one claim with its policy, customer, plan and decision, a claim's activity, policies, customers, plans, company settings, handlers, the policy wording and the agent's instructions. The write routes start a claim, record its steps and decision, record a payment and take a handler's sign-off. The backend blocks any payment over $1,000 until a handler signs off. The instructions are in `backend/instructions.md`.
- `agent/`: the entry point `run(claim_id, thread_id)`, with one tool that calls the health route.
- `dashboard/`: one page that shows whether the backend is up.
- `e2e/`: one test of that page.

Nothing of the agent or the dashboard's pilot screens is built yet.
