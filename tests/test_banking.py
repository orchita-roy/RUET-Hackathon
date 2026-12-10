from __future__ import annotations

from copy import deepcopy

import pytest

from nightwatch.engine import NightWatch


TS = "2026-12-10T22:00:00+06:00"


def customer(cid: str):
    return {"id": cid, "segment": "GENERAL", "age_band": "26-35", "account_age_days": 100,
            "last_active_days": 1, "avg_monthly_out": 1000, "home_geo": "Dhaka"}


def start(rules, sid="S", capacity=1):
    return {"session_id": sid, "seq": 1, "type": "SESSION_START", "ts": TS, "received_at": TS,
            "config": {"night_start": TS, "night_end": "2026-12-11T04:00:00+06:00", "gap_timeout_ms": 50,
                       "hold_capacity_per_hour": capacity,
                       "accounts": [{"account_id": "A1", "customer_id": "C1", "balance": 1000},
                                    {"account_id": "A2", "customer_id": "C2", "balance": 1000}],
                       "rules": {"version": "R1", "default": {"decision": "APPROVE", "reason": "NONE"},
                                 "rules": rules}}}


def envelope(seq, kind, **fields):
    event = {"session_id": "S", "seq": seq, "type": kind, "ts": TS, "received_at": TS}
    event.update(fields); return event


def internal(seq, amount, account="A1", customer_id="C1"):
    return envelope(seq, "TRANSFER", customer=customer(customer_id), account_id=account, amount=amount,
                    rail="INTERNAL", device_id="D", geo="Dhaka",
                    counterparty={"account_id": "A2" if account == "A1" else "A1", "bank": "Byte City", "name": "N", "first_seen": None})


@pytest.mark.asyncio
async def test_hold_internal_legit_capacity_and_no_double_debit():
    rule = {"id": "H", "priority": 1, "enabled": True,
            "text": "Hold it for the analysts as card testing when the amount is 100 Taka or more, and keep checking the rest."}
    engine = NightWatch(); await engine.submit(start([rule]))
    held = (await engine.submit(internal(2, 200)))[1]
    assert held["decision"] == "HOLD" and held["balance_after"] == 800
    await engine.submit(envelope(3, "ANALYST_VERDICT", ref_seq=2, verdict="LEGIT"))
    assert engine.sessions["S"].balances == {"A1": 800, "A2": 1200}
    bill = envelope(4, "BILL_PAY", customer=customer("C1"), account_id="A1", amount=200, biller_category="GAS")
    approved = (await engine.submit(bill))[1]
    assert approved["decision"] == "APPROVE"
    assert approved["reason_codes"] == ["HOLD_CAPACITY_EXCEEDED"]
    assert approved["matched_rules"] == ["H"] and approved["balance_after"] == 600


@pytest.mark.asyncio
async def test_fraud_verdict_releases_hold_once_and_confirms_counterparty():
    rule = {"id": "H", "priority": 1, "enabled": True,
            "text": "Hold it for the analysts as mule activity when the amount is at least 100 Taka, and keep checking the rest."}
    engine = NightWatch(); await engine.submit(start([rule], capacity=5))
    held = (await engine.submit(internal(2, 300)))[1]
    assert held["balance_after"] == 700
    await engine.submit(envelope(3, "ANALYST_VERDICT", ref_seq=2, verdict="FRAUD"))
    assert engine.sessions["S"].balances["A1"] == 1000
    assert "A2" in engine.sessions["S"].confirmed_fraud
    await engine.submit(envelope(4, "ANALYST_VERDICT", ref_seq=2, verdict="FRAUD"))
    assert engine.sessions["S"].balances["A1"] == 1000


@pytest.mark.asyncio
async def test_freeze_pipeline_incoming_credit_and_confirmed_fraud_fact():
    freeze = {"id": "F", "priority": 1, "enabled": True,
              "text": "When the amount is 500 Taka or more, decline it as an account takeover and freeze the account, and don't check any further rules."}
    engine = NightWatch(); await engine.submit(start([freeze], capacity=5))
    declined = (await engine.submit(internal(2, 600)))[1]
    assert declined["decision"] == "DECLINE" and declined["actions"] == [{"type": "FREEZE", "account_id": "A1"}]
    salary = envelope(3, "SALARY_CREDIT", customer=customer("C1"), account_id="A1", amount=100, source="Employer")
    assert (await engine.submit(salary))[1]["balance_after"] == 1100
    bill = envelope(4, "BILL_PAY", customer=customer("C1"), account_id="A1", amount=10, biller_category="GAS")
    frozen = (await engine.submit(bill))[1]
    assert frozen["reason_codes"] == ["ACCOUNT_FROZEN"] and frozen["balance_after"] == 1100
    await engine.submit(envelope(5, "ANALYST_VERDICT", ref_seq=2, verdict="FRAUD"))
    update = envelope(6, "RULES_UPDATE", rules={"version": "R2", "default": {"decision": "APPROVE", "reason": "NONE"},
                    "rules": [{"id": "CF", "priority": 1, "enabled": True,
                               "text": "If the payee is a confirmed fraudster, decline it as mule activity and don't check any further rules."}]})
    await engine.submit(update)
    from_a2 = internal(7, 100, account="A2", customer_id="C2")
    from_a2["counterparty"]["account_id"] = "A2"  # confirmed payee from seq 2
    result = (await engine.submit(from_a2))[1]
    assert result["decision"] == "DECLINE" and result["facts"]["counterparty.confirmed_fraud"] is True


@pytest.mark.asyncio
async def test_decision_precedence_reason_dedup_and_equal_priority_id_order():
    rules = [
        {"id": "B", "priority": 5, "enabled": True,
         "text": "Approve it with no fraud reason when the amount is at least 100 Taka, and keep checking the rest."},
        {"id": "A", "priority": 5, "enabled": True,
         "text": "Hold it for the analysts as card testing when the amount is at least 100 Taka, and keep checking the rest."},
        {"id": "C", "priority": 6, "enabled": True,
         "text": "Hold it for the analysts as card testing when the amount is at least 100 Taka, and keep checking the rest."},
    ]
    engine = NightWatch(); await engine.submit(start(rules, capacity=5))
    result = (await engine.submit(internal(2, 100)))[1]
    assert result["decision"] == "HOLD"
    assert result["matched_rules"] == ["A", "B", "C"]
    assert result["reason_codes"] == ["CARD_TESTING", "NONE"]


@pytest.mark.asyncio
async def test_compilation_failures_consume_sequence_and_preserve_previous_rules():
    engine = NightWatch()
    broken = start([{"id": "X", "priority": 1, "enabled": True, "text": "nonsense"}])
    first = await engine.submit(broken)
    assert first == (422, {"error": "COMPILATION_FAILED"})
    assert await engine.submit(deepcopy(broken)) == first
    bill = envelope(2, "BILL_PAY", customer=customer("C1"), account_id="A1", amount=10, biller_category="GAS")
    assert (await engine.submit(bill))[1]["decision"] == "APPROVE"
