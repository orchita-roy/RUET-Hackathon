from __future__ import annotations

from types import SimpleNamespace

from nightwatch.facts import MISSING, built_in, compare, event_path
from tests.test_features import CUSTOMERS, at, ev, transfer


def test_all_built_in_facts_and_zero_monthly_average():
    current = transfer("23:00", amount=400, first_seen="2026-12-01")
    current["customer"] = dict(current["customer"], avg_monthly_out=0, home_geo="Dhaka")
    beneficiary = ev("BENEFICIARY_ADD", "22:40", beneficiary={"account_id": "X1", "bank": "B", "name": "N"})
    session = SimpleNamespace(history=[beneficiary], balances={"A1": 5000}, confirmed_fraud={"X1"})
    assert built_in("account.balance", current, session) == 5000
    assert built_in("txn.hour", current, session) == 23
    assert built_in("txn.geo_is_home", current, session) is True
    assert built_in("txn.amount_pct_of_monthly_avg", current, session) == 40000
    assert built_in("counterparty.is_new", current, session) is False
    assert built_in("counterparty.first_seen_days", current, session) == 9
    assert built_in("counterparty.confirmed_fraud", current, session) is True
    assert built_in("counterparty.mins_since_beneficiary_add", current, session) == 20


def test_event_paths_null_and_non_applicable_builtins_are_missing():
    current = transfer("23:00", amount=1)
    current["memo"] = None
    assert event_path(current, "event.amount") == 1
    assert event_path(current, "event.memo") is MISSING
    login = ev("LOGIN", "23:00", device_id="D", geo="Dhaka", success=True)
    session = SimpleNamespace(history=[], balances={}, confirmed_fraud=set())
    assert built_in("account.balance", login, session) is MISSING
    assert built_in("counterparty.is_new", login, session) is MISSING


def test_unicode_nfc_empty_substring_and_large_integer_operators():
    assert compare("Cafe\u0301", "contains_any", ["CAFÉ"])
    assert compare("anything", "contains_any", [""])
    huge = 2**80
    assert compare(huge, "gte", huge)
    assert not compare(True, "gte", 1)
