# Status

The pilot's backend is complete and the agent is built. The dashboard is still the hello-world page.

## Run it

- `uv sync` and `npm install` at the repo root install everything.
- `npm run dev` starts the backend on port 8000 and the dashboard on port 5173.
- `uv run -m uvicorn backend.main:app --reload --reload-dir backend` starts the backend alone.
- `uv run -m agent` works every waiting claim in queue order. The backend must be running.
- `uv run -m agent CLM-1001` works one claim.
- `npm run check` runs every check.

The backend creates `backend/undercover.db` from the files in `data/` the first time it starts. Delete the file to reset the pilot.

## Built

- `backend/`: FastAPI and SQLite. The read routes cover the claims queue, one claim with its policy, customer, plan and decision, a claim's activity, policies, customers, plans, company settings, handlers, the policy wording and the agent's instructions. The write routes start a claim, record its steps and decision, record a payment and take a handler's sign-off. The backend blocks any payment over $1,000 until a handler signs off. The instructions are in `backend/instructions.md`.
- `agent/`: the UnderCover Agent on LangChain's `create_agent`, with `run(claim_id, thread_id)`. Its tools read the claim, policy, customer, plans, company settings and policy wording and write the start, the steps, the decision and the payment. It fetches its instructions from the backend and reports each step as it works. The command line covers all waiting claims or one claim. The tests use a stub model.
- `dashboard/`: one page that shows whether the backend is up. The pilot screens are not built yet.
- `e2e/`: one test of that page.

## Notes

- A run of `uv run -m agent CLM-1001` on the local 9B model in `.env` read the claim and reached its payout calculation but did not record a decision in four minutes. The local model needs a longer run to finish a claim. The agent's own tests do not call a model.
- `data/evals/` is not read, served or placed anywhere the agent can reach.
