from __future__ import annotations

from datetime import datetime, timedelta
import unicodedata
from typing import Any, Iterable

from .validation import parse_ts


MISSING = object()
OUT_TYPES = {"TRANSFER", "MFS_CASHOUT", "CARD_TXN", "BILL_PAY"}

FEATURE_KEYS = {
    "f.agents_90m": "account_id", "f.bills_20m": "account_id", "f.card_30m": "card_id",
    "f.card_cnt_5m": "card_id", "f.card_count_10m": "card_id", "f.card_max_120m": "card_id",
    "f.card_max_30m": "card_id", "f.card_txn_15m": "card_id", "f.cash_count_60m": "customer.id",
    "f.cash_max_45m": "account_id", "f.cashouts_10m": "account_id", "f.cp_senders_30m": "counterparty.account_id",
    "f.cust_amt_60m": "customer.id", "f.dev_big_60m": "device_id", "f.dev_fail_30m": "device_id",
    "f.dev_people_60m": "device_id", "f.devices_60m": "customer.id", "f.failed_25m": "customer.id",
    "f.last_memo": "account_id", "f.last_out_memo": "account_id", "f.last_reset_method": "customer.id",
    "f.mins_since_device_change": "customer.id", "f.mins_since_fail": "customer.id",
    "f.mins_since_login": "customer.id", "f.mins_since_out": "account_id",
    "f.mins_since_reset": "customer.id", "f.mins_since_sim_swap": "customer.id", "f.new_device": "customer.id",
    "f.out_cnt_60m": "account_id", "f.out_new_sum_90m": "account_id", "f.out_sum_30m_inc": "account_id",
    "f.payers_60m": "counterparty.account_id", "f.senders_15m": "counterparty.account_id",
    "f.senders_to_cp_60m": "counterparty.account_id", "f.small_card_10m": "card_id", "f.tr_max_60m": "account_id",
}

OFFICIAL_FEATURES = (
    "f.agents_90m", "f.bills_20m", "f.card_30m", "f.card_cnt_5m", "f.card_count_10m",
    "f.card_max_120m", "f.card_max_30m", "f.card_txn_15m", "f.cash_count_60m", "f.cash_max_45m",
    "f.cashouts_10m", "f.cp_senders_30m", "f.cust_amt_60m", "f.dev_big_60m", "f.dev_fail_30m",
    "f.dev_people_60m", "f.devices_60m", "f.failed_25m",
    *(f"f.failed_logins_{n}m" for n in (20, 30, 45, 60)),
    "f.last_memo", "f.last_out_memo", "f.last_reset_method", "f.mins_since_device_change",
    "f.mins_since_fail", "f.mins_since_login", "f.mins_since_out", "f.mins_since_reset",
    "f.mins_since_sim_swap", "f.new_device", "f.out_cnt_60m",
    *(f"f.out_count_{n}m" for n in (10, 15, 20, 25, 30)),
    "f.out_new_sum_90m", "f.out_sum_30m_inc",
    *(f"f.out_sum_{n}m" for n in (15, 30, 60, 90)),
    "f.payers_60m", "f.senders_15m", "f.senders_to_cp_60m", "f.small_card_10m", "f.tr_max_60m",
)


def event_path(event: dict[str, Any], keyword: str) -> Any:
    value: Any = event
    for part in keyword.removeprefix("event.").split("."):
        if not isinstance(value, dict) or part not in value or value[part] is None:
            return MISSING
        value = value[part]
    return value


def _same(event: dict[str, Any], current: dict[str, Any], path: str) -> bool:
    left, right = event_path(event, "event." + path), event_path(current, "event." + path)
    return left is not MISSING and right is not MISSING and type(left) is type(right) and left == right


def _in_window(event: dict[str, Any], current: dict[str, Any], minutes: int) -> bool:
    then, now = parse_ts(event["ts"]), parse_ts(current["ts"])
    return now - timedelta(minutes=minutes) <= then <= now


def _eligible(history: list[dict[str, Any]], current: dict[str, Any], types: set[str], minutes: int,
              key: str | None = None) -> list[dict[str, Any]]:
    return [e for e in history if e["type"] in types and _in_window(e, current, minutes)
            and (key is None or _same(e, current, key))]


def _minutes_since(history: list[dict[str, Any]], current: dict[str, Any], types: set[str],
                   customer: bool = True, predicate=lambda e: True) -> Any:
    key = "customer.id" if customer else "account_id"
    candidates = [e for e in history if e["type"] in types and _same(e, current, key) and predicate(e)]
    if not candidates:
        return MISSING
    latest = max(candidates, key=lambda e: parse_ts(e["ts"]))
    return int((parse_ts(current["ts"]) - parse_ts(latest["ts"])).total_seconds() // 60)


def built_in(keyword: str, event: dict[str, Any], session: Any) -> Any:
    if keyword.startswith("event."):
        return event_path(event, keyword)
    if event["type"] not in OUT_TYPES:
        return MISSING
    if keyword == "account.balance":
        return session.balances[event["account_id"]]
    if keyword == "txn.hour":
        return parse_ts(event["ts"]).hour
    if keyword == "txn.geo_is_home":
        return event.get("geo", MISSING) == event["customer"]["home_geo"] if "geo" in event else MISSING
    if keyword == "txn.amount_pct_of_monthly_avg":
        return event["amount"] * 100 // max(1, event["customer"]["avg_monthly_out"])
    if event["type"] != "TRANSFER":
        return MISSING
    cp = event["counterparty"]
    if keyword == "counterparty.is_new":
        return cp["first_seen"] is None
    if keyword == "counterparty.first_seen_days":
        if cp["first_seen"] is None: return MISSING
        return (parse_ts(event["ts"]).date() - datetime.strptime(cp["first_seen"], "%Y-%m-%d").date()).days
    if keyword == "counterparty.confirmed_fraud":
        return cp["account_id"] in session.confirmed_fraud
    if keyword == "counterparty.mins_since_beneficiary_add":
        candidates = [e for e in session.history if e["type"] == "BENEFICIARY_ADD"
                      and _same(e, event, "customer.id")
                      and e["beneficiary"]["account_id"] == cp["account_id"]]
        if not candidates: return MISSING
        latest = max(candidates, key=lambda e: parse_ts(e["ts"]))
        return int((parse_ts(event["ts"]) - parse_ts(latest["ts"])).total_seconds() // 60)
    return MISSING


def feature(keyword: str, current: dict[str, Any], session: Any) -> Any:
    h = session.history
    key = FEATURE_KEYS.get(keyword)
    if keyword.startswith("f.failed_logins_"): key = "customer.id"
    elif keyword.startswith("f.out_count_") or keyword.startswith("f.out_sum_"): key = "account_id"
    if key is not None and event_path(current, "event." + key) is MISSING:
        return MISSING
    # Exact count/sum families.
    if keyword.startswith("f.failed_logins_") and keyword.endswith("m"):
        n = int(keyword.removeprefix("f.failed_logins_")[:-1])
        return len([e for e in _eligible(h, current, {"LOGIN"}, n, "customer.id") if e["success"] is False])
    if keyword.startswith("f.out_count_") and keyword.endswith("m"):
        n = int(keyword.removeprefix("f.out_count_")[:-1])
        return len(_eligible(h, current, OUT_TYPES, n, "account_id"))
    if keyword.startswith("f.out_sum_") and keyword.endswith("m"):
        n = int(keyword.removeprefix("f.out_sum_")[:-1])
        return sum(e["amount"] for e in _eligible(h, current, OUT_TYPES, n, "account_id"))

    if keyword == "f.agents_90m":
        events = _eligible(h, current, {"MFS_CASHOUT"}, 90, "account_id")
        if current["type"] == "MFS_CASHOUT": events = events + [current]
        return len({e["agent_id"] for e in events})
    if keyword == "f.bills_20m": return len(_eligible(h, current, {"BILL_PAY"}, 20, "account_id"))
    if keyword == "f.card_30m": return len(_eligible(h, current, {"CARD_TXN"}, 30, "card_id"))
    if keyword == "f.card_cnt_5m": return len(_eligible(h, current, {"CARD_TXN"}, 5, "card_id"))
    if keyword == "f.card_count_10m": return len(_eligible(h, current, {"CARD_TXN"}, 10, "card_id"))
    if keyword == "f.card_txn_15m": return len(_eligible(h, current, {"CARD_TXN"}, 15, "card_id"))
    if keyword in {"f.card_max_120m", "f.card_max_30m"}:
        minutes = 120 if "120" in keyword else 30
        events = _eligible(h, current, {"CARD_TXN"}, minutes, "card_id")
        if keyword == "f.card_max_120m" and current["type"] == "CARD_TXN": events += [current]
        return max((e["amount"] for e in events), default=MISSING)
    if keyword == "f.cash_count_60m": return len(_eligible(h, current, {"MFS_CASHOUT"}, 60, "customer.id"))
    if keyword == "f.cash_max_45m":
        return max((e["amount"] for e in _eligible(h, current, {"MFS_CASHOUT"}, 45, "account_id")), default=MISSING)
    if keyword == "f.cashouts_10m": return len(_eligible(h, current, {"MFS_CASHOUT"}, 10, "account_id"))
    if keyword in {"f.cp_senders_30m", "f.senders_15m", "f.senders_to_cp_60m"}:
        minutes = {"f.cp_senders_30m": 30, "f.senders_15m": 15, "f.senders_to_cp_60m": 60}[keyword]
        events = _eligible(h, current, {"TRANSFER"}, minutes, "counterparty.account_id")
        if current["type"] == "TRANSFER": events += [current]
        return len({e["account_id"] for e in events})
    if keyword == "f.payers_60m":
        return len({e["account_id"] for e in _eligible(h, current, {"TRANSFER"}, 60, "counterparty.account_id")})
    if keyword == "f.cust_amt_60m":
        return sum(e.get("amount", 0) for e in _eligible(h, current, {"TRANSFER", "LOGIN"}, 60, "customer.id"))
    if keyword == "f.dev_big_60m":
        return len([e for e in _eligible(h, current, {"TRANSFER", "MFS_CASHOUT"}, 60, "device_id") if e["amount"] >= 10000])
    if keyword == "f.dev_fail_30m":
        return len([e for e in _eligible(h, current, {"LOGIN"}, 30, "device_id") if e["success"] is False])
    if keyword == "f.dev_people_60m":
        return len({e["customer"]["id"] for e in _eligible(h, current, {"LOGIN", "TRANSFER"}, 60, "device_id")})
    if keyword == "f.devices_60m":
        return len({e["device_id"] for e in _eligible(h, current, {"LOGIN"}, 60, "customer.id")})
    if keyword == "f.failed_25m":
        return len([e for e in _eligible(h, current, {"LOGIN"}, 25, "customer.id") if e["success"] is False])
    if keyword in {"f.last_memo", "f.last_out_memo", "f.last_reset_method", "f.new_device"}:
        specs = {
            "f.last_memo": ({"TRANSFER"}, "account_id", "memo"),
            "f.last_out_memo": ({"TRANSFER", "MFS_CASHOUT"}, "account_id", "memo"),
            "f.last_reset_method": ({"PASSWORD_RESET"}, "customer.id", "method"),
            "f.new_device": ({"DEVICE_CHANGE"}, "customer.id", "new_device_id"),
        }
        types, key, field = specs[keyword]
        events = [e for e in h if e["type"] in types and _same(e, current, key)]
        if not events: return MISSING
        latest = max(events, key=lambda e: parse_ts(e["ts"]))
        return latest[field] if field in latest and latest[field] is not None else MISSING
    mins_specs = {
        "f.mins_since_device_change": ({"DEVICE_CHANGE"}, lambda e: True),
        "f.mins_since_fail": ({"LOGIN"}, lambda e: e["success"] is False),
        "f.mins_since_login": ({"LOGIN"}, lambda e: e["success"] is True),
        "f.mins_since_reset": ({"PASSWORD_RESET"}, lambda e: True),
        "f.mins_since_sim_swap": ({"SIM_SWAP"}, lambda e: True),
    }
    if keyword in mins_specs:
        types, pred = mins_specs[keyword]
        return _minutes_since(h, current, types, predicate=pred)
    if keyword == "f.mins_since_out": return _minutes_since(h, current, OUT_TYPES, customer=False)
    if keyword == "f.out_cnt_60m": return len(_eligible(h, current, OUT_TYPES, 60, "account_id"))
    if keyword == "f.out_new_sum_90m":
        return sum(e["amount"] for e in _eligible(h, current, {"TRANSFER"}, 90, "account_id")
                   if e["counterparty"].get("first_seen") is None)
    if keyword == "f.out_sum_30m_inc":
        events = _eligible(h, current, OUT_TYPES, 30, "account_id")
        if current["type"] in OUT_TYPES: events += [current]
        return sum(e["amount"] for e in events)
    if keyword == "f.small_card_10m":
        return len([e for e in _eligible(h, current, {"CARD_TXN"}, 10, "card_id") if e["amount"] <= 100])
    if keyword == "f.tr_max_60m":
        return max((e["amount"] for e in _eligible(h, current, {"TRANSFER"}, 60, "account_id")), default=MISSING)
    return MISSING


def value_for(keyword: str, event: dict[str, Any], session: Any) -> Any:
    return feature(keyword, event, session) if keyword.startswith("f.") else built_in(keyword, event, session)


def json_value(value: Any) -> Any:
    return None if value is MISSING else value


def compare(value: Any, op: str, expected: Any) -> bool:
    if op == "is_missing": return value is MISSING or value is None
    if value is MISSING or value is None: return False
    if op in {"eq", "neq"}:
        equal = type(value) is type(expected) and value == expected
        return equal if op == "eq" else not equal
    if op in {"gt", "gte", "lt", "lte"}:
        if isinstance(value, bool) or not isinstance(value, int) or isinstance(expected, bool) or not isinstance(expected, int): return False
        return {"gt": value > expected, "gte": value >= expected, "lt": value < expected, "lte": value <= expected}[op]
    if op in {"in", "not_in"}:
        if not isinstance(expected, list): return False
        found = any(type(value) is type(item) and value == item for item in expected)
        return found if op == "in" else not found
    if op == "contains_any":
        if not isinstance(value, str) or not isinstance(expected, list) or not all(isinstance(x, str) for x in expected): return False
        normalized = unicodedata.normalize("NFC", value).lower()
        return any(unicodedata.normalize("NFC", item).lower() in normalized for item in expected)
    return False
