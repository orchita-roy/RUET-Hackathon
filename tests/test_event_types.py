from __future__ import annotations

import pytest

from nightwatch.engine import NightWatch
from tests.test_engine import base, customer, start_event


@pytest.mark.asyncio
async def test_all_event_types_and_money_directions():
    engine = NightWatch(); await engine.submit(start_event(balance=1000, capacity=5, gap=50))
    events = [
        base(2, "DEVICE_CHANGE") | {"customer": customer(), "old_device_id": "D0", "new_device_id": "D1"},
        base(3, "PASSWORD_RESET") | {"customer": customer(), "device_id": "D1", "method": "SMS_OTP"},
        base(4, "BENEFICIARY_ADD") | {"customer": customer(), "beneficiary": {"account_id": "X1", "bank": "B", "name": "N"}},
        base(5, "MFS_CASHOUT") | {"customer": customer(), "account_id": "A-1", "amount": 10, "agent_id": "AG", "geo": "Dhaka", "memo": None},
        base(6, "CARD_TXN") | {"customer": customer(), "account_id": "A-1", "amount": 20, "card_id": "K",
                               "merchant": {"id": "M", "category": "GROCERY", "country": "BD"}, "entry_mode": "POS"},
        base(7, "REMITTANCE_IN") | {"customer": customer(), "account_id": "A-1", "amount": 100, "source_country": "MY"},
        base(8, "LOGIN") | {"customer": customer(), "device_id": "D1", "geo": "Dhaka", "success": True},
        base(9, "SIM_SWAP") | {"customer": customer()},
        base(10, "TRANSFER") | {"customer": customer(), "account_id": "A-1", "amount": 30, "rail": "NPSB", "device_id": "D1", "geo": "Dhaka",
                                "counterparty": {"account_id": "X1", "bank": "B", "name": "N", "first_seen": None}},
        base(11, "BILL_PAY") | {"customer": customer(), "account_id": "A-1", "amount": 40, "biller_category": "GAS"},
        base(12, "SALARY_CREDIT") | {"customer": customer(), "account_id": "A-1", "amount": 50, "source": "Employer"},
        base(13, "ANALYST_VERDICT") | {"ref_seq": 5, "verdict": "LEGIT"},
        base(14, "RULES_UPDATE") | {"rules": {"version": "R2", "default": {"decision": "APPROVE", "reason": "NONE"}, "rules": []}},
        base(15, "SESSION_END"),
    ]
    results = [await engine.submit(event) for event in events]
    assert all(status == 200 for status, _ in results)
    for index in (0, 1, 2, 6, 7, 11, 12, 13): assert results[index][1]["decision"] == "ACK"
    assert results[3][1]["balance_after"] == 990
    assert results[4][1]["balance_after"] == 970
    assert results[5][1]["balance_after"] == 1070
    assert results[8][1]["balance_after"] == 1040
    assert results[9][1]["balance_after"] == 1000
    assert results[10][1]["balance_after"] == 1050
