# NIGHT WATCH

Backend-only submission for the RUET BYTE CITY AI Hackathon preliminary round. The service exposes exactly the two graded routes:

- `GET /health`
- `POST /decide`

The implementation follows `Night_Watch_Problem_Statement.pdf`, `Night_Watch_Rule_Language.pdf`, and the public `Night_Watch_Night_0.json` replay. No frontend, authentication flow, callback, or polling endpoint is included. FastAPI's documentation and OpenAPI routes are disabled.

## Stack

- Python 3.11+
- FastAPI 0.166.0 and Uvicorn 0.56.0
- `asyncio` per-session sequencing
- Pytest and HTTPX2 for verification
- In-memory isolated session state
- Docker, single Uvicorn worker

All monetary values use Python integers. There is no external model call, database, cache, or network dependency at runtime.

## Architecture

`app/main.py` owns the HTTP boundary and maps every contract error to the required JSON body. `nightwatch/validation.py` validates the envelope, event-specific fields, nested blocks, enums, timestamps, accounts, and rulesets without FastAPI's default 422 schema response. `nightwatch/engine.py` owns session isolation, ordered processing, ledger state, duplicates, holds, freezes, verdicts, and ruleset replacement. `nightwatch/rules.py` compiles the desk's English into a safe condition AST and evaluates it without `eval`. `nightwatch/facts.py` implements event facts, all built-ins, all 49 concrete official feature/window keywords, missing semantics, and all rule operators.

Each session has one asynchronous sequencer. Future events are buffered by `seq`; the first observed gap starts the monotonic `gap_timeout_ms` timer. Arrival of the required predecessor wakes the processor immediately. A timeout permanently skips all missing positions before the lowest buffered event. The single processor makes balance, hold, freeze, verdict, response-cache, and history changes atomic for that session. Different sessions progress independently.

Duplicate payloads are compared through deterministic canonical JSON. An identical duplicate, including an in-flight duplicate, receives the original status/body. A changed payload returns `409 PAYLOAD_MISMATCH`. A skipped sequence returns `409 STALE_SEQ`.

## Rule compiler

The compiler extracts the outcome (`APPROVE`, `HOLD`, or `DECLINE`), reason, optional freeze, and stop/continue flag. It maps the official semantic phrases to event fields, eight built-in facts, and all feature definitions. It supports strict typed comparisons, numeric boundaries (including negatives and large integers), quoted Unicode values, published enums in plain words, lists, `contains_any`, missing checks, all/any/not conditions, empty lists/groups, outcome-first wording, condition-first wording, disabled rules, priority/id ordering, and intentional undefined facts.

Rules compile to data-only AST nodes. Unknown facts evaluate as missing; arbitrary code is never generated or executed. Successful `RULES_UPDATE` atomically replaces the complete ruleset. A failed update consumes its sequence and returns the replayable `422 COMPILATION_FAILED` while retaining the prior ruleset. A failed `SESSION_START` still establishes accounts/config and uses its declared default with no compiled rules.

Every enabled rule's built-in/feature facts are snapshotted before ledger mutation, including stopped, unmatched, and condition-short-circuited rules. `event.*` fields are never echoed in `facts`. Disabled-only and unrelated facts are omitted; required missing facts are JSON `null`.

## Banking behavior

The pipeline is implemented in document order:

1. Salary and remittance credits always apply, including to frozen accounts.
2. Frozen source accounts decline money-out events.
3. Insufficient available funds decline.
4. The current ruleset evaluates.
5. Exhausted hourly HOLD capacity converts HOLD to APPROVE and replaces reasons with `HOLD_CAPACITY_EXCEEDED`.
6. A qualifying final decline freezes the account.
7. APPROVE debits; HOLD reserves; DECLINE has no money effect. Approved internal transfers credit immediately.

`FRAUD` releases an open reservation. `LEGIT` captures it without a second debit and credits a held internal recipient. Repeated/resolved/non-hold verdicts have no additional ledger effect. A FRAUD verdict on any processed transfer confirms that payee for later facts.

## Install and run

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

Health check:

```bash
curl http://127.0.0.1:8000/health
```

Expected response: `{"status":"ok"}`.

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The suite directly replays `Night_Watch_Night_0.json`, including its concurrent out-of-order wave, and compares every graded field. Explanation text is checked for presence but not exact wording, matching the specification. Independent tests cover all event types, 49 feature variants, built-ins, operators, validation errors, ordering, duplicates, rush-hour concurrency, ledger effects, internal transfers, verdicts, capacity, freezes, rules updates, compilation failure, and session isolation. See `TEST_REPORT.md` for the last verified run.

## Docker and deployment

```bash
docker build -t night-watch .
docker run --rm -e PORT=8000 -p 8000:8000 night-watch
```

Deploy the image or repository to a provider that supplies a public HTTPS URL. The included Docker command and `Procfile` bind to `0.0.0.0` and use `PORT`. Run exactly one worker: state is process-local. A shared transactional database/coordination layer would be required before increasing the worker count.

After deployment, rerun the Night 0 and concurrency tests against the public base URL and record the immutable deployed commit. No hosting account or credentials were supplied, so this workspace has been prepared but not publicly deployed.

## State design and limitations

In-memory state is the simplest design that provides atomic per-session processing within the contest's small, bounded simulated nights. It is fast and needs no external service. The tradeoff is that a process restart loses active nights and multiple workers would split state. Deployment must therefore use one stable worker for the evaluation window.

The rule compiler is deterministic and covers the published wording conventions and keyword table; it deliberately does not call an AI service at runtime. Natural language outside those conventions returns `COMPILATION_FAILED`. The official documents do not explicitly spell out a standalone multi-match aggregation algorithm; the implementation uses the supplemental acceptance criteria supplied with this project: strongest decision (`DECLINE > HOLD > APPROVE`) and ordered reason de-duplication.

An additional "Official Hackathon Rulebook" was requested but was not present in the supplied ZIP/workspace. The three supplied NIGHT WATCH files are therefore the authoritative sources used here.

## AI and external library disclosure

OpenAI Codex was used to read the supplied documents, implement and review the backend, and create/run the tests. Runtime libraries are FastAPI, Starlette (transitive), Pydantic (transitive), Uvicorn, and their declared dependencies. Development-only libraries are Pytest, pytest-asyncio, and HTTPX2. `pypdf` and Poppler were used during development to extract/render the official PDFs; they are not runtime dependencies. No external dataset, model API, SDK, or generated fraud rule is used by the deployed service.

## Submission preparation

Before submitting:

1. Create a new GitHub repository for this released problem and commit the workspace.
2. Deploy the exact commit to a stable HTTPS host with one worker.
3. Run `/health`, Night 0 replay, and concurrency checks against the public URL.
4. Record the public base URL, repository URL, and deployed commit hash.
5. Keep the service unchanged and online for the stricter organizer-required period.

The requirement traceability audit is in `REQUIREMENTS_CHECKLIST.md`. A concise explanation-video outline is in `SUBMISSION_CHECKLIST.md`.
