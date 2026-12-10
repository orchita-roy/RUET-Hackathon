from __future__ import annotations

import asyncio
from copy import deepcopy

from tests.test_engine import base, customer, start_event
from tests.test_night0 import asgi_request


def request(payload):
    return asyncio.run(asgi_request("POST", "/decide", payload))


def test_malformed_non_object_missing_invalid_unknown_type_and_session():
    assert request(b"{") == (400, {"error": "MALFORMED_JSON"})
    assert request([]) == (400, {"error": "MALFORMED_JSON"})
    assert request({"session_id": "S"}) == (400, {"error": "MISSING_FIELD"})
    invalid = {"session_id": "S", "seq": True, "type": "SESSION_END",
               "ts": "2026-12-10T22:30:00+06:00", "received_at": "2026-12-10T22:30:00+06:00"}
    assert request(invalid) == (400, {"error": "INVALID_FIELD"})
    unknown = dict(invalid, seq=1, type="NOPE")
    assert request(unknown) == (400, {"error": "UNKNOWN_TYPE"})
    no_session = dict(invalid, seq=2, type="SESSION_END", session_id="ABSENT")
    assert request(no_session) == (400, {"error": "UNKNOWN_SESSION"})


def test_every_400_is_stateless_and_corrected_same_seq_is_accepted():
    start = start_event("S-V")
    assert request(start)[0] == 200
    invalid = base(2, "BILL_PAY", "S-V")
    invalid.update(customer=customer(), account_id="A-1", amount=None, biller_category="GAS")
    assert request(invalid) == (400, {"error": "MISSING_FIELD"})
    corrected = deepcopy(invalid); corrected["amount"] = 10; corrected["extra"] = "ignored"
    status, body = request(corrected)
    assert status == 200 and body["decision"] == "APPROVE" and body["balance_after"] == 990


def test_unknown_accounts_and_internal_recipient():
    assert request(start_event("S-UA"))[0] == 200
    bill = base(2, "BILL_PAY", "S-UA")
    bill.update(customer=customer(), account_id="A-404", amount=10, biller_category="GAS")
    assert request(bill) == (400, {"error": "UNKNOWN_ACCOUNT"})
    transfer = base(2, "TRANSFER", "S-UA")
    transfer.update(customer=customer(), account_id="A-1", amount=10, rail="INTERNAL", device_id="D", geo="Dhaka",
                    counterparty={"account_id": "A-404", "bank": "B", "name": "N", "first_seen": None})
    assert request(transfer) == (400, {"error": "UNKNOWN_ACCOUNT"})


def test_nullable_memo_and_first_seen_are_accepted_but_null_required_fields_are_not():
    assert request(start_event("S-N"))[0] == 200
    transfer = base(2, "TRANSFER", "S-N")
    transfer.update(customer=customer(), account_id="A-1", amount=10, rail="NPSB", device_id="D", geo="Dhaka", memo=None,
                    counterparty={"account_id": "X-1", "bank": "B", "name": "N", "first_seen": None})
    assert request(transfer)[0] == 200
