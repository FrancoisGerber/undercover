# Plan: the claims pilot

The build for `docs/SPEC.md`: the UnderCover Agent works the claims queue, a dashboard lets the claims team watch it, and the backend holds the records and enforces the rules.

## What the pilot delivers

- The 25 claims in `data/claims.json` in a SQLite database, served by the backend.
- A queue in the dashboard showing where each claim stands, and each claim in full with the agent's decision, its reasons and its steps.
- The agent's instructions, read only, in the dashboard.
- The UnderCover Agent: `uv run -m agent` works every waiting claim in queue order, `uv run -m agent CLM-1001` works one claim.
- The $1,000 rule enforced by the backend, not by the agent.
- A score of the agent's decisions against the handlers' decisions in `data/evals/decisions.json`.

## Design decisions

**The backend is the only door to the data.** The agent has no file access. Every claim, policy, customer, plan, setting and the policy wording comes from the API. So does the agent's instructions. The dashboard reads the same API. `data/evals/` is never loaded, served or placed anywhere the agent can reach.

**One SQLite file, seeded from `data/`.** The backend copies the seed data into `backend/undercover.db` on startup if it is empty. The file keeps the claim's state as the agent works: status, decision, payment, sign-off and activity. Deleting the file resets the pilot. Tests use their own temporary database.

**The four statuses from the spec.**

| Status | Shown as | Meaning |
|---|---|---|
| `waiting` | Waiting | In the queue, no decision yet. Seeded from the claims' `open` status. |
| `in_progress` | In progress | The agent has started. It stays here after an approve under $1,000 until the payment is recorded. |
| `awaiting_sign_off` | Waiting for sign-off | Approved for more than $1,000. Payment is blocked until a handler signs off. |
| `decided` | Decided | Declined, referred, or approved and paid. |

**Decisions and payment are separate operations.** `POST /decision` records approve, decline or refer with the payout, the explanation and the policy section. An approve over the limit moves the claim to `awaiting_sign_off`. `POST /payment` is the only operation that records money, and it takes the amount. The backend compares it with `payout_approval_limit` from `company.json` and with the sign-off record. No handler dashboards or agent settings can bypass this. Sign-off records the handler, the payment and the decided status, since the pilot has no real payments.

**The agent's steps come from its tools.** Each tool call writes a short activity line to the backend before it returns, such as "Reading the claim", "Checked the policy: Premium" or "Approved $1,245.00". The claim page polls the activity while the claim is in progress. This is simpler than streaming tokens and gives the handlers the step-by-step view the spec asks for.

**Instructions live in `backend/instructions.md`.** The backend serves the file at `GET /api/agent/instructions`, the dashboard shows it read only, and the agent fetches it for its system prompt. There is one copy and the handlers see exactly what the agent is told.

**The model follows `docs/TECH_STACK.md`.** `openai/gpt-6-luna` with low reasoning effort, or `MODEL_NAME` if set. I will read `OPENROUTER_BASE_URL` and `MODEL_API_KEY` as fallbacks alongside `OPENROUTER_API_KEY`, so the local Ollama in your `.env` can run the agent too. No test calls a model; every test uses a stub.

**Not built in this pilot:** the claims manual, sign-in, real payments, customer messages, and any use of the held-out evaluation set.

## API

Every operation gets an `operation_id`, a one-line docstring and no optional inputs.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Existing health check. |
| GET | `/api/claims` | The queue, in queue order, with status and summary. |
| GET | `/api/claims/{claim_id}` | One claim with its story, items, documents, policy, customer, decision and sign-off. |
| GET | `/api/claims/{claim_id}/activity` | The steps recorded for one claim. |
| GET | `/api/policies/{policy_id}` | One policy. |
| GET | `/api/customers/{customer_id}` | One customer and their claim history. |
| GET | `/api/plans` | The three plans and the add-ons. |
| GET | `/api/company` | Company settings, including the approval limit. |
| GET | `/api/handlers` | The claims handlers. |
| GET | `/api/policy-wording` | The full policy wording. |
| GET | `/api/agent/instructions` | The agent's instructions. |
| POST | `/api/claims/{claim_id}/start` | Move a waiting claim to in progress. |
| POST | `/api/claims/{claim_id}/activity` | Record one step. |
| POST | `/api/claims/{claim_id}/decision` | Record approve, decline or refer. |
| POST | `/api/claims/{claim_id}/payment` | Record a payment, unless blocked. |
| POST | `/api/claims/{claim_id}/sign-off` | A handler signs off and the payment is recorded. |

## Phase 1: Backend, data and the read API

Build `backend/store.py` for the database and seeding, keep the routes in `backend/main.py`, and add `backend/instructions.md` with a first version of the instructions. Add `backend/tests/test_data.py` and `test_claims_api.py`.

- [x] Startup creates `backend/undercover.db` and seeds it from `company.json`, `plans.json`, `policies.json`, `customers.json`, `handlers.json`, `claims.json` and `policy_wording.md`, keeping the order of `claims.json` as the queue order and mapping `open` to `waiting`.
- [x] Seeding is idempotent: restarting the backend does not duplicate claims.
- [x] None of the data routes can return anything from `data/evals/`.
- [x] Every read operation works, with the `operation_id`, one-line docstring and no optional inputs.
- [x] An unknown claim, policy or customer returns 404.
- [x] `uv run pytest backend -q` passes with at least 80% coverage.
- [x] `npm run check:python` passes.
- [x] With `uv run uvicorn backend.main:app` running, `curl http://localhost:8000/api/claims` returns 25 claims, the first being CLM-1001 with status `waiting`, and `curl http://localhost:8000/api/claims/CLM-1001` returns the story, 3 items and 4 documents.
- [x] `curl http://localhost:8000/api/company` returns `payout_approval_limit` 1000.0, and `curl http://localhost:8000/api/policy-wording` returns the 2026.1 wording.
- [x] A test patches file reads to fail for any path under `data/evals/`, then seeds and serves the queue, proving the pilot never reads the answer key.

## Phase 2: The claim workflow and the $1,000 rule

Add the write operations and the state rules, with `backend/tests/test_workflow.py`.

- [x] `start` moves only a waiting claim to in progress and returns 409 for any other status.
- [x] `activity` appends a step with a timestamp; the list comes back in order.
- [x] `decision` accepts `approve`, `decline` or `refer`, with a payout on approve, an explanation of two or three sentences and the policy section. A second decision on the same claim returns 409.
- [x] An approve with a payout of exactly $1,000.00 stays in progress, ready to pay. An approve with a payout above $1,000.00 moves the claim to `awaiting_sign_off`.
- [x] `payment` on an over-limit approve returns 403 with `payment blocked until a handler signs off`, even when the amount is right.
- [x] `payment` on an approve at or under the limit records the payment, sets the claim to decided and returns the decision, the amount and the payment time.
- [x] `payment` with an amount different from the decision's payout returns 400, and payment on a claim with no approve returns 409.
- [x] `sign-off` works only on `awaiting_sign_off`, takes a valid handler id, records the sign-off and the payment, and sets the claim to decided. A second sign-off returns 409.
- [x] `curl -X POST http://localhost:8000/api/claims/CLM-1001/payment -H "Content-Type: application/json" -d '{"amount": 1250}'` after an over-limit approval returns 403, and the claim still shows `awaiting_sign_off`.
- [x] `uv run pytest backend -q` and `npm run check:python` pass.

## Phase 3: The UnderCover Agent

Add `agent/tools.py` for the backend tools, `agent/main.py` for the model, instructions and `run(claim_id, thread_id)`, and `agent/__main__.py` for the command line. Add `agent/tests/test_tools.py` and extend `test_agent.py`.

- [ ] `backend/instructions.md` sets out the agent's job, the decision rules from the wording, the payout order, the $1,000 sign-off rule, the policy section to cite, and the instruction to refer when a required document is missing. It names no claim and no handler's decision.
- [x] The agent fetches its instructions from `GET /api/agent/instructions`; a test changes the served text and checks it reaches the system prompt.
- [x] Tools cover the claim, its policy, its customer and history, the plan, the company settings, the policy wording, `start`, `activity`, `decision` and `payment`. Each reads or writes only through the backend.
- [ ] `run(claim_id, thread_id)` starts the claim, works the claim through the tools, records a decision, attempts the payment, and returns the decision's explanation. It never reads `data/`.
- [x] Every tool writes one short activity step before returning.
- [x] A stub model test drives a full claim to `decided` through the real backend, including the blocked payment on an over-limit approval.
- [ ] `uv run -m agent CLM-1001` works one claim; `uv run -m agent` takes every `waiting` claim in queue order, printing the claim id, the decision, the payout and the reason for each.
- [ ] Running the no-argument command twice works nothing the second time, because no claims are waiting, and says so.
- [x] `uv run pytest -q` and `npm run check:python` pass; no test calls a model.
- [ ] With an OpenRouter key or the local model in `.env`, `uv run -m agent CLM-1001` records a decision that the dashboard will show. If neither is available, this one is checked with the stub instead.

## Phase 4: The queue and the claim page

Add `dashboard/src/api.ts` with the typed API client, `dashboard/src/format.ts` for the money format, components for the queue, the claim page and the activity, a small hash router so `#/claims/CLM-1001` deep-links, and `dashboard/src/styles.css` with the brand tokens. Add vitest tests for each part and `e2e/pilot.spec.ts`.

- [x] The queue lists every claim in queue order with its id, customer, type, amount claimed, submitted date and status, using the brand colors for the four statuses.
- [x] Status filters narrow the queue in the browser without another API call.
- [x] The claim page shows the customer's story, the claimed items with amounts, the documents with their text, the plan, the trip, the policy, the customer's earlier claims and the policy wording's relevant section.
- [x] The decision panel shows the outcome, the payout and the explanation once a decision exists, and the sign-off record once signed off.
- [x] The activity list shows the agent's steps with times, and polls every 2 seconds while the claim is in progress.
- [x] Money shows in US dollars with two decimals, such as `$1,250.00`.
- [x] `vitest run --root dashboard --coverage` passes with the existing 80% threshold.
- [x] `npx playwright test e2e/pilot.spec.ts` passes: the queue shows 25 claims, opening CLM-1001 shows its story and 4 documents, and the filters work.
- [x] I check the queue and the claim page in the browser with the Playwright MCP server, in light and dark, with no layout break at a phone width.

## Phase 5: Instructions and sign-off in the dashboard

- [x] `#/instructions` shows the instructions as read-only text, with no edit control and no save action, and states that it is the agent's current instruction set.
- [x] An `awaiting_sign_off` claim shows the handler's sign-off panel with a handler chosen from `GET /api/handlers`, the amount and the explanation.
- [x] Signing off asks for confirmation, calls the backend, and shows the claim as decided with the handler and the time.
- [x] A decided claim shows no sign-off panel, and a claim under the limit shows none.
- [x] The dashboard uses Instrument Sans, Instrument Serif where a quote or tagline appears, and JetBrains Mono for claim ids and amounts, from Google Fonts.
- [x] Light mode uses `#F0F4F5` pages with white panels; dark mode follows `prefers-color-scheme` with `#04232E` pages and black panels. All text meets the brand's contrast guidance.
- [x] `npx playwright test` passes, including a test that signs off an over-limit claim prepared through the API and sees it become decided.
- [x] I check both pages in the browser with the Playwright MCP server.

## Phase 6: Check the agent against the handlers' decisions

Add `agent/evaluate.py`, run with `uv run -m agent.evaluate`. It reads `data/evals/decisions.json`, works each claim through `run`, and compares the decision and the payout. The agent never sees the file: the comparison happens after `run` returns, in a module the agent does not import.

- [ ] The command prints one line per claim with the claim id, the handler's decision, the agent's decision, both payouts and whether each matched.
- [ ] It prints the number of decisions that match, the number of payouts that match and the totals, out of 25.
- [ ] It does not change the dashboard's queue data in a way that matters for the pilot; the run uses its own thread ids and the database can be reseeded.
- [ ] A unit test with a stub model and a temporary decisions file checks the matching and the totals without a model call.
- [ ] No test or agent module imports `agent.evaluate`, and `data/evals/` appears only in `agent/evaluate.py`.
- [ ] `docs/STATUS.md` lists the commands to run the backend, the dashboard, the agent on all claims and on one claim, the tests and the evaluation, and records what is built.
- [ ] `npm run check` passes in full from the repo root.
- [ ] Every criterion above is ticked, `docs/PLAN.md` reflects what was built, and each phase has its own commit.

## Open questions for your review

- The local Ollama setup in `.env` is not what `docs/TECH_STACK.md` describes. I plan to support it without changing the defaults. Say if you would rather run the pilot only on OpenRouter or only on the local model.
- The evaluation phase reads the handlers' decisions at run time. That is how the pilot checks accuracy, and it stays away from the agent's code and from the held-out set. Say if you would rather keep the evaluation for a later build.
- I plan to build the handler sign-off in the dashboard, because nothing else in the pilot can release a payment over $1,000. Say if the handlers should sign off outside the screens for now.
