# Test Report

This report is updated from executed commands; it does not claim a hidden-grader score.

## Environment

- Date: 10 December 2026 (Asia/Dhaka)
- Local interpreter: CPython 3.14.3
- Deployment baseline: Python 3.12 slim Docker image
- Framework: FastAPI 0.166.0, Uvicorn 0.56.0

## Verification scope

- Official Night 0 JSON replay through the real ASGI application, including the concurrent `order: [4, 3]` wave.
- Exact status and every graded response field; explanation presence/faithfulness rather than exact wording.
- All official operators, typed/missing behavior, Unicode NFC, lists, nested sample grouping, enums, unknown facts, and compilation failure.
- All eight built-ins and all 49 concrete official historical feature keywords/window variants.
- Every event type and both money directions.
- All documented 400/409/422 behaviors, corrected invalid sequence, unknown accounts, nullable fields.
- Duplicate/mismatch/stale behavior, immediate predecessor wake, multiple gaps, 30-request reversed rush, and session isolation.
- Ledger, insufficient/frozen pipeline, HOLD capacity, internal transfers, analyst verdict release/capture, repeated verdict, confirmed fraud, and freeze.

## Last run

- Command: `python -m pytest -q`
- Result: **31 passed, 0 failed**
- Pytest wall time: **0.46 seconds**
- Night 0: passed all graded status/body/fact comparisons with the real concurrent out-of-order wave.
- Rush test: 30 reversed concurrent requests completed under the test's 2-second ceiling with the correct final balance.
- Live Uvicorn smoke test: `GET /health` returned HTTP 200 `{"status":"ok"}` and Night 0 `SESSION_START` sent to `POST /decide` returned the exact ACK.
- Syntax/import check: `python -m compileall -q app nightwatch tests` passed.

## Deployment status

Deployment files are present and local code is testable. No public hosting credentials or target were supplied, so no public HTTPS deployment or post-deploy test has been claimed.
Docker was not installed on the local machine, so the image definition was reviewed but not locally built.

## Known constraints

- In-memory state requires one stable worker and is lost on process restart.
- No separate official participant rulebook was present in the supplied files.
- The deterministic compiler intentionally rejects wording outside the published conventions rather than guessing.
- The official PDFs do not independently state a standalone multiple-match decision/reason aggregation formula; the supplied supplemental acceptance criteria were used and documented in the README.
