from __future__ import annotations

import asyncio
from copy import deepcopy
import time

import pytest

from nightwatch.engine import NightWatch
from nightwatch.errors import APIError
from nightwatch.validation import validate_envelope


TS = "2026-12-10T22:30:00+06:00"


def start_event(session="S-X", balance=1000, capacity=1, gap=50):
    return {
        "session_id": session, "seq": 1, "type": "SESSION_START", "ts": TS, "received_at": TS,
        "config": {"night_start": TS, "night_end": "2026-12-11T04:00:00+06:00",
                   "hold_capacity_per_hour": capacity, "gap_timeout_ms": gap,
                   "accounts": [{"account_id": "A-1", "customer_id": "C-1", "balance": balance},
                                {"account_id": "A-2", "customer_id": "C-2", "balance": 0}],
                   "rules": {"version": "R", "default": {"decision": "APPROVE", "reason": "NONE"}, "rules": []}}
    }


def base(seq, kind, session="S-X", ts=None):
    return {"session_id": session, "seq": seq, "type": kind, "ts": ts or TS, "received_at": ts or TS}


def customer(cid="C-1"):
    return {"id": cid, "segment": "GENERAL", "age_band": "26-35", "account_age_days": 10,
            "last_active_days": 1, "avg_monthly_out": 1000, "home_geo": "Dhaka"}


@pytest.mark.asyncio
async def test_duplicate_payload_mismatch_gap_and_stale():
    engine = NightWatch()
    start = start_event()
    assert (await engine.submit(start))[0] == 200
    assert await engine.submit(deepcopy(start)) == await engine.submit(deepcopy(start))
    changed = deepcopy(start); changed["received_at"] = "2026-12-10T22:30:01+06:00"
    with pytest.raises(APIError, match="PAYLOAD_MISMATCH"): await engine.submit(changed)
    seq3 = base(3, "SESSION_END")
    status, body = await engine.submit(seq3)
    assert status == 200 and body["decision"] == "ACK"
    with pytest.raises(APIError, match="STALE_SEQ"): await engine.submit(base(2, "SESSION_END"))


@pytest.mark.asyncio
async def test_atomic_concurrent_funds_and_session_isolation():
    engine = NightWatch()
    await engine.submit(start_event("S-A", balance=1000))
    await engine.submit(start_event("S-B", balance=1000))
    def bill(sid, seq, amount):
        e = base(seq, "BILL_PAY", sid); e.update(customer()); e["customer"] = customer(); e.update(account_id="A-1", amount=amount, biller_category="ELECTRICITY"); return e
    first, second = await asyncio.gather(engine.submit(bill("S-A", 2, 700)), engine.submit(bill("S-A", 3, 700)))
    assert [first[1]["decision"], second[1]["decision"]] == ["APPROVE", "DECLINE"]
    other = await engine.submit(bill("S-B", 2, 700))
    assert other[1]["decision"] == "APPROVE" and other[1]["balance_after"] == 300


@pytest.mark.asyncio
async def test_predecessor_wakes_buffer_immediately_and_concurrent_duplicate_debits_once():
    engine = NightWatch()
    await engine.submit(start_event(gap=1000))
    seq3 = asyncio.create_task(engine.submit(base(3, "SESSION_END")))
    await asyncio.sleep(0.03)
    started = time.monotonic()
    seq2_event = base(2, "BILL_PAY")
    seq2_event.update(customer=customer(), account_id="A-1", amount=100, biller_category="GAS")
    one = asyncio.create_task(engine.submit(seq2_event))
    duplicate = asyncio.create_task(engine.submit(deepcopy(seq2_event)))
    first, replay, end = await asyncio.gather(one, duplicate, seq3)
    assert time.monotonic() - started < 0.4
    assert first == replay and first[1]["balance_after"] == 900
    assert engine.sessions["S-X"].balances["A-1"] == 900


@pytest.mark.asyncio
async def test_multiple_missing_sequences_are_permanently_skipped_together():
    engine = NightWatch(); await engine.submit(start_event(gap=20))
    assert (await engine.submit(base(5, "SESSION_END")))[0] == 200
    assert engine.sessions["S-X"].skipped == {2, 3, 4}
    for seq in (2, 3, 4):
        with pytest.raises(APIError, match="STALE_SEQ"):
            await engine.submit(base(seq, "SESSION_END"))


@pytest.mark.asyncio
async def test_rush_hour_thirty_reversed_concurrent_requests():
    engine = NightWatch(); await engine.submit(start_event(balance=1000, gap=1500))
    events = []
    for seq in range(2, 32):
        event = base(seq, "BILL_PAY")
        event.update(customer=customer(), account_id="A-1", amount=1, biller_category="GAS")
        events.append(event)
    started = time.monotonic()
    results = await asyncio.gather(*(engine.submit(event) for event in reversed(events)))
    assert time.monotonic() - started < 2
    assert all(status == 200 for status, _ in results)
    assert engine.sessions["S-X"].balances["A-1"] == 970
