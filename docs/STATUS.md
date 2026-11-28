# Status

The pilot is built: the backend, the UnderCover Agent and the dashboard for the claims team.

## Run it

- `uv sync` and `npm install` at the repo root install everything.
- `npm run dev` starts the backend on port 8000 and the dashboard on port 5173.
- `uv run -m uvicorn backend.main:app --reload --reload-dir backend` starts the backend alone.
- `uv run -m agent` works every waiting claim in queue order. The backend must be running.
- `uv run -m agent CLM-1001` works one claim.
- `uv run -m agent.evaluate` scores the agent against the handlers' decisions in `data/evals/decisions.json`. Add a number to score only the first claims, such as `uv run -m agent.evaluate 3`. It runs its own backend on a temporary database, so it leaves `backend/undercover.db` alone.
- `npm run check` runs every check.

The backend creates `backend/undercover.db` from the files in `data/` the first time it starts. Delete the file to reset the pilot.

## Built

- `backend/`: FastAPI and SQLite. The read routes cover the claims queue, one claim with its policy, customer, plan and decision, a claim's activity, policies, customers, plans, company settings, handlers, the policy wording and the agent's instructions. The write routes start a claim, record its steps and decision, record a payment and take a handler's sign-off. The backend reads the approval limit from `company.json` and blocks any payment over $1,000 until a handler signs off. The instructions are in `backend/instructions.md`.
- `agent/`: the UnderCover Agent on LangChain's `create_agent`, with `run(claim_id, thread_id)`. Its tools read the claim, policy, customer, plans, company settings and policy wording and write the start, the steps, the decision and the payment. It fetches its instructions from the backend and reports each step as it works. The command line covers all waiting claims or one claim. `agent/evaluate.py` scores decisions and payouts. The tests use a stub model.
- `dashboard/`: the claims queue with status filters, the claim page with the story, items, documents, policy, customer history, the decision and its reasons, the agent's steps and the handler's sign-off. The agent's instructions are read only. The brand fonts and colors, light and dark mode, and a one-column phone layout.
- `e2e/`: five Playwright tests of the queue, the filters, a claim, the instructions and a sign-off, on a fresh database.

## Notes

- The handlers' decisions are read only by `agent/evaluate.py`, after the agent has recorded its own decision. The agent cannot reach `data/evals/`.
- The local 9B model in `.env` works a claim end to end, but it takes several minutes per claim. `MODEL_NAME` selects another model.
