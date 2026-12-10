from __future__ import annotations

from nightwatch.facts import MISSING, compare
from nightwatch.rules import _fact_candidates, compile_text


def test_all_operators_and_missing_semantics():
    assert compare(3, "eq", 3)
    assert not compare(True, "eq", 1)
    assert compare("A", "neq", "a")
    assert compare(5, "gte", 5) and compare(5, "lte", 5)
    assert compare(5, "gt", 4) and compare(5, "lt", 6)
    assert compare("RTGS", "in", ["RTGS", "NPSB"])
    assert compare("RTGS", "not_in", ["NPSB"])
    assert compare("বিকাশ Cash", "contains_any", ["cash"])
    assert compare(MISSING, "is_missing", None)
    assert not compare(MISSING, "neq", 1)
    assert not compare(MISSING, "not_in", [])


def test_unseen_wording_and_thresholds_compile():
    text = (
        "Hold it for the analysts as card testing when both the number of earlier card payments "
        "of the same card in the 5 minutes before this event is at least 3 and the amount is 100 Taka or less, "
        "and keep checking the rest."
    )
    condition, decision, reason, freeze, stop = compile_text(text)
    assert decision == "HOLD" and reason == "CARD_TESTING" and not freeze and not stop
    leaves = condition["all"]
    assert leaves == [
        {"fact": "f.card_cnt_5m", "op": "gte", "value": 3},
        {"fact": "event.amount", "op": "lte", "value": 100},
    ]


def test_exact_sample_nested_either_compiles():
    text = (
        "If the customer's SIM was swapped 60 minutes ago or less, and it's a transfer to a payee they have never paid before, "
        "and on top of both of those either the amount is 50000 Taka or more or the account has already sent 1 or more "
        "outgoing payments (transfers, MFS cash-outs, card payments or bill payments) in the 10 minutes before this one, "
        "then decline it as an account takeover, freeze the account, and don't check any further rules."
    )
    condition, decision, reason, freeze, stop = compile_text(text)
    assert condition["all"][2] == {"any": [
        {"fact": "event.amount", "op": "gte", "value": 50000},
        {"fact": "f.out_count_10m", "op": "gte", "value": 1},
    ]}
    assert (decision, reason, freeze, stop) == ("DECLINE", "ACCOUNT_TAKEOVER", True, True)


def test_lists_contains_missing_not_empty_groups_and_undefined_fact_compile():
    condition, *_ = compile_text(
        "If the transfer rail is one of these: RTGS, NPSB, then approve it with no fraud reason and keep checking the rest."
    )
    assert condition == {"fact": "event.rail", "op": "in", "value": ["RTGS", "NPSB"]}
    condition, *_ = compile_text(
        'If the transfer memo contains any of these, ignoring case: "Cash", "বিকাশ", hold it for the analysts as a social engineering scam and keep checking the rest.'
    )
    assert condition == {"fact": "event.memo", "op": "contains_any", "value": ["Cash", "বিকাশ"]}
    condition, *_ = compile_text(
        "If it is not the case that the transfer memo is missing or null, approve it with no fraud reason and keep checking the rest."
    )
    assert condition == {"not": {"fact": "event.memo", "op": "is_missing", "value": None}}
    always, *_ = compile_text(
        "When all of an empty list of conditions are met, which is always true, approve it with no fraud reason and keep checking the rest."
    )
    never, *_ = compile_text(
        "When any one of an empty list of conditions is met, which is always false, approve it with no fraud reason and keep checking the rest."
    )
    assert always == {"all": []} and never == {"any": []}
    unknown, *_ = compile_text(
        "If the experimental risk score is 5 or more, decline it as mule activity and don't check any further rules."
    )
    assert unknown == {"fact": "__undefined__", "op": "gte", "value": 5}


def test_typed_values_negative_numbers_and_numeric_inequality_compile():
    string_value, *_ = compile_text(
        'If the transfer memo equals the string "7000", approve it with no fraud reason and keep checking the rest.'
    )
    assert string_value == {"fact": "event.memo", "op": "eq", "value": "7000"}
    negative, *_ = compile_text(
        "If the amount is -5 or more, approve it with no fraud reason and keep checking the rest."
    )
    assert negative == {"fact": "event.amount", "op": "gte", "value": -5}
    unequal, *_ = compile_text(
        "If the amount is not equal to 5, decline it as mule activity and keep checking the rest."
    )
    assert unequal == {"fact": "event.amount", "op": "neq", "value": 5}


def test_published_enums_in_plain_words_compile():
    event_type, *_ = compile_text(
        "If this event is a card payment, hold it for the analysts as card testing and keep checking the rest."
    )
    assert event_type == {"fact": "event.type", "op": "eq", "value": "CARD_TXN"}
    segment, *_ = compile_text(
        "If the customer's segment is elderly, hold it for the analysts as a social engineering scam and keep checking the rest."
    )
    assert segment == {"fact": "event.customer.segment", "op": "eq", "value": "ELDERLY"}
    age, *_ = compile_text(
        "If the customer is aged 60 or more, decline it as an account takeover and keep checking the rest."
    )
    assert age == {"fact": "event.customer.age_band", "op": "eq", "value": "60+"}


def test_all_feature_meanings_route_to_official_keywords():
    phrases = {
        "f.agents_90m": "different MFS agents for the same account in the 90 minutes before this event",
        "f.bills_20m": "bill payments of the same account in the 20 minutes before this event",
        "f.card_30m": "card payments of the same card in the 30 minutes before this event",
        "f.card_cnt_5m": "card payments of the same card in the 5 minutes before this event",
        "f.card_count_10m": "card payments of the same card in the 10 minutes before this event",
        "f.card_max_120m": "largest card payment of the same card in the 120 minutes before this event",
        "f.card_max_30m": "largest card payment of the same card in the 30 minutes before this event",
        "f.card_txn_15m": "card payments of the same card in the 15 minutes before this event",
        "f.cash_count_60m": "MFS cash-outs of the same customer in the 60 minutes before this event",
        "f.cash_max_45m": "largest MFS cash-out of the same account in the 45 minutes before this event",
        "f.cashouts_10m": "MFS cash-outs of the same account in the 10 minutes before this event",
        "f.cp_senders_30m": "different senders to the same payee in the 30 minutes before this event",
        "f.cust_amt_60m": "sum of transfers or logins of the same customer in the 60 minutes before this event",
        "f.dev_big_60m": "transfers or MFS cash-outs of the same device of at least 10000 in the 60 minutes before this event",
        "f.dev_fail_30m": "failed logins of the same device in the 30 minutes before this event",
        "f.dev_people_60m": "different people using the same device in the 60 minutes before this event",
        "f.devices_60m": "different devices of the same customer in the 60 minutes before this event",
        "f.failed_25m": "failed logins of the same customer in the 25 minutes before this event",
        "f.last_memo": "memo of the latest earlier transfer",
        "f.last_out_memo": "memo of the latest earlier transfer or MFS cash-out",
        "f.last_reset_method": "method of the latest earlier password reset",
        "f.mins_since_device_change": "minutes since the latest device change",
        "f.mins_since_fail": "minutes since the latest failed login",
        "f.mins_since_login": "minutes since the latest successful login",
        "f.mins_since_out": "minutes since the latest outgoing payment",
        "f.mins_since_reset": "minutes since the latest password reset",
        "f.mins_since_sim_swap": "minutes since the latest SIM swap",
        "f.new_device": "new device from the latest device change",
        "f.out_cnt_60m": "outgoing payments of the same account in the 60 minutes before this event",
        "f.out_new_sum_90m": "sum sent to new payees in the 90 minutes before this event",
        "f.out_sum_30m_inc": "sum of outgoing payments of the same account in the 30 minutes before this event including this one",
        "f.payers_60m": "different payers to the same payee in the 60 minutes before this event; this one does not count",
        "f.senders_15m": "different senders to the same payee in the 15 minutes before this event",
        "f.senders_to_cp_60m": "different senders to the same payee in the 60 minutes before this event",
        "f.small_card_10m": "card payments of the same card at most 100 in the 10 minutes before this event",
        "f.tr_max_60m": "largest transfer of the same account in the 60 minutes before this event",
    }
    for n in (20, 30, 45, 60): phrases[f"f.failed_logins_{n}m"] = f"failed logins of the same customer in the {n} minutes before this event"
    for n in (10, 15, 20, 25, 30): phrases[f"f.out_count_{n}m"] = f"outgoing payments of the same account in the {n} minutes before this event"
    for n in (15, 30, 60, 90): phrases[f"f.out_sum_{n}m"] = f"sum of outgoing payments of the same account in the {n} minutes before this event"
    assert len(phrases) == 49
    for keyword, phrase in phrases.items():
        detected = {item[2] for item in _fact_candidates(phrase)}
        assert keyword in detected, (keyword, detected)
