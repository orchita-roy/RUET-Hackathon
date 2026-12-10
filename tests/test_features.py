from __future__ import annotations

from types import SimpleNamespace

from nightwatch.facts import MISSING, OFFICIAL_FEATURES, feature


CUSTOMERS = {
    "C1": {"id": "C1", "segment": "GENERAL", "age_band": "26-35", "account_age_days": 100,
           "last_active_days": 1, "avg_monthly_out": 1000, "home_geo": "Dhaka"},
    "C2": {"id": "C2", "segment": "GENERAL", "age_band": "26-35", "account_age_days": 100,
           "last_active_days": 1, "avg_monthly_out": 1000, "home_geo": "Dhaka"},
    "C3": {"id": "C3", "segment": "GENERAL", "age_band": "26-35", "account_age_days": 100,
           "last_active_days": 1, "avg_monthly_out": 1000, "home_geo": "Dhaka"},
}


def at(hhmm: str) -> str:
    return f"2026-12-10T{hhmm}:00+06:00"


def ev(kind: str, hhmm: str, customer="C1", **fields):
    result = {"session_id": "S", "seq": 1, "type": kind, "ts": at(hhmm), "received_at": at(hhmm),
              "customer": CUSTOMERS[customer]}
    result.update(fields)
    return result


def transfer(hhmm: str, account="A1", customer="C1", amount=100, device="D1", cp="X1", memo="memo1", first_seen=None):
    return ev("TRANSFER", hhmm, customer, account_id=account, amount=amount, rail="NPSB", device_id=device,
              geo="Dhaka", counterparty={"account_id": cp, "bank": "B", "name": "N", "first_seen": first_seen}, memo=memo)


def rich_session():
    history = [
        ev("SIM_SWAP", "22:00"),
        ev("DEVICE_CHANGE", "22:20", old_device_id="D0", new_device_id="D1"),
        ev("PASSWORD_RESET", "22:10", device_id="D1", method="SMS_OTP"),
        ev("BENEFICIARY_ADD", "22:40", beneficiary={"account_id": "X1", "bank": "B", "name": "N"}),
        ev("LOGIN", "22:30", device_id="D1", geo="Dhaka", success=False),
        ev("LOGIN", "22:40", device_id="D2", geo="Dhaka", success=False),
        ev("LOGIN", "22:50", device_id="D3", geo="Dhaka", success=True),
        transfer("22:10", amount=300, memo="memo0"),
        transfer("22:45", amount=100),
        transfer("22:55", account="A2", customer="C2", amount=200, cp="X1"),
        transfer("22:58", account="A3", customer="C3", amount=10000, cp="X9"),
        ev("MFS_CASHOUT", "22:50", account_id="A1", amount=500, agent_id="AG1", geo="Dhaka", memo="cash"),
        ev("MFS_CASHOUT", "21:40", account_id="A1", amount=900, agent_id="AG2", geo="Dhaka"),
        ev("CARD_TXN", "22:55", account_id="A1", amount=50, card_id="K1",
           merchant={"id": "M", "category": "GROCERY", "country": "BD"}, entry_mode="POS"),
        ev("CARD_TXN", "22:35", account_id="A1", amount=1000, card_id="K1",
           merchant={"id": "M", "category": "GROCERY", "country": "BD"}, entry_mode="POS"),
        ev("CARD_TXN", "21:30", account_id="A1", amount=2000, card_id="K1",
           merchant={"id": "M", "category": "GROCERY", "country": "BD"}, entry_mode="POS"),
        ev("BILL_PAY", "22:50", account_id="A1", amount=70, biller_category="ELECTRICITY"),
    ]
    return SimpleNamespace(history=history, balances={"A1": 5000}, confirmed_fraud=set())


def test_every_official_feature_has_missing_grouping_key_semantics():
    session = rich_session()
    current = {"session_id": "S", "seq": 99, "type": "SESSION_END", "ts": at("23:00"), "received_at": at("23:00")}
    assert len(OFFICIAL_FEATURES) == len(set(OFFICIAL_FEATURES)) == 49
    for keyword in OFFICIAL_FEATURES:
        assert feature(keyword, current, session) is MISSING, keyword


def test_account_customer_device_and_counterparty_features():
    session = rich_session()
    current = transfer("23:00", amount=400)
    expected = {
        "f.agents_90m": 2, "f.bills_20m": 1, "f.cash_count_60m": 1, "f.cash_max_45m": 500,
        "f.cashouts_10m": 1, "f.cp_senders_30m": 2, "f.cust_amt_60m": 400,
        "f.dev_big_60m": 1, "f.dev_fail_30m": 1, "f.dev_people_60m": 3, "f.devices_60m": 3,
        "f.failed_25m": 1, "f.failed_logins_20m": 1, "f.failed_logins_30m": 2,
        "f.failed_logins_45m": 2, "f.failed_logins_60m": 2, "f.last_memo": "memo1",
        "f.last_out_memo": "cash", "f.last_reset_method": "SMS_OTP", "f.mins_since_device_change": 40,
        "f.mins_since_fail": 20, "f.mins_since_login": 10, "f.mins_since_out": 5,
        "f.mins_since_reset": 50, "f.mins_since_sim_swap": 60, "f.new_device": "D1",
        "f.out_cnt_60m": 6, "f.out_count_10m": 3, "f.out_count_15m": 4,
        "f.out_count_20m": 4, "f.out_count_25m": 5, "f.out_count_30m": 5,
        "f.out_new_sum_90m": 400, "f.out_sum_30m_inc": 2120,
        "f.out_sum_15m": 720, "f.out_sum_30m": 1720, "f.out_sum_60m": 2020, "f.out_sum_90m": 4920,
        "f.payers_60m": 2, "f.senders_15m": 2, "f.senders_to_cp_60m": 2, "f.tr_max_60m": 300,
    }
    for keyword, value in expected.items(): assert feature(keyword, current, session) == value, keyword


def test_card_features_and_current_event_inclusion():
    session = rich_session()
    current = ev("CARD_TXN", "23:00", account_id="A1", amount=600, card_id="K1",
                 merchant={"id": "M", "category": "GROCERY", "country": "BD"}, entry_mode="ONLINE")
    expected = {"f.card_30m": 2, "f.card_cnt_5m": 1, "f.card_count_10m": 1, "f.card_max_120m": 2000,
                "f.card_max_30m": 1000, "f.card_txn_15m": 1, "f.small_card_10m": 1}
    for keyword, value in expected.items(): assert feature(keyword, current, session) == value, keyword


def test_agents_includes_current_cashout():
    session = rich_session()
    current = ev("MFS_CASHOUT", "23:00", account_id="A1", amount=1, agent_id="AG3", geo="Dhaka")
    assert feature("f.agents_90m", current, session) == 3
