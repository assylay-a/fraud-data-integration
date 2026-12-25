import copy

import numpy as np
import pandas as pd
import pytest

import sample
from fraud_integration import common, engine_replay, features, health, load, model, monitor, strategy, transform


@pytest.fixture(scope="module")
def config(tmp_path_factory):
    folder = tmp_path_factory.mktemp("work")
    config = copy.deepcopy(common.load_yaml("config.yaml"))
    config |= {"database": str(folder / "work.duckdb"), "raw_dir": str(folder), "features_from": "2015-01-01"}
    for customer, make in (("a", sample.customer_a), ("b", sample.customer_b)):
        (folder / customer).mkdir()
        make(folder / customer)
    return config


def integrate(config, customer):
    con = common.connect(config, customer)
    load.load(con, config, customer)
    counts = transform.transform(con, common.load_yaml(config["customers"][customer]["mapping"]))
    return con, counts


@pytest.fixture(scope="module")
def customer_a(config):
    con, counts = integrate(config, "a")
    features.build(con, config)
    yield con, counts
    con.close()


def result(checks, name):
    return next(c["result"] for c in checks["checks"] if c["id"] == name)


# --- Mapping and transformation ---

@pytest.mark.parametrize("customer", ["a", "b"])
def test_every_target_field_is_mapped(customer):
    transform.check_mapping(common.load_yaml(f"mappings/customer_{customer}.yaml"), common.load_yaml(transform.SCHEMA))


def test_a_forgotten_field_is_an_error():
    mapping = common.load_yaml("mappings/customer_a.yaml")
    del mapping["fields"]["amount"]
    with pytest.raises(transform.MappingError, match="amount"):
        transform.check_mapping(mapping, common.load_yaml(transform.SCHEMA))


def test_bad_rows_are_rejected_with_a_reason_and_none_vanish(customer_a):
    _, counts = customer_a
    assert counts["rejected"] == {"bad_amount": 1, "bad_timestamp": 1, "card_not_found": 1, "duplicate_row": 1}
    assert counts["loaded"] + 4 == counts["source_rows"]


def test_card_numbers_never_reach_the_target_tables(customer_a):
    con, _ = customer_a
    for name in ("staged", "transactions", "rejects", "features"):
        text = con.execute(f"select * from {name}").df().to_csv()
        assert not any(number in text for number in sample.CARD_NUMBERS), name


def test_source_formats_are_repaired(customer_a):
    con, _ = customer_a
    assert common.scalar(con, "select distinct merchant_zip from transactions where merchant_region = 'MA'") == "02116"
    refund = con.execute("select amount, merchant_country, merchant_region from transactions where txn_type = 'refund'").fetchall()[0]
    assert (float(refund[0]), refund[1], refund[2]) == (-50.0, "Italy", None)


# --- Health check ---

def test_customer_without_card_ids_is_a_no_go(config):
    con, _ = integrate(config, "b")
    checks = health.run_checks(con)
    con.close()
    assert checks["decision"] == "no-go"
    assert result(checks, "missing_card_id") == result(checks, "missing_event_ts") == "block"


def test_a_month_without_labels_is_noticed(customer_a):
    con, _ = customer_a
    con.execute("create or replace temp table keep as select * from transactions")
    try:
        assert result(health.run_checks(con, busy_month=20), "months_without_fraud") == "pass"
        con.execute("update transactions set is_fraud = false where month(event_ts) = 4")
        assert result(health.run_checks(con, busy_month=20), "months_without_fraud") == "warn"
    finally:
        con.execute("create or replace table transactions as select * from keep")


# --- Features ---

def test_sql_features_match_the_real_time_engine(customer_a):
    con, _ = customer_a
    r = engine_replay.replay(con, "2015-01-01", "2015-01-01", "2015-06-30")
    assert r["payments"] > 500
    assert r["feature_mismatches"] == 0
    assert common.scalar(con, "select max(card_attempts_10m) from features") > 1


def test_features_do_not_look_ahead(customer_a, config):
    """Removing the future must not change the past."""
    con, _ = customer_a
    columns = ", ".join(["txn_id", *features.MODEL_FEATURES])
    query = f"select {columns} from features where event_ts < '2015-05-01' order by txn_id"
    before = con.execute(query).df()
    con.execute("create or replace temp table everything as select * from transactions")
    try:
        con.execute("delete from transactions where event_ts >= '2015-05-01'")
        features.build(con, config)
        pd.testing.assert_frame_equal(before, con.execute(query).df())
    finally:
        con.execute("create or replace table transactions as select * from everything")
        features.build(con, config)


def test_merchant_fraud_waits_for_the_label_delay(customer_a):
    con, _ = customer_a
    assert common.scalar(con, "select max(merchant_frauds_60d) from features where event_ts < '2015-01-31'") == 0
    assert common.scalar(con, "select max(merchant_frauds_60d) from features") > 0


# --- Strategy, model and monitoring ---

def frame(n=20_000):
    rng = np.random.default_rng(3)
    fraud = rng.random(n) < 0.02
    return pd.DataFrame({"is_fraud": fraud, "amount": 10.0, "a": fraud & (rng.random(n) < 0.8),
                         "b": rng.random(n) < 0.5})


def test_rules_stay_in_budget_and_useless_rules_are_dropped(customer_a, tmp_path):
    con, _ = customer_a
    path = tmp_path / "rules.yaml"
    path.write_text("min_precision: 0.05\nmin_new_frauds: 10\nrules:\n"
                    "  - {id: good, description: d, when: a}\n  - {id: noise, description: d, when: b}\n")
    data = frame()
    pool = strategy.rule_pool(con, data, path)
    chosen = strategy.choose_rules(pool, data, 0.05)
    assert [r["id"] for r in chosen] == ["good"]
    assert strategy.measure(strategy.apply_rules(con, data, chosen), data)["alert_rate"] <= 0.05
    assert strategy.choose_rules(pool, data, 0.0001) == []


def test_threshold_never_breaks_the_budget_even_with_ties():
    scores = np.array([0.9, 0.5, 0.5, 0.5, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1])
    assert (scores >= model.threshold_for(scores, 0.2)).sum() == 1
    assert (scores >= model.threshold_for(scores, 0.4)).sum() == 4
    assert (scores >= model.threshold_for(scores, 0.0)).sum() == 0


def test_measure():
    m = strategy.measure([True, True, False, False],
                         pd.DataFrame({"is_fraud": [True, False, True, False], "amount": [30.0, 1, 10, 1]}))
    assert (m["recall"], m["precision"], m["false_alarms_per_fraud"], m["value_recall"]) == (0.5, 0.5, 1.0, 0.75)


def test_psi_is_zero_for_the_same_data_and_large_for_a_shift():
    x = np.random.default_rng(4).normal(size=5000)
    assert monitor.Reference(x).psi(x) == pytest.approx(0)
    assert monitor.Reference(x).psi(x + 1) > 0.25
