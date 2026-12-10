from __future__ import annotations

import asyncio
from dataclasses import dataclass
import json
import time
from typing import Any

from .errors import APIError, CompilationError
from .facts import json_value, value_for
from .rules import Ruleset, compile_ruleset, evaluate_condition
from .validation import MONEY_EVENTS, MONEY_IN, MONEY_OUT, validate_event


ACK = {"decision": "ACK", "reason_codes": ["NONE"], "matched_rules": [], "actions": []}


@dataclass
class Stored:
    fingerprint: str
    status: int
    body: dict[str, Any]


@dataclass
class Pending:
    event: dict[str, Any]
    fingerprint: str
    future: asyncio.Future[tuple[int, dict[str, Any]]]


@dataclass
class Hold:
    account_id: str
    amount: int
    internal_target: str | None
    open: bool = True


class Session:
    def __init__(self, start: dict[str, Any], ruleset: Ruleset | None):
        config = start["config"]
        self.id = start["session_id"]
        self.config = config
        self.account_ids = {a["account_id"] for a in config["accounts"]}
        self.account_customers = {a["account_id"]: a["customer_id"] for a in config["accounts"]}
        self.balances = {a["account_id"]: a["balance"] for a in config["accounts"]}
        self.ruleset = ruleset
        self.default_if_uncompiled = (config["rules"]["default"]["decision"], config["rules"]["default"]["reason"])
        self.history: list[dict[str, Any]] = []
        self.stored: dict[int, Stored] = {}
        self.pending: dict[int, Pending] = {}
        self.skipped: set[int] = set()
        self.next_seq = 1
        self.gap_started: float | None = None
        self.lock = asyncio.Lock()
        self.processor: asyncio.Task[None] | None = None
        self.wakeup = asyncio.Event()
        self.holds: dict[int, Hold] = {}
        self.holds_by_hour: dict[str, int] = {}
        self.frozen: set[str] = set()
        self.confirmed_fraud: set[str] = set()

    @property
    def gap_seconds(self) -> float:
        return self.config["gap_timeout_ms"] / 1000


class NightWatch:
    def __init__(self):
        self.sessions: dict[str, Session] = {}
        self.sessions_lock = asyncio.Lock()

    @staticmethod
    def fingerprint(event: dict[str, Any]) -> str:
        return json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    async def submit(self, event: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        sid, seq, kind = event["session_id"], event["seq"], event["type"]
        if kind == "SESSION_START":
            async with self.sessions_lock:
                existing = self.sessions.get(sid)
                if existing is None:
                    validate_event(event, set())
                    try:
                        ruleset = compile_ruleset(event["config"]["rules"])
                        compilation_failed = False
                    except CompilationError:
                        ruleset = None
                        compilation_failed = True
                    session = Session(event, ruleset)
                    self.sessions[sid] = session
                else:
                    session = existing
                    compilation_failed = False
            if existing is not None:
                return await self._existing_or_mismatch(session, event)
            return await self._enqueue(session, event, forced_result=(422, {"error": "COMPILATION_FAILED"}) if compilation_failed else None)

        session = self.sessions.get(sid)
        if session is None:
            raise APIError(400, "UNKNOWN_SESSION")
        # An already accepted seq is identified before re-validating its changing payload.
        fp = self.fingerprint(event)
        async with session.lock:
            stored = session.stored.get(seq)
            if stored:
                if stored.fingerprint != fp: raise APIError(409, "PAYLOAD_MISMATCH")
                return stored.status, stored.body
            pending = session.pending.get(seq)
            if pending:
                if pending.fingerprint != fp: raise APIError(409, "PAYLOAD_MISMATCH")
                future = pending.future
            else:
                future = None
            if seq < session.next_seq or seq in session.skipped:
                raise APIError(409, "STALE_SEQ")
        if future is not None:
            return await future
        validate_event(event, session.account_ids)
        if event["type"] in MONEY_EVENTS and event["customer"]["id"] != session.account_customers[event["account_id"]]:
            raise APIError(400, "INVALID_FIELD")
        return await self._enqueue(session, event)

    async def _existing_or_mismatch(self, session: Session, event: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        fp = self.fingerprint(event)
        async with session.lock:
            stored = session.stored.get(event["seq"])
            if stored:
                if stored.fingerprint != fp: raise APIError(409, "PAYLOAD_MISMATCH")
                return stored.status, stored.body
            pending = session.pending.get(event["seq"])
            if pending:
                if pending.fingerprint != fp: raise APIError(409, "PAYLOAD_MISMATCH")
                future = pending.future
            else:
                raise APIError(409, "PAYLOAD_MISMATCH")
        return await future

    async def _enqueue(self, session: Session, event: dict[str, Any],
                       forced_result: tuple[int, dict[str, Any]] | None = None) -> tuple[int, dict[str, Any]]:
        loop = asyncio.get_running_loop()
        future: asyncio.Future[tuple[int, dict[str, Any]]] = loop.create_future()
        if forced_result is not None:
            event = dict(event)
            event["__forced_result"] = forced_result
        fp = self.fingerprint({k: v for k, v in event.items() if k != "__forced_result"})
        async with session.lock:
            # Recheck after validation to close a concurrent insertion race.
            stored = session.stored.get(event["seq"])
            if stored:
                if stored.fingerprint != fp: raise APIError(409, "PAYLOAD_MISMATCH")
                return stored.status, stored.body
            pending = session.pending.get(event["seq"])
            if pending:
                if pending.fingerprint != fp: raise APIError(409, "PAYLOAD_MISMATCH")
                future = pending.future
            else:
                session.pending[event["seq"]] = Pending(event, fp, future)
                session.wakeup.set()
                if event["seq"] > session.next_seq and session.gap_started is None:
                    session.gap_started = time.monotonic()
                if session.processor is None or session.processor.done():
                    session.processor = asyncio.create_task(self._process(session))
        return await future

    async def _process(self, session: Session) -> None:
        while True:
            delay: float | None = None
            pending: Pending | None = None
            async with session.lock:
                if session.next_seq in session.pending:
                    pending = session.pending.pop(session.next_seq)
                    session.gap_started = None
                elif session.pending:
                    lowest = min(session.pending)
                    if session.gap_started is None: session.gap_started = time.monotonic()
                    remaining = session.gap_seconds - (time.monotonic() - session.gap_started)
                    if remaining > 0:
                        delay = remaining
                        session.wakeup.clear()
                    else:
                        session.skipped.update(range(session.next_seq, lowest))
                        session.next_seq = lowest
                        session.gap_started = None
                        continue
                else:
                    session.processor = None
                    return
            if delay is not None:
                try:
                    await asyncio.wait_for(session.wakeup.wait(), timeout=delay)
                except TimeoutError:
                    pass
                continue
            assert pending is not None
            event = pending.event
            forced = event.pop("__forced_result", None)
            try:
                status, body = forced if forced is not None else self._apply(session, event)
            except Exception:
                if not pending.future.done(): pending.future.set_exception(RuntimeError("Internal processing failure"))
                async with session.lock:
                    session.next_seq += 1
                continue
            async with session.lock:
                session.stored[event["seq"]] = Stored(pending.fingerprint, status, body)
                session.history.append(event)
                session.next_seq += 1
            if not pending.future.done(): pending.future.set_result((status, body))

    def _apply(self, session: Session, event: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        kind = event["type"]
        if kind == "SESSION_START": return 200, dict(ACK)
        if kind == "RULES_UPDATE":
            try:
                session.ruleset = compile_ruleset(event["rules"])
                session.default_if_uncompiled = (event["rules"]["default"]["decision"], event["rules"]["default"]["reason"])
                return 200, dict(ACK)
            except CompilationError:
                return 422, {"error": "COMPILATION_FAILED"}
        if kind == "ANALYST_VERDICT":
            self._verdict(session, event)
            return 200, dict(ACK)
        if kind not in MONEY_EVENTS:
            return 200, dict(ACK)
        return 200, self._money(session, event)

    def _verdict(self, session: Session, event: dict[str, Any]) -> None:
        ref = event["ref_seq"]
        prior = next((e for e in session.history if e["seq"] == ref), None)
        if event["verdict"] == "FRAUD" and prior and prior["type"] == "TRANSFER":
            session.confirmed_fraud.add(prior["counterparty"]["account_id"])
        hold = session.holds.get(ref)
        if hold is None or not hold.open: return
        hold.open = False
        if event["verdict"] == "FRAUD":
            session.balances[hold.account_id] += hold.amount
        elif hold.internal_target is not None:
            session.balances[hold.internal_target] += hold.amount

    def _money(self, session: Session, event: dict[str, Any]) -> dict[str, Any]:
        account, amount = event["account_id"], event["amount"]
        if event["type"] in MONEY_IN:
            session.balances[account] += amount
            return {"decision": "APPROVE", "reason_codes": ["NONE"], "matched_rules": [], "actions": [],
                    "balance_after": session.balances[account], "explanation": "Incoming funds were credited."}
        if account in session.frozen:
            return self._pipeline_decline(session, account, "ACCOUNT_FROZEN")
        if session.balances[account] < amount:
            return self._pipeline_decline(session, account, "INSUFFICIENT_FUNDS")

        cache: dict[str, Any] = {}
        matched: list[Any] = []
        ruleset = session.ruleset
        if ruleset is None:
            decision, default_reason = session.default_if_uncompiled
            reasons = [default_reason]
        else:
            decision, default_reason = ruleset.default_decision, ruleset.default_reason
            # Snapshot every enabled rule's fact before any ledger mutation. This also
            # covers facts in stopped or short-circuited rules.
            for keyword in ruleset.facts_read:
                cache[keyword] = value_for(keyword, event, session)
            for rule in ruleset.rules:
                if not rule.enabled: continue
                if evaluate_condition(rule.condition, event, session, cache):
                    matched.append(rule)
                    if rule.stop: break
            if matched:
                precedence = {"APPROVE": 0, "HOLD": 1, "DECLINE": 2}
                decision = max((rule.decision for rule in matched), key=precedence.__getitem__)
                reasons = list(dict.fromkeys(rule.reason for rule in matched))
            else:
                reasons = [default_reason]
        reason_codes = reasons or ["NONE"]
        hour_key = event["ts"][:13]
        if decision == "HOLD":
            used = session.holds_by_hour.get(hour_key, 0)
            if used >= session.config["hold_capacity_per_hour"]:
                decision, reason_codes = "APPROVE", ["HOLD_CAPACITY_EXCEEDED"]
            else:
                session.holds_by_hour[hour_key] = used + 1
        actions: list[dict[str, Any]] = []
        if decision == "DECLINE" and any(r.decision == "DECLINE" and r.freeze for r in matched):
            session.frozen.add(account)
            actions = [{"type": "FREEZE", "account_id": account}]
        if decision in {"APPROVE", "HOLD"}:
            session.balances[account] -= amount
            target = event["counterparty"]["account_id"] if event["type"] == "TRANSFER" and event["rail"] == "INTERNAL" else None
            if decision == "APPROVE" and target is not None: session.balances[target] += amount
            if decision == "HOLD": session.holds[event["seq"]] = Hold(account, amount, target)
        facts_read = tuple(key for key in ruleset.facts_read if not key.startswith("event.")) if ruleset else ()
        facts = {key: json_value(cache[key] if key in cache else value_for(key, event, session)) for key in facts_read}
        matched_ids = [rule.id for rule in matched]
        if matched:
            pairs = ", ".join(f"{key}={json.dumps(value, ensure_ascii=False, separators=(',', ':'))}" for key, value in facts.items())
            explanation = f"{decision} by {', '.join(matched_ids)} ({', '.join(reason_codes)}); facts: {pairs}."
        else:
            explanation = f"{decision} by the ruleset default ({reason_codes[0]})."
        return {"decision": decision, "reason_codes": reason_codes, "matched_rules": matched_ids, "actions": actions,
                "balance_after": session.balances[account], "facts": facts, "explanation": explanation}

    @staticmethod
    def _pipeline_decline(session: Session, account: str, reason: str) -> dict[str, Any]:
        return {"decision": "DECLINE", "reason_codes": [reason], "matched_rules": [], "actions": [],
                "balance_after": session.balances[account], "explanation": reason.replace("_", " ").title() + "."}
