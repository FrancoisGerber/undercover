# Status

The pilot is built: the backend, the UnderCover Agent and the dashboard for the claims team.

## Run it

- `uv sync` and `npm install` at the repo root install everything.
- `npm run dev` starts the backend on port 8000 and the dashboard on port 5173.
- `uv run -m uvicorn backend.main:app --reload --reload-dir backend` starts the backend alone.
- `uv run -m agent` works every waiting claim in queue order. The backend must be running. It reads the model from `.env`.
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

## The model

`agent/main.py` reads every model setting from `.env`:

- `MODEL_PROVIDER`: `ollama` on this machine, or `openrouter`.
- `MODEL_NAME`: the agent's model. Here it is `qwen3.5:2b`; `bonsai-2:9b` works too.
- `MODEL_BASE_URL`: `http://127.0.0.1:11434` for Ollama, or the OpenRouter URL.
- `MODEL_NUM_CTX`: `16384`. Ollama's default context of 4096 is too small: the agent loses the claim id once the policy wording is in the conversation.
- `MODEL_REASONING`: `false` turns off the Qwen thinking mode for Ollama.
- `MODEL_TEMPERATURE`: `0.2`.
- `MODEL_REASONING_EFFORT`: `low` when the provider is OpenRouter.
- The key is `OPENROUTER_API_KEY`, or `MODEL_API_KEY` for Ollama.

The backend and the dashboard do not use a model. The lab notebooks read `MODEL`, `MODEL_2` and `MODEL_3`, which are all `qwen3.5:2b` in `.env`. Their OpenAI-compatible calls cannot set a context per request, so the Ollama service runs with `OLLAMA_CONTEXT_LENGTH=16384`, set in `/etc/systemd/system/ollama.service.d/context.conf`. The agent does not depend on that service setting: it asks Ollama for `MODEL_NUM_CTX` on every request.

## Evaluation

`uv run -m agent.evaluate` works all 25 queue claims on a temporary database and scores them against `data/evals/decisions.json`. On this machine, with `qwen3.5:2b`, the full run takes about ten minutes. The first full run scored 9/25 decisions and 8/25 payouts.

That is a baseline for the small local model, not the pilot's target: the goal is to decide as accurately as the handlers. Add a number to score only the first claims, such as `uv run -m agent.evaluate 5`.
