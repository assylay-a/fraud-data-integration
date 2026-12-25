from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from fraud_engine import Engine, RuleSet, RuleSetError, TransactionError
from fraud_engine.backtest import backtest

RULES = Path(__file__).parent.parent / "rules" / "card_payments.yaml"
T0 = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
_n = 0


def pay(minutes=0, **extra):
    global _n
    _n += 1
    return {"txn_id": f"t{_n}", "timestamp": (T0 + timedelta(minutes=minutes)).isoformat(),
            "card_id": "tok_a", "amount": "20.00", "currency": "USD", **extra}


def custom(when, **extra):
    rule = {"id": "r", "description": "d", "when": when, "action": "decline", **extra}
    return {"version": "t", "base_currency": "USD", "fx_rates": {"USD": 1},
            "thresholds": {"review": 40, "decline": 80}, "rules": [rule]}


def fired(decision):
    return {r["rule"] for r in decision.reasons}


@pytest.fixture
def engine():
    return Engine(RuleSet.load(RULES))


def test_ordinary_payment_is_approved(engine):
    d = engine.score(pay())
    assert (d.decision, d.score, d.reasons) == ("approve", 0, [])


def test_card_testing_is_declined_from_the_fifth_card(engine):
    got = [engine.score(pay(i, card_id=f"tok_{i}", device_id="d")).decision for i in range(6)]
    assert got == ["approve"] * 4 + ["decline"] * 2


def test_window_excludes_events_exactly_as_old_as_the_window(engine):
    for m in (0, 1, 2):
        engine.score(pay(m))
    assert "card_rapid_attempts" not in fired(engine.score(pay(10)))
    assert "card_rapid_attempts" in fired(engine.score(pay(10.5)))


def test_points_add_up_to_review_then_decline(engine):
    risky = dict(card_country="US", ip_country="FR", ip_is_proxy=True, account_age_days=0)
    review = engine.score(pay(card_id="x", amount="500", **risky))
    assert (review.decision, review.score) == ("review", 60)
    decline = engine.score(pay(card_id="y", amount="1500", mcc="6051", **risky))
    assert (decline.decision, decline.score) == ("decline", 90)
    trusted = engine.score(pay(card_id="z", amount="500", three_ds="authenticated", **risky))
    assert trusted.decision == "approve"


def test_retry_returns_first_decision_and_is_not_counted(engine):
    p = pay()
    first = engine.score(p)
    assert all(engine.score(p) is first for _ in range(10))
    assert engine.score(pay(1)).reasons == []
    with pytest.raises(TransactionError):
        engine.score({**p, "amount": "999"})


def test_issuer_declines_feed_later_scores(engine):
    for m in (0, 15, 30):
        p = pay(m)
        engine.score(p)
        engine.record_outcome(p["txn_id"], False)
    assert "card_repeat_declines" in fired(engine.score(pay(45)))
    assert "card_repeat_declines" not in fired(engine.score(pay(200)))


def test_impossible_travel(engine):
    ny = dict(channel="card_present", latitude=40.7, longitude=-74.0)
    london = dict(channel="card_present", latitude=51.5, longitude=-0.1)
    engine.score(pay(0, **ny))
    assert engine.score(pay(60, **london)).decision == "review"
    engine.score(pay(0, card_id="tok_b", **ny))
    assert engine.score(pay(600, card_id="tok_b", **london)).decision == "approve"


def test_amount_spike_uses_base_currency(engine):
    for m in (0, 100, 200):
        engine.score(pay(m))
    d = engine.score(pay(300, amount="190", currency="GBP"))
    assert fired(d) == {"amount_spike"}
    assert d.reasons[0]["values"]["amount_base"] == 247.0


def test_later_payments_do_not_affect_an_earlier_one(engine):
    for m in (5, 6, 7, 8):
        engine.score(pay(m))
    assert engine.score(pay(0)).reasons == []


def test_unknown_currency_goes_to_review(engine):
    assert engine.score(pay(currency="XYZ")).decision == "review"


def test_shadow_rule_is_reported_but_has_no_effect(engine):
    d = engine.score(pay(is_prepaid=True, account_age_days=0))
    assert d.decision == "approve" and d.score == 0
    assert [h["rule"] for h in d.shadow_hits] == ["prepaid_new_account"]


def test_missing_data_never_fires_even_under_not():
    when = {"not": {"field": "ip_country", "op": "eq", "value": "US"}}
    e = Engine(RuleSet.from_dict(custom(when)))
    d = e.score(pay())
    assert d.decision == "approve" and d.not_evaluated == ["r"]
    assert e.score(pay(ip_country="FR")).decision == "decline"


@pytest.mark.parametrize("when", [
    {"field": "amuont", "op": "gt", "value": 1},
    {"field": "amount_base", "op": "over", "value": 1},
    {"field": "amount_base", "op": "gt", "value": "1"},
    {"field": "card_country", "op": "in", "value": ["SE", False]},  # unquoted NO
    {"field": "card_id", "op": "in_list", "value": "nope"},
    {"field": "card_id", "op": "gt", "value": "a"},
    {"field": "ip_country", "op": "eq", "other_field": "amount_base"},
    {"all": []},
    None,
])
def test_bad_conditions_are_rejected_on_load(when):
    with pytest.raises(RuleSetError):
        RuleSet.from_dict(custom(when))


@pytest.mark.parametrize("change", [
    {"amount": "-1"}, {"amount": "NaN"}, {"amount": "abc"}, {"card_id": ""},
    {"timestamp": "2026-12-01T12:00:00"}, {"surprise": 1}, {"ip_is_proxy": "false"},
])
def test_bad_payments_are_rejected(engine, change):
    with pytest.raises(TransactionError):
        engine.score({**pay(), **change})


def test_real_card_number_is_refused_and_not_echoed(engine):
    with pytest.raises(TransactionError) as e:
        engine.score(pay(card_id="4111 1111 1111 1111"))
    assert "4111" not in str(e.value)


def test_backtest_counts():
    rules = RuleSet.from_dict(custom({"field": "amount_base", "op": "gt", "value": 100}))
    rows = [pay(0, amount="500", is_fraud=True), pay(1, is_fraud=True), pay(2, is_fraud=False)]
    result = backtest(rules, rows)
    assert result["fraud"] == {"decline": 1, "review": 0, "approve": 1}
    assert result["genuine"] == {"decline": 0, "review": 0, "approve": 1}
    assert result["rules"][0]["fraud_hits"] == 1


@pytest.mark.parametrize("change", [
    {"lists": {"blocked_cards": "tok_1"}}, {"lists": ["tok_1"]}, {"rules": {}}, {"rules": []},
    {"fx_rates": None}, {"thresholds": {"review": 80, "decline": 40}},
])
def test_bad_rules_files_are_rejected(change):
    good = custom({"field": "amount_base", "op": "gt", "value": 1})
    RuleSet.from_dict(good)
    with pytest.raises(RuleSetError):
        RuleSet.from_dict({**good, **change})
