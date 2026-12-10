from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any

from .errors import CompilationError
from .facts import compare, value_for


@dataclass(frozen=True)
class Rule:
    id: str
    priority: int
    enabled: bool
    condition: dict[str, Any]
    decision: str
    reason: str
    freeze: bool
    stop: bool


@dataclass(frozen=True)
class Ruleset:
    version: str
    default_decision: str
    default_reason: str
    rules: tuple[Rule, ...]

    @property
    def facts_read(self) -> tuple[str, ...]:
        result: list[str] = []
        for rule in self.rules:
            if rule.enabled:
                _collect_facts(rule.condition, result)
        return tuple(result)


def _collect_facts(condition: dict[str, Any], result: list[str]) -> None:
    if "fact" in condition:
        if condition["fact"] not in result: result.append(condition["fact"])
        return
    if "not" in condition:
        _collect_facts(condition["not"], result); return
    for child in condition.get("all", condition.get("any", [])):
        _collect_facts(child, result)


def evaluate_condition(condition: dict[str, Any], event: dict[str, Any], session: Any, cache: dict[str, Any]) -> bool:
    if "fact" in condition:
        keyword = condition["fact"]
        if keyword not in cache: cache[keyword] = value_for(keyword, event, session)
        return compare(cache[keyword], condition["op"], condition.get("value"))
    if "all" in condition:
        return all(evaluate_condition(c, event, session, cache) for c in condition["all"])
    if "any" in condition:
        return any(evaluate_condition(c, event, session, cache) for c in condition["any"])
    if "not" in condition:
        return not evaluate_condition(condition["not"], event, session, cache)
    return False


REASONS = {
    "account takeover": "ACCOUNT_TAKEOVER",
    "mule activity": "MULE_ACTIVITY",
    "social engineering scam": "SOCIAL_ENGINEERING_SCAM",
    "card testing": "CARD_TESTING",
    "dormant reactivation": "DORMANT_REACTIVATION",
    "no fraud reason": "NONE",
}


# Patterns are deliberately semantic rather than tied to one sample sentence.
STATIC_FACT_PATTERNS: list[tuple[str, str]] = [
    (r"available balance|what (?:the )?customer could still spend|account(?:'s)? balance", "account.balance"),
    (r"hour (?:on|of) (?:the )?(?:dhaka )?clock|dhaka clock(?:'s)? hour", "txn.hour"),
    (r"(?:place|geo|location).*(?:same as|equal to|matches).*(?:home|usual)|made from (?:the )?customer(?:'s)? home", "txn.geo_is_home"),
    (r"percentage of (?:the )?(?:customer(?:'s)? )?average monthly outgoing|amount.*percent.*monthly", "txn.amount_pct_of_monthly_avg"),
    (r"payee (?:they|the customer|this customer) (?:have|has) never paid before|new payee|payee is new", "counterparty.is_new"),
    (r"days (?:ago|since).*(?:first paid|first payment).*(?:payee|counterparty)|payee.*first.*days", "counterparty.first_seen_days"),
    (r"payee.*confirmed.*fraud|confirmed fraudster", "counterparty.confirmed_fraud"),
    (r"minutes.*since.*(?:added|saved).*(?:payee|beneficiary)|beneficiary.*added.*minutes", "counterparty.mins_since_beneficiary_add"),
    (r"latest sim swap|sim was swapped|since (?:the )?(?:latest )?sim swap", "f.mins_since_sim_swap"),
    (r"latest device change|since (?:the )?(?:latest )?device change", "f.mins_since_device_change"),
    (r"since (?:the )?(?:latest )?failed login|latest failed login", "f.mins_since_fail"),
    (r"since (?:the )?(?:latest )?successful login|latest successful login", "f.mins_since_login"),
    (r"since (?:the )?(?:latest )?password reset|latest password reset", "f.mins_since_reset"),
    (r"since (?:the )?(?:latest )?outgoing payment|latest outgoing payment", "f.mins_since_out"),
    (r"memo of (?:the )?latest (?:earlier )?transfer", "f.last_memo"),
    (r"memo of (?:the )?latest (?:earlier )?(?:transfer or mfs cash-out|outgoing transfer or mfs)", "f.last_out_memo"),
    (r"method of (?:the )?latest (?:earlier )?password reset", "f.last_reset_method"),
    (r"new device.*latest (?:earlier )?device change|latest device change.*new device", "f.new_device"),
]

EVENT_FACT_PATTERNS: list[tuple[str, str]] = [
    (r"event type|kind of event|(?:the |this )?event is (?:a|an)\b|this is (?:a|an)\b", "event.type"), (r"(?:transaction |event )?amount", "event.amount"),
    (r"customer(?:'s)? own account|source account|account id", "event.account_id"),
    (r"customer(?:'s)? (?:id|identifier)", "event.customer.id"), (r"customer(?:'s)? segment", "event.customer.segment"),
    (r"customer(?:'s)? age band|aged (?:18|26|36|46|60)", "event.customer.age_band"),
    (r"account age.*days|days since (?:the )?account was opened", "event.customer.account_age_days"),
    (r"last active.*days|days since (?:the )?customer(?:'s)? last activity", "event.customer.last_active_days"),
    (r"average monthly out(?:going)?", "event.customer.avg_monthly_out"),
    (r"customer(?:'s)? (?:home|usual) (?:geo|city|district|place)", "event.customer.home_geo"),
    (r"(?:event|transaction|transfer|cash-out|login)(?:'s)? (?:geo|place|location)|made in ", "event.geo"),
    (r"device (?:used|id)|used device", "event.device_id"), (r"transfer rail|sent by (?:npsb|beftn|rtgs|internal)", "event.rail"),
    (r"(?:event|transfer|cash-out)(?:'s)? memo|memo (?:text|written)", "event.memo"),
    (r"payee(?:'s)? account|counterparty account", "event.counterparty.account_id"),
    (r"payee(?:'s)? bank|counterparty bank", "event.counterparty.bank"), (r"payee(?:'s)? name|counterparty name", "event.counterparty.name"),
    (r"date.*first paid.*payee|payee(?:'s)? first[- ]seen", "event.counterparty.first_seen"),
    (r"mfs agent|agent (?:id|who)", "event.agent_id"), (r"card (?:id|used)", "event.card_id"),
    (r"merchant(?:'s)? (?:id|identifier)", "event.merchant.id"), (r"merchant(?:'s)? category|what the merchant sells", "event.merchant.category"),
    (r"merchant(?:'s)? country", "event.merchant.country"), (r"entry mode|online or (?:at a )?point of sale", "event.entry_mode"),
    (r"biller category|kind of bill", "event.biller_category"), (r"salary source|who paid the salary", "event.source"),
    (r"remittance source country|country.*remittance", "event.source_country"), (r"login (?:was )?successful|whether.*login.*worked", "event.success"),
    (r"old device", "event.old_device_id"), (r"new device", "event.new_device_id"),
    (r"password reset method|how.*password.*reset", "event.method"),
    (r"beneficiary(?:'s)? account|saved payee(?:'s)? account", "event.beneficiary.account_id"),
    (r"beneficiary(?:'s)? bank|saved payee(?:'s)? bank", "event.beneficiary.bank"),
    (r"beneficiary(?:'s)? name|saved payee(?:'s)? name", "event.beneficiary.name"),
    (r"referenced (?:sequence|seq)|earlier event(?:'s)? seq", "event.ref_seq"), (r"analyst(?:'s)? verdict|verdict.*fraud.*legit", "event.verdict"),
]


def _feature_candidates(text: str) -> list[tuple[int, int, str]]:
    found: list[tuple[int, int, str]] = []
    patterns = [
        (r"different (?:mfs )?agents?.*\b90\b minutes", "f.agents_90m"), (r"bill payments?.*\b20\b minutes", "f.bills_20m"),
        (r"card payments?.*at most 100.*\b10\b minutes", "f.small_card_10m"),
        (r"card payments?.*same card.*\b30\b minutes", "f.card_30m"), (r"card payments?.*same card.*\b5\b minutes", "f.card_cnt_5m"),
        (r"card payments?.*same card.*\b10\b minutes", "f.card_count_10m"), (r"card payments?.*same card.*\b15\b minutes", "f.card_txn_15m"),
        (r"largest.*card payment.*\b120\b minutes", "f.card_max_120m"), (r"largest.*card payment.*\b30\b minutes", "f.card_max_30m"),
        (r"mfs cash-outs?.*same customer.*\b60\b minutes", "f.cash_count_60m"), (r"largest.*mfs cash-out.*\b45\b minutes", "f.cash_max_45m"),
        (r"mfs cash-outs?.*same account.*\b10\b minutes", "f.cashouts_10m"),
        (r"different (?:source accounts|senders).*(?:same )?payee.*\b30\b minutes", "f.cp_senders_30m"),
        (r"sum.*transfers? or logins?.*same customer.*\b60\b minutes", "f.cust_amt_60m"),
        (r"transfers? or mfs cash-outs?.*same device.*at least 10000.*\b60\b minutes", "f.dev_big_60m"),
        (r"failed logins?.*same device.*\b30\b minutes", "f.dev_fail_30m"),
        (r"different (?:customers|people).*(?:same )?device.*\b60\b minutes", "f.dev_people_60m"),
        (r"different devices?.*same customer.*\b60\b minutes", "f.devices_60m"),
        (r"failed (?:to log in|logins?).*\b25\b minutes", "f.failed_25m"),
        (r"outgoing payments?.*same account.*\b60\b minutes", "f.out_cnt_60m"),
        (r"sum.*new payees?.*\b90\b minutes", "f.out_new_sum_90m"),
        (r"sum.*outgoing payments?.*\b30\b minutes.*(?:including|also counts|this one)", "f.out_sum_30m_inc"),
        (r"different (?:source accounts|payers).*(?:same )?payee.*\b60\b minutes.*does not count", "f.payers_60m"),
        (r"different (?:source accounts|senders).*(?:same )?payee.*\b15\b minutes", "f.senders_15m"),
        (r"different (?:source accounts|senders).*(?:same )?payee.*\b60\b minutes", "f.senders_to_cp_60m"),
        (r"largest.*transfers?.*same account.*\b60\b minutes", "f.tr_max_60m"),
    ]
    for pattern, keyword in patterns:
        for m in re.finditer(pattern, text, re.I | re.S): found.append((m.start(), m.end(), keyword))
    for m in re.finditer(r"failed (?:to log in|logins?).*?(20|30|45|60) minutes", text, re.I | re.S):
        found.append((m.start(), m.end(), f"f.failed_logins_{m.group(1)}m"))
    for m in re.finditer(r"outgoing payments?.*?(10|15|20|25|30) minutes", text, re.I | re.S):
        found.append((m.start(), m.end(), f"f.out_count_{m.group(1)}m"))
    for m in re.finditer(r"sum.*?outgoing payments?.*?(15|30|60|90) minutes", text, re.I | re.S):
        found.append((m.start(), m.end(), f"f.out_sum_{m.group(1)}m"))
    return found


def _fact_candidates(text: str) -> list[tuple[int, int, str]]:
    found = _feature_candidates(text)
    for pattern, keyword in STATIC_FACT_PATTERNS + EVENT_FACT_PATTERNS:
        for m in re.finditer(pattern, text, re.I | re.S): found.append((m.start(), m.end(), keyword))
    # Prefer the longest semantic match when aliases overlap.
    found.sort(key=lambda x: (x[0], -(x[1] - x[0])))
    chosen: list[tuple[int, int, str]] = []
    for item in found:
        if any(not (item[1] <= other[0] or item[0] >= other[1]) for other in chosen): continue
        chosen.append(item)
    return sorted(chosen)


def _parse_value(context: str, fact: str, anchor: tuple[int, int]) -> tuple[str, Any]:
    low = context.lower()
    if "missing or null" in low: return "is_missing", None
    if "contains any" in low:
        return "contains_any", re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"', context)
    if "none of" in low:
        return "not_in", _list_values(context)
    if "one of" in low:
        return "in", _list_values(context)
    op = "neq" if "not equal to" in low or "something other than" in low else "eq"

    if fact == "counterparty.is_new" and re.search(r"never paid|new payee", low): return "eq", True
    if fact == "counterparty.confirmed_fraud" and "confirmed" in low: return "eq", True
    if fact == "txn.geo_is_home" and re.search(r"same as|matches|home", low): return "eq", True
    if fact == "event.success":
        if re.search(r"failed|unsuccessful|false", low): return "eq", False
        if re.search(r"successful|worked|true", low): return "eq", True
    bool_match = re.search(r"\b(true|false)\b", low)
    if bool_match: return op, bool_match.group(1) == "true"
    quoted = re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"', context)
    if quoted:
        try: return op, json.loads('"' + quoted[-1].replace('"', '\\"') + '"')
        except json.JSONDecodeError: return op, quoted[-1]
    if fact == "event.customer.age_band":
        if "60 or more" in low: return op, "60+"
        for band in ("18-25", "26-35", "36-45", "46-59"):
            start, end = band.split("-")
            if re.search(rf"\b{start}\s*(?:-|to|through)\s*{end}\b", low): return op, band
    # Thresholds are the digits adjacent to a boundary phrase; window numbers are ignored.
    boundary_matches = list(re.finditer(r"(-?\d+)(?:\s+[a-z-]+){0,3}\s+(or more|or less)|(?:at least|no more than|more than|less than)\s*(-?\d+)", low))
    if boundary_matches:
        center = (anchor[0] + anchor[1]) / 2
        boundary = min(boundary_matches, key=lambda m: min(abs(m.start() - center), abs(m.end() - center)))
        phrase = boundary.group(0).lower()
        boundary_op = "gte" if ("or more" in phrase or phrase.startswith("at least")) else "lte" if ("or less" in phrase or phrase.startswith("no more than")) else "gt" if phrase.startswith("more than") else "lt"
        return boundary_op, int(boundary.group(1) or boundary.group(3))
    number_matches = list(re.finditer(r"(?:equals?|is|not equal to|something other than)\s+(?:the number\s+)?(-?\d+)", low))
    if number_matches:
        center = (anchor[0] + anchor[1]) / 2
        number = min(number_matches, key=lambda m: min(abs(m.start() - center), abs(m.end() - center)))
        return op, int(number.group(1))
    fact_enums = {
        "event.type": {"login": "LOGIN", "device change": "DEVICE_CHANGE", "sim swap": "SIM_SWAP",
                       "password reset": "PASSWORD_RESET", "beneficiary add": "BENEFICIARY_ADD",
                       "transfer": "TRANSFER", "mfs cash-out": "MFS_CASHOUT", "card payment": "CARD_TXN",
                       "bill payment": "BILL_PAY", "salary credit": "SALARY_CREDIT",
                       "incoming remittance": "REMITTANCE_IN", "analyst verdict": "ANALYST_VERDICT"},
        "event.rail": {"npsb": "NPSB", "beftn": "BEFTN", "rtgs": "RTGS", "internal": "INTERNAL"},
        "event.customer.segment": {"student": "STUDENT", "salaried": "SALARIED", "business": "BUSINESS",
                                     "elderly": "ELDERLY", "expat family": "EXPAT_FAMILY", "general": "GENERAL"},
        "event.entry_mode": {"online": "ONLINE", "point of sale": "POS"},
        "event.verdict": {"fraud": "FRAUD", "legit": "LEGIT"},
    }
    matches: list[tuple[int, int, str]] = []
    for phrase, enum_value in fact_enums.get(fact, {}).items():
        for match in re.finditer(r"\b" + re.escape(phrase) + r"\b", low):
            matches.append((match.start(), match.end(), enum_value))
    if matches:
        center = (anchor[0] + anchor[1]) / 2
        return op, min(matches, key=lambda item: min(abs(item[0] - center), abs(item[1] - center)))[2]
    if re.search(r"\bnull\b", low): return op, None
    raise CompilationError(f"Could not determine comparison for {fact}")


def _list_values(context: str) -> list[Any]:
    if "empty list" in context.lower(): return []
    marker = re.search(r"(?:one of|none of)(?:\s+these)?\s*:?(.*)", context, re.I | re.S)
    source = marker.group(1) if marker else context
    source = re.split(r"\b(?:then\s+)?(?:approve|hold|decline) it\b", source, maxsplit=1, flags=re.I)[0]
    token_re = re.compile(r'"([^"\\]*(?:\\.[^"\\]*)*)"|\b(true|false|null)\b|(?<![\w"])-?\d+(?![\w"])|\b(NPSB|BEFTN|RTGS|INTERNAL|STUDENT|SALARIED|BUSINESS|ELDERLY|EXPAT_FAMILY|GENERAL|ONLINE|POS|FRAUD|LEGIT)\b', re.I)
    values: list[Any] = []
    for match in token_re.finditer(source):
        if match.group(1) is not None: values.append(match.group(1))
        elif match.group(2) is not None: values.append({"true": True, "false": False, "null": None}[match.group(2).lower()])
        elif match.group(3) is not None: values.append(match.group(3).upper())
        else: values.append(int(match.group(0)))
    return values


def compile_text(text: str) -> tuple[dict[str, Any], str, str, bool, bool]:
    normalized = text.replace("’", "'").replace("–", "-").replace("—", "-")
    low = normalized.lower()
    decision_match = re.search(r"\b(approve|hold|decline) it\b", low)
    if not decision_match: raise CompilationError("Outcome decision not found")
    decision = decision_match.group(1).upper()
    reason = next((code for phrase, code in REASONS.items() if phrase in low), None)
    if reason is None: raise CompilationError("Outcome reason not found")
    freeze = "freeze the account" in low
    stop = bool(re.search(r"don't check any further rules|do not check any further rules", low))
    if not stop and "keep checking the rest" not in low: raise CompilationError("Stop flag not found")

    candidates = _fact_candidates(normalized)
    if not candidates:
        if "empty list of conditions" in low or "empty group" in low:
            return ({"all": []} if "always true" in low else {"any": []}), decision, reason, freeze, stop
        # The specification intentionally permits a rule to name a fact that the
        # keyword table does not define. It compiles, but reads as missing.
        cue = re.search(r"missing or null|contains any|none of|one of|-?\d+(?:\s+[a-z-]+){0,3}\s+(?:or more|or less)|(?:at least|no more than|more than|less than)\s+-?\d+|(?:equals?|is)\s+(?:the number\s+)?-?\d+", low)
        if cue:
            op, value = _parse_value(normalized, "__undefined__", (cue.start(), cue.end()))
            return {"fact": "__undefined__", "op": op, "value": value}, decision, reason, freeze, stop
        raise CompilationError("No condition facts found")
    atoms: list[tuple[int, int, dict[str, Any]]] = []
    for index, (start, end, fact) in enumerate(candidates):
        left = candidates[index - 1][1] if index else max(0, start - 180)
        right = candidates[index + 1][0] if index + 1 < len(candidates) else min(len(normalized), end + 180)
        context = normalized[left:right]
        op, value = _parse_value(context, fact, (start - left, end - left))
        atoms.append((start, end, {"fact": fact, "op": op, "value": value}))

    conditions = [atom for _, _, atom in atoms]
    # Preserve the most common explicit grouping form: either A or B.
    either = re.search(r"\beither\b|\bany one of these\b", low)
    if either:
        grouped_idx = [i for i, (start, _, _) in enumerate(atoms) if start > either.start()]
        if len(grouped_idx) >= 2:
            first = grouped_idx[0]
            # Outcome text marks the natural end of the condition.
            outcome_at = decision_match.start()
            group = [atoms[i][2] for i in grouped_idx if atoms[i][0] < outcome_at or outcome_at < either.start()]
            if len(group) < 2: group = [atoms[i][2] for i in grouped_idx]
            used = len(group)
            conditions = [a[2] for a in atoms[:first]] + [{"any": group}] + [a[2] for a in atoms[first + used:]]
    root: dict[str, Any] = conditions[0] if len(conditions) == 1 else {"all": conditions}
    if "it is not the case that" in low: root = {"not": root}
    return root, decision, reason, freeze, stop


def compile_ruleset(raw: dict[str, Any]) -> Ruleset:
    compiled: list[Rule] = []
    for item in raw["rules"]:
        if not item["enabled"]:
            compiled.append(Rule(item["id"], item["priority"], False, {"all": []}, "APPROVE", "NONE", False, False))
            continue
        condition, decision, reason, freeze, stop = compile_text(item["text"])
        compiled.append(Rule(item["id"], item["priority"], True, condition, decision, reason, freeze, stop))
    compiled.sort(key=lambda r: (r.priority, r.id))
    return Ruleset(raw["version"], raw["default"]["decision"], raw["default"]["reason"], tuple(compiled))
