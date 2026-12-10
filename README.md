# NIGHT WATCH

### Banking Fraud Detection & Dynamic Rule Engine

## About the Project

We built NIGHT WATCH for the preliminary round of the RUET BYTE CITY AI Hackathon. Our goal was to develop a backend service that processes banking events and makes transaction decisions based on changing fraud detection rules.

Instead of relying on fixed fraud detection logic, our system accepts rules written in English, converts them into structured conditions, and evaluates incoming transactions using those rules and previous banking events.

One of the main challenges was maintaining correct account balances and transaction history when multiple requests arrive concurrently or in the wrong order. We addressed this through asynchronous event processing, sequence management, and independent banking sessions.

Since the problem requires a backend API, we focused on backend development, testing, and deployment rather than building a frontend.

## Live API and Project Links

| Resource | Link |
|---|---|
| Public API Base URL | https://web-production-162e56b1.up.railway.app |
| Health Endpoint | [GET /health](https://web-production-162e56b1.up.railway.app/health) |
| Decision Endpoint | [POST /decide](https://web-production-162e56b1.up.railway.app/decide) |
| GitHub Repository | [Source Code](https://github.com/orchita-roy/RUET-Hackathon) |
| Problem Statement | [View PDF](https://github.com/orchita-roy/RUET-Hackathon/blob/main/Night_Watch_Problem_Statement.pdf) |
| Rule Language | [View PDF](https://github.com/orchita-roy/RUET-Hackathon/blob/main/Night_Watch_Rule_Language.pdf) |
| Public Test Dataset | [Night 0 JSON](https://github.com/orchita-roy/RUET-Hackathon/blob/main/Night_Watch_Night_0.json) |
| Automated Tests | [Test Files](https://github.com/orchita-roy/RUET-Hackathon/tree/main/tests) |
| Test Report | [View Report](https://github.com/orchita-roy/RUET-Hackathon/blob/main/TEST_REPORT.md) |
| Requirements Checklist | [View Checklist](https://github.com/orchita-roy/RUET-Hackathon/blob/main/REQUIREMENTS_CHECKLIST.md) |
| Submission Checklist | [View Checklist](https://github.com/orchita-roy/RUET-Hackathon/blob/main/SUBMISSION_CHECKLIST.md) |

The base URL intentionally does not display a webpage because this is a backend-only project.

To check whether the API is running, open the `/health` endpoint. The `/decide` endpoint requires a POST request containing a valid JSON event.

Swagger, ReDoc, and OpenAPI routes are intentionally disabled.

## Quick Start

To check the deployed backend, visit:

https://web-production-162e56b1.up.railway.app/health

Expected response:

```json
{
  "status": "ok"
}
```

To run the project locally:

```bash
git clone https://github.com/orchita-roy/RUET-Hackathon.git
cd RUET-Hackathon
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

To run all automated tests:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

To test the deployed API using the public Night 0 dataset:

```bash
python app/live_test.py
```

Detailed setup and usage instructions are provided below.

## Main Features

Our system supports:

- REST API-based banking event processing.
- Natural-language fraud rule compilation.
- Dynamic ruleset updates without restarting the server.
- Eight built-in facts and 49 historical feature/window variants.
- Transaction approval, rejection, and HOLD decisions.
- Explainable transaction decisions.
- Account balance and ledger management.
- Concurrent request processing.
- Out-of-order event handling.
- Sequence gap timeout management.
- Duplicate request detection.
- Idempotent response caching.
- Independent banking sessions.
- Account freezing.
- HOLD reservations and analyst verdicts.
- Confirmed fraudulent counterparty tracking.
- Internal transfers, salary credits, and remittances.
- JSON request validation and structured error handling.
- Automated unit and integration testing.
- Docker deployment configuration.
- Public HTTPS deployment through Railway.

## Technology Stack

We chose Python and FastAPI to keep the backend relatively simple while supporting asynchronous request processing.

| Component | Technology |
|---|---|
| Programming Language | Python |
| Deployment Environment | Python 3.12 |
| Backend Framework | FastAPI 0.166.0 |
| ASGI Server | Uvicorn 0.56.0 |
| Concurrency | Python asyncio |
| State Management | In-memory session state |
| Rule Representation | Abstract Syntax Tree (AST) |
| Testing | Pytest, pytest-asyncio, HTTPX2 |
| Containerization | Docker |
| Cloud Hosting | Railway |
| Version Control | Git |
| Repository Hosting | GitHub |
| AI Development Assistance | OpenAI Codex and ChatGPT |

The application does not require an external database, cache service, or external AI API at runtime.

Dependencies are listed in:

- [requirements.txt](https://github.com/orchita-roy/RUET-Hackathon/blob/main/requirements.txt)
- [requirements-dev.txt](https://github.com/orchita-roy/RUET-Hackathon/blob/main/requirements-dev.txt)

## Project Structure

```text
RUET-Hackathon/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   └── live_test.py
│
├── nightwatch/
│   ├── __init__.py
│   ├── engine.py
│   ├── errors.py
│   ├── facts.py
│   ├── rules.py
│   └── validation.py
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_banking.py
│   ├── test_engine.py
│   ├── test_event_types.py
│   ├── test_facts.py
│   ├── test_features.py
│   ├── test_night0.py
│   ├── test_rules.py
│   └── test_validation.py
│
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── Procfile
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
├── Night_Watch_Night_0.json
├── Night_Watch_Problem_Statement.pdf
├── Night_Watch_Rule_Language.pdf
├── REQUIREMENTS_CHECKLIST.md
├── SUBMISSION_CHECKLIST.md
├── TEST_REPORT.md
└── README.md
```

### Files and Their Responsibilities

| File | Purpose |
|---|---|
| app/__init__.py | Python package initialization |
| app/main.py | Defines the FastAPI endpoints and handles HTTP requests |
| app/live_test.py | Tests the deployed API using the public Night 0 dataset |
| nightwatch/__init__.py | Initializes the core backend package |
| nightwatch/engine.py | Manages sessions, event ordering, banking state, balances, and decisions |
| nightwatch/errors.py | Defines application-specific errors |
| nightwatch/facts.py | Calculates built-in facts and historical risk features |
| nightwatch/rules.py | Compiles and evaluates English-language fraud rules |
| nightwatch/validation.py | Validates incoming JSON events |
| tests/__init__.py | Initializes the test package |
| tests/conftest.py | Provides shared pytest configuration and fixtures |
| tests/test_banking.py | Tests banking operations and financial state |
| tests/test_engine.py | Tests the event-processing engine |
| tests/test_event_types.py | Tests supported banking event types |
| tests/test_facts.py | Tests fact calculation |
| tests/test_features.py | Tests historical feature calculations |
| tests/test_night0.py | Tests the official public Night 0 replay |
| tests/test_rules.py | Tests rule compilation and evaluation |
| tests/test_validation.py | Tests input validation |
| requirements.txt | Runtime dependencies |
| requirements-dev.txt | Development and testing dependencies |
| pytest.ini | Pytest configuration |
| Dockerfile | Container build and startup configuration |
| Procfile | Application startup command |
| .dockerignore | Excludes unnecessary files from the Docker build |
| .gitignore | Excludes unnecessary local files from Git |
| .env.example | Example environment configuration |
| Night_Watch_Night_0.json | Official public test dataset |
| Night_Watch_Problem_Statement.pdf | Official problem statement |
| Night_Watch_Rule_Language.pdf | Official rule language specification |
| REQUIREMENTS_CHECKLIST.md | Requirement coverage documentation |
| SUBMISSION_CHECKLIST.md | Submission preparation documentation |
| TEST_REPORT.md | Development and testing report |
| README.md | Project documentation and usage instructions |

### Core Source Code

- [API Implementation](https://github.com/orchita-roy/RUET-Hackathon/blob/main/app/main.py)
- [Banking Engine](https://github.com/orchita-roy/RUET-Hackathon/blob/main/nightwatch/engine.py)
- [Rule Compiler](https://github.com/orchita-roy/RUET-Hackathon/blob/main/nightwatch/rules.py)
- [Feature Engine](https://github.com/orchita-roy/RUET-Hackathon/blob/main/nightwatch/facts.py)
- [Request Validation](https://github.com/orchita-roy/RUET-Hackathon/blob/main/nightwatch/validation.py)
- [Error Handling](https://github.com/orchita-roy/RUET-Hackathon/blob/main/nightwatch/errors.py)
- [Automated Test Suite](https://github.com/orchita-roy/RUET-Hackathon/tree/main/tests)

## System Architecture

The following diagram gives an overview of how the backend components work together.

```mermaid
flowchart TD
    A[Client or Automated Grader] --> B[FastAPI REST API]
    B --> C[Request Validation]
    C --> D[Session Manager]
    D --> E[Duplicate and Sequence Handling]
    E --> F[Event Processor]
    F --> G[Rule Compiler and Updates]
    F --> H[Historical Feature Engine]
    G --> I[Active Ruleset]
    I --> J[Rule Evaluator]
    H --> J
    J --> K[Banking Ledger]
    F --> K
    K --> L[Response Cache]
    L --> M[JSON Response]
```

### How a Request Is Processed

When a request arrives, the API first checks whether the JSON contains the required fields and valid values.

The request is then associated with its banking session. The session manager checks for duplicate events and makes sure that events are processed in the correct sequence.

Depending on the event type, the engine records customer activity, updates the active ruleset, or calculates the historical facts required to evaluate a transaction.

For monetary events, the banking ledger applies the appropriate financial effect. The final response is cached and returned to the client.

This approach helps prevent inconsistent account balances and repeated processing when requests arrive concurrently.

## Installation and Local Setup

You can use the deployed API directly without installing anything. However, if you want to run or modify the backend locally, follow the steps below.

### Prerequisites

- Python 3.11 or a newer compatible version. Python 3.12 is recommended.
- Git.
- Internet connection for installing dependencies.
- A terminal or command prompt.

Useful download links:

- [Python](https://www.python.org/downloads/)
- [Git](https://git-scm.com/downloads)
- [VS Code](https://code.visualstudio.com/download)

VS Code is optional.

### Step 1: Clone the Repository

```bash
git clone https://github.com/orchita-roy/RUET-Hackathon.git
cd RUET-Hackathon
```

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
```

### Step 3: Activate the Virtual Environment

Windows Command Prompt:

```cmd
.venv\Scripts\activate.bat
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Windows Git Bash:

```bash
source .venv/Scripts/activate
```

Linux or macOS:

```bash
source .venv/bin/activate
```

### Step 4: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

No database installation or API key is required.

### Step 5: Start the Backend

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

Once the server starts, the local endpoints will be available at:

| Endpoint | URL |
|---|---|
| Health | http://127.0.0.1:8000/health |
| Decision | http://127.0.0.1:8000/decide |

Keep the terminal running while testing the local API.

Press Ctrl+C to stop the server.

## API Documentation

The backend exposes the two endpoints required by the competition problem.

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Checks whether the application is ready |
| POST | /decide | Processes a banking event |

**Public Base URL**

https://web-production-162e56b1.up.railway.app

**Local Base URL**

http://127.0.0.1:8000

### GET /health

This endpoint checks whether the backend is available.

Live endpoint:

https://web-production-162e56b1.up.railway.app/health

You can open the link in a browser or execute:

```bash
curl -i https://web-production-162e56b1.up.railway.app/health
```

Expected status: HTTP 200 OK.

Expected response:

```json
{
  "status": "ok"
}
```

For local testing:

```bash
curl -i http://127.0.0.1:8000/health
```

### POST /decide

This is the main endpoint of NIGHT WATCH. It accepts individual banking events and returns the corresponding processing result.

Request URL:

```text
https://web-production-162e56b1.up.railway.app/decide
```

HTTP method:

```text
POST
```

Request header:

```text
Content-Type: application/json
```

Each event contains the following common fields:

| Field | Description |
|---|---|
| session_id | Identifies the banking session |
| seq | Event sequence number |
| received_at | Event delivery timestamp |
| ts | Banking event timestamp |
| type | Banking event type |

Additional required fields depend on the event type.

The complete event schema is available in the [official problem statement](https://github.com/orchita-roy/RUET-Hackathon/blob/main/Night_Watch_Problem_Statement.pdf).

### Quick POST Validation Test

To check whether the POST endpoint is accessible, send an empty JSON object.

```bash
curl -i -X POST "https://web-production-162e56b1.up.railway.app/decide" -H "Content-Type: application/json" -d "{}"
```

Expected HTTP status:

```text
400 Bad Request
```

Expected response:

```json
{
  "error": "MISSING_FIELD"
}
```

This is an expected validation response. It confirms that the POST endpoint is reachable and rejects incomplete requests.

## Sending a Valid Banking Event

Before processing transactions, a banking session must be initialized using a SESSION_START event.

The following example is based on the public Night 0 dataset.

```json
{
  "session_id": "DEMO-001",
  "seq": 1,
  "received_at": "2026-12-10T22:30:00+06:00",
  "ts": "2026-12-10T22:30:00+06:00",
  "type": "SESSION_START",
  "config": {
    "night_start": "2026-12-10T22:30:00+06:00",
    "night_end": "2026-12-11T04:00:00+06:00",
    "hold_capacity_per_hour": 5,
    "gap_timeout_ms": 1500,
    "accounts": [
      {
        "account_id": "A-113",
        "customer_id": "C-113",
        "balance": 80000
      }
    ],
    "rules": {
      "version": "R-1",
      "default": {
        "decision": "APPROVE",
        "reason": "NONE"
      },
      "rules": [
        {
          "id": "R-ATO-02",
          "priority": 10,
          "enabled": true,
          "text": "If the customer's SIM was swapped 60 minutes ago or less, and it's a transfer to a payee they have never paid before, and on top of both of those either the amount is 50000 Taka or more or the account has already sent 1 or more outgoing payments (transfers, MFS cash-outs, card payments or bill payments) in the 10 minutes before this one, then decline it as an account takeover, freeze the account, and don't check any further rules."
        }
      ]
    }
  }
}
```

Expected response:

```json
{
  "decision": "ACK",
  "reason_codes": ["NONE"],
  "matched_rules": [],
  "actions": []
}
```

To send this request from a terminal, save the JSON as `session_start.json` and run:

```bash
curl -i -X POST "https://web-production-162e56b1.up.railway.app/decide" -H "Content-Type: application/json" -d "@session_start.json"
```

After receiving the ACK response, additional events can be sent using the same session ID and appropriate sequence numbers.

Use a fresh session ID when starting a new independent demonstration.

The complete public event sequence is available here:

- [View Night 0 Dataset](https://github.com/orchita-roy/RUET-Hackathon/blob/main/Night_Watch_Night_0.json)
- [Raw JSON Dataset](https://raw.githubusercontent.com/orchita-roy/RUET-Hackathon/main/Night_Watch_Night_0.json)

Send only the individual event object from each delivery, rather than sending the entire dataset as one request.

## Testing with Postman

Postman can be used to interact with the API without writing a separate client application.

Download Postman:

https://www.postman.com/downloads/

### Health Endpoint

1. Open Postman.
2. Create a new HTTP request.
3. Select GET.
4. Enter the following URL:

```text
https://web-production-162e56b1.up.railway.app/health
```

5. Click Send.

Expected response:

```json
{
  "status": "ok"
}
```

### Decision Endpoint

1. Create a new HTTP request.
2. Select POST.
3. Enter:

```text
https://web-production-162e56b1.up.railway.app/decide
```

4. Open the Headers tab.
5. Set Content-Type to application/json.
6. Open the Body tab.
7. Select raw and JSON.
8. Paste the SESSION_START example.
9. Click Send.

You should receive the ACK response.

After initializing the session, you can send other banking events using the same session ID.

For the concurrent out-of-order delivery wave, use the Python live testing script instead of sending each request sequentially.

## Supported Banking Events

| Event Type | Description |
|---|---|
| SESSION_START | Initializes a banking session |
| SESSION_END | Ends a banking session |
| RULES_UPDATE | Replaces the active fraud rules |
| LOGIN | Records a login attempt |
| DEVICE_CHANGE | Records a device change |
| SIM_SWAP | Records a SIM replacement |
| PASSWORD_RESET | Records a password reset |
| BENEFICIARY_ADD | Records a beneficiary addition |
| TRANSFER | Processes a money transfer |
| MFS_CASHOUT | Processes a mobile financial service cash-out |
| CARD_TXN | Processes a card transaction |
| BILL_PAY | Processes a bill payment |
| SALARY_CREDIT | Credits salary to an account |
| REMITTANCE_IN | Credits incoming remittance |
| ANALYST_VERDICT | Processes a fraud review verdict |

## Understanding Transaction Decisions

The system returns different decisions depending on the event type, active rules, historical facts, and banking state.

| Decision | Meaning |
|---|---|
| APPROVE | Allow the transaction |
| HOLD | Reserve funds for further review |
| DECLINE | Reject the transaction |
| ACK | Acknowledge a non-monetary event |

Below is the expected response for sequence 6 of the public Night 0 dataset after its preceding events have been processed.

```json
{
  "decision": "HOLD",
  "reason_codes": ["ACCOUNT_TAKEOVER"],
  "matched_rules": ["R-ATO-03"],
  "actions": [],
  "balance_after": 65000,
  "facts": {
    "f.mins_since_sim_swap": 15,
    "counterparty.is_new": true,
    "f.out_count_10m": 0,
    "f.failed_logins_45m": 2
  },
  "explanation": "HOLD by R-ATO-03 (ACCOUNT_TAKEOVER); facts: f.mins_since_sim_swap=15, counterparty.is_new=true, f.out_count_10m=0, f.failed_logins_45m=2."
}
```

In this example, the customer recently changed their SIM and had two failed login attempts within the relevant time window.

The system identifies a possible account takeover and places the 15,000 Taka transaction on HOLD.

The available balance changes from 80,000 to 65,000 Taka.

### Response Fields

| Field | Description |
|---|---|
| decision | Final transaction or event decision |
| reason_codes | Reasons associated with the decision |
| matched_rules | IDs of the matching rules |
| actions | Additional actions required |
| balance_after | Available balance after the monetary event |
| facts | Calculated facts and historical features |
| explanation | Human-readable explanation |

The exact explanation wording may differ from the example while still describing the same decision and facts.

## Natural-Language Rule Compiler

One of the most important parts of our project is the natural-language rule compiler.

Rather than hard-coding individual fraud policies, we developed a deterministic compiler that converts supported English rule descriptions into an Abstract Syntax Tree (AST).

The compiler extracts:

- Rule conditions.
- Transaction decision.
- Reason code.
- Optional account-freezing instructions.
- Stop or continue behavior.

Supported comparison operators include:

| Operator | Meaning |
|---|---|
| eq | Equal to |
| neq | Not equal to |
| gt | Greater than |
| gte | Greater than or equal to |
| lt | Less than |
| lte | Less than or equal to |
| in | Membership in a list |
| not_in | Non-membership in a list |
| contains_any | Contains any specified substring |
| is_missing | Checks for missing information |

The compiler also supports logical groups such as all, any, and not, together with nested conditions, numerical thresholds, Unicode values, lists, disabled rules, and the wording conventions described in the official rule language.

Rules are evaluated according to priority and rule ID.

Compiled rules are represented as structured data instead of executable Python code. The application does not use `eval` or depend on an external AI service during runtime.

Source code:

[nightwatch/rules.py](https://github.com/orchita-roy/RUET-Hackathon/blob/main/nightwatch/rules.py)

## Dynamic Ruleset Updates

The RULES_UPDATE event allows new fraud detection policies to take effect during an active banking session.

A successful update replaces the existing ruleset atomically. Previously processed event history remains available for feature calculation.

If compilation fails, the API returns HTTP 422:

```json
{
  "error": "COMPILATION_FAILED"
}
```

For a failed RULES_UPDATE, the previous ruleset remains active. The failed response is cached and its sequence position is consumed.

If the initial SESSION_START ruleset fails to compile, the session is established with the specified fallback default and no compiled rules.

## Facts and Historical Features

A fraud decision often depends on previous activity rather than only the current transaction.

For example, a recent SIM swap combined with several failed login attempts may make an outgoing transaction suspicious.

Our feature engine calculates the required information from previously processed banking events.

The implementation covers eight built-in facts and 49 concrete historical feature/window variants.

Examples include:

```text
account.balance
txn.hour
txn.geo_is_home
txn.amount_pct_of_monthly_avg
counterparty.is_new
counterparty.first_seen_days
counterparty.confirmed_fraud
counterparty.mins_since_beneficiary_add
f.mins_since_sim_swap
f.out_count_10m
f.failed_logins_45m
```

Historical calculations use event timestamps rather than the HTTP request arrival time.

The engine calculates relevant facts before applying the current event's financial effects. Facts referenced by enabled rules are included even if those rules do not match or are not reached due to stop behavior.

Required missing facts are represented as JSON null.

Event fields are not echoed as calculated facts, and facts referenced exclusively by disabled rules are omitted.

For the complete feature definitions:

[Official Rule Language](https://github.com/orchita-roy/RUET-Hackathon/blob/main/Night_Watch_Rule_Language.pdf)

Implementation:

[nightwatch/facts.py](https://github.com/orchita-roy/RUET-Hackathon/blob/main/nightwatch/facts.py)

## Concurrency and Event Ordering

Handling concurrent and out-of-order requests was an important part of this project.

A banking event with sequence number 4 may arrive before sequence number 3. Processing these events immediately in arrival order could produce incorrect balances and transaction history.

We handled this by using a separate asynchronous sequencer for each banking session.

When a future event arrives, it is buffered while the engine waits for the missing predecessor. If that predecessor arrives within the configured gap timeout, both events are processed in the correct sequence.

If the timeout expires, the missing positions are permanently skipped according to the specification.

The timeout is measured using a monotonic clock.

Different banking sessions can progress independently without sharing balances, rules, or customer history.

## Duplicate Requests and Idempotency

A banking API should not apply the same monetary transaction twice simply because a client retries a request.

Our engine stores the original payload and response for each accepted event sequence.

Duplicate payloads are compared using deterministic canonical JSON.

If an identical request is submitted again, the original response is returned without applying the financial effect a second time.

If the same sequence is submitted with a different payload, the application returns HTTP 409:

```json
{
  "error": "PAYLOAD_MISMATCH"
}
```

If an event arrives after its sequence has been permanently skipped, the application returns HTTP 409:

```json
{
  "error": "STALE_SEQ"
}
```

The same mechanism also protects against duplicate financial effects from concurrent identical requests.

## Banking Ledger and State Management

We chose in-memory state management instead of introducing an external database.

Each banking session maintains its own:

- Accounts and customer relationships.
- Available account balances.
- Active fraud rules.
- Processed event history.
- Pending events.
- Cached responses.
- Held transactions.
- Frozen accounts.
- Hourly HOLD capacity.
- Confirmed fraudulent counterparties.

This keeps the application lightweight and avoids external database dependencies.

The trade-off is that active session state is lost when the application process restarts. Because of this, the deployed backend uses one Uvicorn worker and one Railway replica.

### Banking Processing Order

The engine follows the banking processing order described in the problem statement:

1. Apply incoming salary and remittance credits.
2. Reject outgoing payments from frozen accounts.
3. Check available funds.
4. Evaluate the active fraud rules.
5. Apply HOLD capacity restrictions.
6. Freeze the account when required by the final decision.
7. Apply the final financial effect.

### Financial Effects

| Decision | Effect |
|---|---|
| APPROVE | Applies the permitted transaction |
| HOLD | Reserves outgoing funds |
| DECLINE | Rejects the outgoing transaction without deducting funds |
| ACK | Acknowledges the non-money event |

Approved internal transfers debit the sender and immediately credit the recipient.

Held internal transfers credit the recipient only when the reservation is captured following the appropriate analyst verdict.

Salary and remittance credits are applied even if the receiving account is frozen.

All monetary values use integer arithmetic.

### HOLD Capacity

The engine tracks the configured number of permitted HOLD decisions per hour.

When the hourly capacity is exhausted, a subsequent HOLD decision is converted to APPROVE with the HOLD_CAPACITY_EXCEEDED reason, according to the problem specification.

### Analyst Verdicts

Held transactions can be resolved through ANALYST_VERDICT events.

- FRAUD releases the reserved amount.
- LEGIT captures the reservation without deducting the funds a second time.

Repeated verdicts do not cause repeated financial effects.

FRAUD verdicts on processed transfers also update confirmed fraudulent counterparty information for future decisions.

### Account Freezing

A qualifying fraud rule can freeze an account when the final decision is DECLINE.

Further outgoing payments from a frozen account are rejected. Incoming salary and remittance credits can still be processed.

Freeze state remains isolated within its banking session.

## Error Handling

The application uses structured error responses instead of relying on FastAPI's default schema validation responses.

Common examples include:

| HTTP Status | Error Code |
|---|---|
| 400 | MALFORMED_JSON |
| 400 | MISSING_FIELD |
| 409 | PAYLOAD_MISMATCH |
| 409 | STALE_SEQ |
| 422 | COMPILATION_FAILED |

Example response:

```json
{
  "error": "MISSING_FIELD"
}
```

The complete error behavior is defined by the official problem specification and the following implementation files:

- [validation.py](https://github.com/orchita-roy/RUET-Hackathon/blob/main/nightwatch/validation.py)
- [errors.py](https://github.com/orchita-roy/RUET-Hackathon/blob/main/nightwatch/errors.py)
- [engine.py](https://github.com/orchita-roy/RUET-Hackathon/blob/main/nightwatch/engine.py)

## Automated Testing

We tested the backend locally before deploying it to Railway.

Install development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Run the complete test suite:

```bash
python -m pytest -q
```

Run the public Night 0 tests separately:

```bash
python -m pytest -q tests/test_night0.py
```

Run individual test files when necessary:

```bash
python -m pytest -q tests/test_banking.py
python -m pytest -q tests/test_engine.py
python -m pytest -q tests/test_event_types.py
python -m pytest -q tests/test_facts.py
python -m pytest -q tests/test_features.py
python -m pytest -q tests/test_rules.py
python -m pytest -q tests/test_validation.py
```

### Test Coverage

The automated tests cover request validation, supported event types, rule compilation, rule operators, historical features, missing values, ruleset updates, compilation failures, duplicate requests, concurrent deliveries, out-of-order events, sequence gaps, account balances, HOLD reservations, internal transfers, analyst verdicts, account freezing, and independent banking sessions.

More details:

- [Automated Tests](https://github.com/orchita-roy/RUET-Hackathon/tree/main/tests)
- [Test Report](https://github.com/orchita-roy/RUET-Hackathon/blob/main/TEST_REPORT.md)
- [Requirements Checklist](https://github.com/orchita-roy/RUET-Hackathon/blob/main/REQUIREMENTS_CHECKLIST.md)

## Live API Testing

After deploying the backend, we created a separate Python script to test the public API directly.

The script is located at:

```text
app/live_test.py
```

It reads the official `Night_Watch_Night_0.json` dataset, sends individual banking events to the Railway API, and compares the actual HTTP status and response fields against the expected results.

The script also creates a unique session ID for each test run to avoid conflicts with previous sessions.

It uses Python's standard library, so no additional testing package is required.

### Running the Live Test

Open a terminal from the repository root and execute:

```bash
python app/live_test.py
```

The script sends requests to:

```text
https://web-production-162e56b1.up.railway.app/decide
```

The dataset contains the following seven event deliveries:

| Sequence | Event |
|---|---|
| 1 | SESSION_START |
| 2 | LOGIN |
| 3 | LOGIN |
| 4 | SIM_SWAP |
| 5 | RULES_UPDATE |
| 6 | TRANSFER |
| 7 | SESSION_END |

The out-of-order delivery wave is submitted concurrently using the order defined in the dataset. Actual network arrival order may vary.

The expected response fields are compared against the actual response. Explanation text is checked for presence rather than exact wording.

Expected summary:

```text
PASSED: 7/7
FAILED: 0
```

### Testing a Local or Separate Deployment

To test another instance, change the base URL in the live testing script to the appropriate server address.

For a local server:

```python
BASE_URL = "http://127.0.0.1:8000"
```

Make sure the local backend is running before executing the script.

### Standalone Replay Example

If the live testing script is unavailable, the following Python example can be saved as `app/live_test.py`.

```python
import json
import time
import uuid
import urllib.request
import urllib.error
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

BASE_URL = "https://web-production-162e56b1.up.railway.app"

ROOT = Path(__file__).resolve().parent.parent

with open(
    ROOT / "Night_Watch_Night_0.json",
    encoding="utf-8"
) as f:
    data = json.load(f)

session_id = "LIVE-" + uuid.uuid4().hex[:12]


def test_event(delivery):
    event = delivery["event"].copy()
    event["session_id"] = session_id

    request = urllib.request.Request(
        BASE_URL + "/decide",
        data=json.dumps(event).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    start = time.monotonic()

    try:
        with urllib.request.urlopen(
            request, timeout=8
        ) as response:
            status = response.status
            actual = json.loads(response.read())

    except urllib.error.HTTPError as error:
        status = error.code
        actual = json.loads(error.read())

    except (urllib.error.URLError, TimeoutError) as error:
        print(f"SEQ {event['seq']} | FAIL | {error}")
        return False

    elapsed = time.monotonic() - start

    expected = delivery["body"].copy()
    actual_check = actual.copy()

    explanation_ok = True

    if "explanation" in expected:
        explanation_ok = bool(
            actual_check.pop("explanation", None)
        )
        expected.pop("explanation")

    passed = (
        status == delivery["status"]
        and actual_check == expected
        and explanation_ok
    )

    print(
        f"SEQ {event['seq']} | {event['type']} | "
        f"{'PASS' if passed else 'FAIL'} | "
        f"{elapsed:.3f}s"
    )

    if not passed:
        print("Expected:", expected)
        print("Actual:", actual)

    return passed


results = []
deliveries = data["deliveries"]
i = 0

while i < len(deliveries):
    delivery = deliveries[i]

    if delivery["wave"] == "ooo":
        block = delivery["block"]
        group = []

        while (
            i < len(deliveries)
            and deliveries[i].get("block") == block
        ):
            group.append(deliveries[i])
            i += 1

        order = data["waves"][block]["order"]

        by_seq = {
            d["event"]["seq"]: d for d in group
        }

        with ThreadPoolExecutor(
            max_workers=len(group)
        ) as pool:

            futures = []

            for seq in order:
                futures.append(
                    pool.submit(test_event, by_seq[seq])
                )
                time.sleep(0.02)

            results.extend(
                future.result() for future in futures
            )

    else:
        results.append(test_event(delivery))
        i += 1

print("\n==========================")
print(f"PASSED: {sum(results)}/{len(results)}")
print(f"FAILED: {len(results) - sum(results)}")
print("==========================")

raise SystemExit(0 if all(results) else 1)
```

The public test data is available at:

[Night_Watch_Night_0.json](https://github.com/orchita-roy/RUET-Hackathon/blob/main/Night_Watch_Night_0.json)

## Test Results

We completed local automated testing and two public live API test runs on December 10, 2026.

| Verification | Result |
|---|---|
| Local automated tests | 31/31 passed |
| Local test failures | 0 |
| Live health endpoint | Passed |
| Live POST validation | Passed |
| First Night 0 live replay | 7/7 passed |
| Second Night 0 live replay | 7/7 passed |
| Latest live test failures | 0 |

### First Live Test

```text
SEQ 1 | SESSION_START | PASS | 1.067s
SEQ 2 | LOGIN | PASS | 3.268s
SEQ 3 | LOGIN | PASS | 0.438s
SEQ 4 | SIM_SWAP | PASS | 0.473s
SEQ 5 | RULES_UPDATE | PASS | 0.772s
SEQ 6 | TRANSFER | PASS | 0.446s
SEQ 7 | SESSION_END | PASS | 0.406s

==========================
PASSED: 7/7
FAILED: 0
==========================
```

### Second Live Test

The second live test was performed after configuring the Railway healthcheck.

```text
SEQ 1 | SESSION_START | PASS | 1.502s
SEQ 2 | LOGIN | PASS | 0.438s
SEQ 3 | LOGIN | PASS | 0.417s
SEQ 4 | SIM_SWAP | PASS | 0.445s
SEQ 5 | RULES_UPDATE | PASS | 0.441s
SEQ 6 | TRANSFER | PASS | 0.481s
SEQ 7 | SESSION_END | PASS | 0.445s

==========================
PASSED: 7/7
FAILED: 0
==========================
```

### Latest Live API Performance

| Metric | Result |
|---|---|
| Total requests | 7 |
| Successful requests | 7 |
| Failed requests | 0 |
| Public replay pass rate | 100% |
| Average observed response time | 0.596 seconds |
| Fastest observed response | 0.417 seconds |
| Slowest observed response | 1.502 seconds |

All seven requests in the latest run completed within eight seconds.

These response times include network communication and server processing. They are not isolated server execution benchmarks.

These are our recorded local and public live test results. Official hidden-test results have not been received.

## Railway Deployment

We deployed NIGHT WATCH on Railway using our GitHub repository.

Public API:

https://web-production-162e56b1.up.railway.app

Health check:

https://web-production-162e56b1.up.railway.app/health

### Deployment Configuration

| Setting | Value |
|---|---|
| Hosting Platform | Railway |
| Deployment Port | 8000 |
| Replicas | 1 |
| Uvicorn Workers | 1 |
| Serverless Mode | Disabled |
| Healthcheck Path | /health |
| Restart Policy | On Failure |
| Public Networking | Enabled |
| HTTPS | Enabled |

Environment variable:

```text
PORT=8000
```

Production start command:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

We use one worker and one replica because the application maintains banking state in process memory.

Running multiple independent workers without shared state could result in inconsistent account balances and event history.

### Deploying Your Own Instance

1. Visit [Railway](https://railway.com/).
2. Create a new project.
3. Select Deploy from GitHub Repo.
4. Connect the NIGHT WATCH repository.
5. Configure the production start command.
6. Set PORT to 8000.
7. Set the public target port to 8000.
8. Keep one replica.
9. Disable serverless sleeping.
10. Set the healthcheck path to /health.
11. Generate a public domain.
12. Confirm that the deployment is active.
13. Test the health endpoint.
14. Run the Night 0 live replay against the new deployment.

Railway documentation:

https://docs.railway.com/

The competition deployment should remain unchanged and available throughout the organizer-required evaluation period.

## Docker Deployment

The repository also contains a Dockerfile for containerized deployment.

Docker installation:

https://www.docker.com/get-started/

Build the image:

```bash
docker build -t night-watch .
```

Run the container:

```bash
docker run --rm -e PORT=8000 -p 8000:8000 night-watch
```

Check the containerized API:

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "ok"
}
```

Configuration files:

- [Dockerfile](https://github.com/orchita-roy/RUET-Hackathon/blob/main/Dockerfile)
- [Procfile](https://github.com/orchita-roy/RUET-Hackathon/blob/main/Procfile)

Docker was unavailable during the original local development verification. The Docker configuration was reviewed but was not independently built and tested locally at that time.

## Common Issues and Troubleshooting

### Base URL Returns Not Found

This is expected because the project does not contain a frontend or a root endpoint.

Use the health endpoint instead:

https://web-production-162e56b1.up.railway.app/health

### Decision Endpoint Does Not Open in a Browser

The `/decide` endpoint accepts POST requests. A browser normally sends a GET request when opening a URL.

Use Postman, curl, or the Python live testing script.

### MISSING_FIELD Error

One or more required fields are missing from the JSON request.

Check the official event schema and provide the required fields.

### PAYLOAD_MISMATCH Error

The same sequence number has already been submitted with a different payload.

Use a fresh session ID when starting another independent demonstration.

### STALE_SEQ Error

The event's sequence position has already been permanently skipped following a gap timeout.

### COMPILATION_FAILED Error

The submitted rule could not be compiled.

Check whether the rule follows the supported wording conventions described in the official rule language.

### Port 8000 Is Already in Use

Stop the conflicting application or start the backend using another available port:

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --workers 1
```

Update the local API URL accordingly.

### Live Testing Script Cannot Be Found

Make sure the terminal is opened from the repository root and the script exists inside the app directory.

Run:

```bash
python app/live_test.py
```

The `Night_Watch_Night_0.json` file must also be available in the repository root.

## Reliability and Current Limitations

During development, we focused on correct event ordering, consistent financial state, input validation, and predictable rule evaluation.

We used independent sessions, integer monetary arithmetic, response caching, safe rule representation, and atomic per-session processing to address these requirements.

There are still some limitations:

- Active banking state is stored in memory and is lost when the server restarts.
- The current architecture requires a single worker and replica. Scaling would require shared transactional storage and coordination.
- The compiler follows the published natural-language conventions. Unsupported wording may cause compilation failure.
- Multi-match decision aggregation follows the supplemental acceptance criteria recorded during development: DECLINE takes precedence over HOLD, and HOLD takes precedence over APPROVE, with ordered reason deduplication.
- Swagger and OpenAPI documentation routes are intentionally disabled.
- Railway availability depends on hosting resources and remaining account credits.
- A successful healthcheck confirms readiness but does not guarantee uninterrupted uptime.
- Passing the public tests does not guarantee passing every hidden test.

This project is designed for the banking simulation described in the competition problem. It is not intended to be a production-certified financial platform.

## AI Tools Used During Development

We used OpenAI Codex and ChatGPT as development assistants during the hackathon.

### OpenAI Codex

Codex assisted with understanding the supplied problem documents, developing the backend architecture, implementing the rule compiler and historical feature engine, managing banking state, writing automated tests, reviewing the implementation, and preparing deployment configuration.

### ChatGPT

ChatGPT assisted with requirement analysis, implementation guidance, deployment troubleshooting, live API testing guidance, reviewing test results, and preparing and refining project documentation.

Puku CLI was configured as a possible backup coding assistant, but no contribution from it to the submitted implementation has been established.

The deployed backend does not call an external AI model when processing banking events. Rule compilation and evaluation are performed directly by the application.

## References and Credits

The following tools and frameworks were used or supported during project development and testing:

- [Python](https://www.python.org/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [Uvicorn](https://www.uvicorn.org/)
- [Starlette](https://www.starlette.io/)
- [Pydantic](https://docs.pydantic.dev/)
- [Pytest](https://docs.pytest.org/)
- [pytest-asyncio](https://pypi.org/project/pytest-asyncio/)
- [Docker](https://www.docker.com/)
- [Railway](https://railway.com/)
- [Git](https://git-scm.com/)
- [GitHub](https://github.com/)
- [Postman](https://www.postman.com/)

HTTPX2 and other development dependencies are recorded in the requirements files.

The original development documentation also records pypdf and Poppler as development-time tools for reading and rendering the supplied PDF documents. They are not runtime dependencies.

The official problem statement, rule language specification, and public Night 0 dataset were provided by the RUET BYTE CITY AI Hackathon organizers.

## Submission Information

| Item | Details |
|---|---|
| Project Name | NIGHT WATCH |
| Competition | RUET BYTE CITY AI Hackathon |
| Event | CSE Fest 2K27 |
| Round | Preliminary Round |
| Backend | Python and FastAPI |
| Hosting | Railway |
| Local Tests | 31/31 passed |
| Public Live Tests | 7/7 passed in both recorded runs |

**GitHub Repository:**

https://github.com/orchita-roy/RUET-Hackathon

**Public API Base URL:**

https://web-production-162e56b1.up.railway.app

**Health Endpoint:**

https://web-production-162e56b1.up.railway.app/health

**Decision Endpoint:**

POST https://web-production-162e56b1.up.railway.app/decide

**Deployed Commit Hash:**

The exact active deployment commit hash must be verified in Railway and provided through the official submission form.

**Explanation Video:**

The project explanation and demonstration video must be provided through the official submission form.

### Additional Project Documentation

- [Requirements Checklist](https://github.com/orchita-roy/RUET-Hackathon/blob/main/REQUIREMENTS_CHECKLIST.md)
- [Test Report](https://github.com/orchita-roy/RUET-Hackathon/blob/main/TEST_REPORT.md)
- [Submission Checklist](https://github.com/orchita-roy/RUET-Hackathon/blob/main/SUBMISSION_CHECKLIST.md)

## Final Note

Working on NIGHT WATCH gave us the opportunity to build a backend that combines natural-language rule parsing, historical data processing, asynchronous event sequencing, and financial state management.

Our main focus was to develop a working solution that follows the supplied specifications and can be reproduced using the source code, instructions, and testing resources in this repository.

The implementation passed 31 local automated tests and both complete public live test runs.

The backend is deployed through Railway and can be accessed through its public HTTPS API.

**Built for RUET BYTE CITY AI Hackathon — CSE Fest 2K27.**
