from __future__ import annotations

from datetime import datetime
import re
from typing import Any

from .errors import APIError


EVENT_TYPES = {
    "ANALYST_VERDICT",
    "BENEFICIARY_ADD",
    "BILL_PAY",
    "CARD_TXN",
    "DEVICE_CHANGE",
    "LOGIN",
    "MFS_CASHOUT",
    "PASSWORD_RESET",
    "REMITTANCE_IN",
    "RULES_UPDATE",
    "SALARY_CREDIT",
    "SESSION_END",
    "SESSION_START",
    "SIM_SWAP",
    "TRANSFER",
}

CUSTOMER_EVENTS = {
    "BENEFICIARY_ADD", "BILL_PAY", "CARD_TXN", "DEVICE_CHANGE", "LOGIN",
    "MFS_CASHOUT", "PASSWORD_RESET", "REMITTANCE_IN", "SALARY_CREDIT",
    "SIM_SWAP", "TRANSFER",
}
MONEY_EVENTS = {
    "BILL_PAY", "CARD_TXN", "MFS_CASHOUT", "REMITTANCE_IN",
    "SALARY_CREDIT", "TRANSFER",
}
MONEY_IN = {"SALARY_CREDIT", "REMITTANCE_IN"}
MONEY_OUT = MONEY_EVENTS - MONEY_IN

_TS = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+06:00$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _missing(obj: dict[str, Any], fields: list[str]) -> None:
    if any(name not in obj or obj[name] is None for name in fields):
        raise APIError(400, "MISSING_FIELD")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def parse_ts(value: Any) -> datetime:
    if not isinstance(value, str) or not _TS.fullmatch(value):
        raise APIError(400, "INVALID_FIELD")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise APIError(400, "INVALID_FIELD") from exc
    if parsed.utcoffset() is None or parsed.utcoffset().total_seconds() != 21600:
        raise APIError(400, "INVALID_FIELD")
    return parsed


def validate_envelope(event: Any) -> dict[str, Any]:
    if not isinstance(event, dict):
        raise APIError(400, "MALFORMED_JSON")
    _missing(event, ["session_id", "seq", "type", "ts", "received_at"])
    if not isinstance(event["session_id"], str) or not event["session_id"]:
        raise APIError(400, "INVALID_FIELD")
    if not _is_int(event["seq"]) or event["seq"] < 1:
        raise APIError(400, "INVALID_FIELD")
    if not isinstance(event["type"], str):
        raise APIError(400, "INVALID_FIELD")
    if event["type"] not in EVENT_TYPES:
        raise APIError(400, "UNKNOWN_TYPE")
    happened = parse_ts(event["ts"])
    received = parse_ts(event["received_at"])
    if received < happened:
        raise APIError(400, "INVALID_FIELD")
    return event


def _str(obj: dict[str, Any], fields: list[str]) -> None:
    if any(not isinstance(obj[name], str) or not obj[name] for name in fields):
        raise APIError(400, "INVALID_FIELD")


def _customer(value: Any) -> None:
    if not isinstance(value, dict):
        raise APIError(400, "INVALID_FIELD")
    fields = ["id", "segment", "age_band", "account_age_days", "last_active_days", "avg_monthly_out", "home_geo"]
    _missing(value, fields)
    _str(value, ["id", "home_geo"])
    if value["segment"] not in {"STUDENT", "SALARIED", "BUSINESS", "ELDERLY", "EXPAT_FAMILY", "GENERAL"}:
        raise APIError(400, "INVALID_FIELD")
    if value["age_band"] not in {"18-25", "26-35", "36-45", "46-59", "60+"}:
        raise APIError(400, "INVALID_FIELD")
    for field in ("account_age_days", "last_active_days", "avg_monthly_out"):
        if not _is_int(value[field]) or value[field] < 0:
            raise APIError(400, "INVALID_FIELD")


def _block(value: Any, fields: list[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise APIError(400, "INVALID_FIELD")
    _missing(value, fields)
    return value


def validate_ruleset(value: Any) -> None:
    if not isinstance(value, dict):
        raise APIError(400, "INVALID_FIELD")
    _missing(value, ["version", "default", "rules"])
    if not isinstance(value["version"], str) or not isinstance(value["rules"], list):
        raise APIError(400, "INVALID_FIELD")
    default = _block(value["default"], ["decision", "reason"])
    reasons = {"ACCOUNT_TAKEOVER", "MULE_ACTIVITY", "SOCIAL_ENGINEERING_SCAM", "CARD_TESTING", "DORMANT_REACTIVATION", "NONE"}
    if default["decision"] not in {"APPROVE", "HOLD", "DECLINE"} or default["reason"] not in reasons:
        raise APIError(400, "INVALID_FIELD")
    for rule in value["rules"]:
        if not isinstance(rule, dict):
            raise APIError(400, "INVALID_FIELD")
        _missing(rule, ["id", "priority", "enabled", "text"])
        if not isinstance(rule["id"], str) or not _is_int(rule["priority"]) or not isinstance(rule["enabled"], bool) or not isinstance(rule["text"], str):
            raise APIError(400, "INVALID_FIELD")


def validate_session_start(event: dict[str, Any]) -> None:
    if event["seq"] != 1:
        raise APIError(400, "INVALID_FIELD")
    _missing(event, ["config"])
    config = event["config"]
    if not isinstance(config, dict):
        raise APIError(400, "INVALID_FIELD")
    fields = ["night_start", "night_end", "hold_capacity_per_hour", "gap_timeout_ms", "accounts", "rules"]
    _missing(config, fields)
    if parse_ts(config["night_end"]) < parse_ts(config["night_start"]):
        raise APIError(400, "INVALID_FIELD")
    if not _is_int(config["hold_capacity_per_hour"]) or config["hold_capacity_per_hour"] < 0:
        raise APIError(400, "INVALID_FIELD")
    if not _is_int(config["gap_timeout_ms"]) or config["gap_timeout_ms"] < 0:
        raise APIError(400, "INVALID_FIELD")
    if not isinstance(config["accounts"], list):
        raise APIError(400, "INVALID_FIELD")
    seen: set[str] = set()
    for account in config["accounts"]:
        account = _block(account, ["account_id", "customer_id", "balance"])
        _str(account, ["account_id", "customer_id"])
        if not _is_int(account["balance"]) or account["balance"] < 0 or account["account_id"] in seen:
            raise APIError(400, "INVALID_FIELD")
        seen.add(account["account_id"])
    validate_ruleset(config["rules"])


def validate_event(event: dict[str, Any], account_ids: set[str]) -> None:
    kind = event["type"]
    if kind == "SESSION_START":
        validate_session_start(event)
        return
    if kind in CUSTOMER_EVENTS:
        _missing(event, ["customer"])
        _customer(event["customer"])
    required: dict[str, list[str]] = {
        "ANALYST_VERDICT": ["ref_seq", "verdict"],
        "BENEFICIARY_ADD": ["beneficiary"],
        "BILL_PAY": ["account_id", "amount", "biller_category"],
        "CARD_TXN": ["account_id", "amount", "card_id", "merchant", "entry_mode"],
        "DEVICE_CHANGE": ["old_device_id", "new_device_id"],
        "LOGIN": ["device_id", "geo", "success"],
        "MFS_CASHOUT": ["account_id", "amount", "agent_id", "geo"],
        "PASSWORD_RESET": ["device_id", "method"],
        "REMITTANCE_IN": ["account_id", "amount", "source_country"],
        "RULES_UPDATE": ["rules"],
        "SALARY_CREDIT": ["account_id", "amount", "source"],
        "SIM_SWAP": [], "SESSION_END": [],
        "TRANSFER": ["account_id", "amount", "rail", "device_id", "geo", "counterparty"],
    }
    _missing(event, required[kind])
    if kind in MONEY_EVENTS:
        if not isinstance(event["account_id"], str):
            raise APIError(400, "INVALID_FIELD")
        if event["account_id"] not in account_ids:
            raise APIError(400, "UNKNOWN_ACCOUNT")
        if not _is_int(event["amount"]) or event["amount"] <= 0:
            raise APIError(400, "INVALID_FIELD")
    if kind == "ANALYST_VERDICT":
        if not _is_int(event["ref_seq"]) or event["ref_seq"] < 1 or event["verdict"] not in {"FRAUD", "LEGIT"}:
            raise APIError(400, "INVALID_FIELD")
    elif kind == "BENEFICIARY_ADD":
        block = _block(event["beneficiary"], ["account_id", "bank", "name"]); _str(block, ["account_id", "bank", "name"])
    elif kind == "BILL_PAY":
        _str(event, ["account_id", "biller_category"])
    elif kind == "CARD_TXN":
        _str(event, ["account_id", "card_id"])
        if event["entry_mode"] not in {"ONLINE", "POS"}: raise APIError(400, "INVALID_FIELD")
        block = _block(event["merchant"], ["id", "category", "country"]); _str(block, ["id", "category", "country"])
    elif kind == "LOGIN":
        _str(event, ["device_id", "geo"])
        if not isinstance(event["success"], bool): raise APIError(400, "INVALID_FIELD")
    elif kind == "DEVICE_CHANGE":
        _str(event, ["old_device_id", "new_device_id"])
    elif kind == "PASSWORD_RESET":
        _str(event, ["device_id", "method"])
    elif kind == "MFS_CASHOUT":
        _str(event, ["account_id", "agent_id", "geo"])
    elif kind == "SALARY_CREDIT":
        _str(event, ["account_id", "source"])
    elif kind == "REMITTANCE_IN":
        _str(event, ["account_id", "source_country"])
    elif kind == "TRANSFER":
        _str(event, ["account_id", "device_id", "geo"])
        if event["rail"] not in {"NPSB", "BEFTN", "RTGS", "INTERNAL"}: raise APIError(400, "INVALID_FIELD")
        cp = _block(event["counterparty"], ["account_id", "bank", "name"])
        if "first_seen" not in cp: raise APIError(400, "MISSING_FIELD")
        _str(cp, ["account_id", "bank", "name"])
        if cp["first_seen"] is not None:
            if not isinstance(cp["first_seen"], str) or not _DATE.fullmatch(cp["first_seen"]): raise APIError(400, "INVALID_FIELD")
            try: datetime.strptime(cp["first_seen"], "%Y-%m-%d")
            except ValueError as exc: raise APIError(400, "INVALID_FIELD") from exc
        if event["rail"] == "INTERNAL" and cp["account_id"] not in account_ids: raise APIError(400, "UNKNOWN_ACCOUNT")
    elif kind == "RULES_UPDATE":
        validate_ruleset(event["rules"])
    if kind == "MFS_CASHOUT" and event.get("memo") is not None and not isinstance(event["memo"], str):
        raise APIError(400, "INVALID_FIELD")
    if kind == "TRANSFER" and event.get("memo") is not None and not isinstance(event["memo"], str):
        raise APIError(400, "INVALID_FIELD")
