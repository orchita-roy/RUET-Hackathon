# NIGHT WATCH Requirements Checklist

Legend: `[x]` implemented and covered; `[!]` documented operational constraint/manual step.

## Source and API contract

- [x] All 17 problem-statement pages and all 16 rule-language pages extracted and visually reviewed.
- [x] Every Night 0 delivery, wave, status, body, and fact read directly by the integration test.
- [!] No separate Official Hackathon Rulebook was present in the supplied archive/workspace.
- [x] `GET /health` returns exactly HTTP 200 `{"status":"ok"}` (`app/main.py`, `tests/test_night0.py`).
- [x] `POST /decide` is the only decision route; docs/OpenAPI routes are disabled (`app/main.py`).
- [x] Manual JSON parsing prevents FastAPI default validation bodies (`app/main.py`).
- [x] No callbacks, polling, frontend, authentication, or unrelated API.

## Request schema and validation

- [x] All 15 event types and all envelope/event-specific blocks are validated (`nightwatch/validation.py`, `tests/test_event_types.py`).
- [x] Required versus nullable/optional fields, positive non-boolean integer amounts, enums, strict `+06:00` timestamps, nested fields, and unknown extra-field tolerance.
- [x] Money source accounts and INTERNAL recipients must exist; source account/customer ownership is checked.
- [x] 400 codes: `MALFORMED_JSON`, `MISSING_FIELD`, `INVALID_FIELD`, `UNKNOWN_TYPE`, `UNKNOWN_SESSION`, `UNKNOWN_ACCOUNT`.
- [x] 409 codes: `PAYLOAD_MISMATCH`, `STALE_SEQ`.
- [x] 422 `COMPILATION_FAILED` consumes/replays its sequence.
- [x] A 400 event changes no state and a corrected same-sequence event remains processable (`tests/test_validation.py`).

## Session state, ordering, concurrency, idempotency

- [x] Independent config, accounts, balance, rules, history, pending events, skipped sequences, responses, holds, freezes, capacity, and confirmed-fraud state per `session_id`.
- [x] Per-session single processor orders by `seq`, never `received_at`; feature time uses `ts`.
- [x] Future events buffer; monotonic gap timeout advances to the lowest buffered event.
- [x] Arrival of a predecessor wakes the gap wait immediately.
- [x] Multiple missing sequences are permanently skipped; late delivery is stale.
- [x] Concurrent identical duplicates share the original in-flight result and apply money once.
- [x] Canonical payload mismatch is type-aware and deterministic.
- [x] Thirty reversed concurrent requests and independent concurrent sessions are tested (`tests/test_engine.py`).
- [x] Process-local deployment is constrained to one worker (`Dockerfile`, `Procfile`, README).

## Rule compiler and evaluator

- [x] Data-only AST supports leaf, all, any, not, empty groups, and official stop/continue outcomes.
- [x] Condition-first/outcome-first forms, quoted Unicode/Bangla strings, negative/large integers, booleans, null, typed strings, lists, empty lists, and published enums.
- [x] All operators: `eq`, `neq`, `gt`, `gte`, `lt`, `lte`, `in`, `not_in`, `contains_any`, `is_missing`.
- [x] Strict types; booleans are not numbers; missing semantics include `neq`/`not_in`; Unicode NFC/lowercase substring behavior.
- [x] Disabled rules skipped; lower priority first; ID code-point tie-break; matching stop only; matched IDs preserved.
- [x] Strongest decision and ordered reason de-duplication follow the supplied supplemental acceptance criteria.
- [x] Default used only when no rule matches; freeze is separate and conditional.
- [x] Undefined facts compile as missing; no `eval`, arbitrary code, ID-based inference, or custom fraud heuristics.
- [x] Complete replacement on successful update; failed update preserves old rules; historical features span updates.

## Facts and all 49 official feature keywords (18 marks)

- [x] Event-field dotted lookup with null/absent as missing.
- [x] Built-ins: `account.balance`, `txn.hour`, `txn.geo_is_home`, `txn.amount_pct_of_monthly_avg`, `counterparty.is_new`, `counterparty.first_seen_days`, `counterparty.confirmed_fraud`, `counterparty.mins_since_beneficiary_add`.
- [x] Count/distinct features: agents, bills, card counts, cash counts, payee senders/payers, customer amount, device big/fail/people/devices, failed logins, outgoing counts, small card.
- [x] Sum/max/latest/minutes-since features and every allowed parameterized window.
- [x] Inclusive windows, current-event inclusion/exclusion, grouping keys, filters, distinctness, floor minutes, and missing/zero behavior.
- [x] Rules introduced after update read complete earlier history.
- [x] All enabled-rule built-ins/features are snapshotted before ledger mutation, including unmatched/stopped/short-circuited rules.
- [x] `event.*` fields and disabled-only/unrelated facts are excluded from response facts; required missing values become null.
- [x] Registry and independent expected-value tests cover all concrete official feature names (`tests/test_features.py`, `tests/test_facts.py`).

## Banking, consequences, and ledger

- [x] Incoming salary/remittance always credit, even when frozen.
- [x] Pipeline order: incoming, frozen, funds, rules, capacity, freeze, apply/store.
- [x] APPROVE debit and immediate INTERNAL credit; HOLD reserve; DECLINE no balance change.
- [x] Available `balance_after` returned for every money event; integer arithmetic only.
- [x] Hourly Dhaka capacity; only final holds consume; capacity never restored; overflow converts to APPROVE/system reason while preserving matched rules.
- [x] FRAUD releases open hold; LEGIT captures once and credits held INTERNAL recipient.
- [x] Repeated/non-hold/future/skipped verdicts have no money effect.
- [x] FRAUD on a processed transfer confirms its payee regardless of original decision.
- [x] Freeze only on final DECLINE with a matched freezing DECLINE rule; later money-out blocked and money-in allowed.

## Response contract

- [x] Non-money ACK is exactly the four required fields.
- [x] Money fields, reason capitalization/order, matched rules, actions, balance, facts, and explanation populated by pipeline position.
- [x] Explanations are present and faithful but deliberately not exact-string tested because the document says they are unscored.
- [x] Duplicate replay returns the originally stored complete body/status after later state/rule changes.

## Nine-dimension scoring audit

1. [x] Facts & features (18): full registry, built-ins, missing/strict semantics, independent tests.
2. [x] Rule engine (14): deterministic compiler/AST, operators, ordering, stops, defaults, replacements.
3. [x] Concurrency (12): atomic per-session processor, concurrent balance and 30-request tests.
4. [x] Out-of-order (12): buffering, immediate wake, timeout skip, multiple gaps, stale late events.
5. [x] Consequences/Taka (12): rule-accurate decisions, holds/declines, verdict/fraud follow-on state.
6. [x] Ledger (10): credits/debits/reservations/internal transfers/frozen and insufficient pipelines.
7. [x] Idempotency (9): stored and in-flight duplicates, mismatch, compilation replay, one money effect.
8. [x] Validation (7): every official error family and stateless 400 correction path.
9. [x] Isolation (6): independent concurrent sessions and all state scoped by session.

## Deployment and submission

- [x] Pinned dependencies, `.gitignore`, `.dockerignore`, `.env.example`, Dockerfile, Procfile.
- [x] `0.0.0.0`, provider `PORT`, single worker, no runtime downloads/secrets.
- [x] README documents architecture, compiler, facts, state, tests, deployment, AI and libraries, limitations.
- [!] Public HTTPS deployment, GitHub repository creation, organizer access, deployed commit recording, and form/video submission require the team's external accounts.
