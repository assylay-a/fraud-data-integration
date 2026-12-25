"""Command line.

    python -m fraud_integration integrate a   load, map and health check a customer
    python -m fraud_integration detect a      features, rules, model, monitoring
    python -m fraud_integration all           everything, for both customers
"""
from __future__ import annotations

import argparse

from . import charts, engine_replay, features, health, load, model, monitor, report, strategy, transform
from .common import connect, load_yaml, save, scalar

RULES, NEW, OLD, BOTH = "Rules only", "New model", "Old model", "Old model plus rules"


def integrate(config: dict, customer: str) -> str:
    settings = config["customers"][customer]
    load.download(config, customer)
    con = connect(config, customer)
    print(f"{settings['name']}: loading")
    load.load(con, config, customer)
    mapping = load_yaml(settings["mapping"])
    counts = transform.transform(con, mapping)
    result = health.run_checks(con)
    report.integration(con, customer, settings["name"], mapping, counts, result)
    if customer == "a":
        report.issues(con, customer, settings["name"])
    con.close()
    print(f"{settings['name']}: {result['decision']}")
    return result["decision"]


def detect(config: dict, customer: str) -> None:
    con = connect(config, customer)
    if health.run_checks(con)["decision"] == "no-go":
        raise SystemExit("The health check says no-go, so nothing is scored.")
    print("Building features")
    features.build(con, config)
    frames = {name: features.window(con, dates) for name, dates in config["windows"].items()}
    tune, test, budget = frames["tune"], frames["test"], config["alert_budget"]

    print("Choosing rules and training models")
    pool = strategy.rule_pool(con, frames["train"])
    rules = strategy.choose_rules(pool, frames["train"], budget)
    models = {NEW: model.train(frames["train"]), OLD: model.train(frames["old_train"])}
    tuned = {k: model.score(m, tune) for k, m in models.items()}
    scored = {k: model.score(m, test) for k, m in models.items()}
    cuts = {k: model.threshold_for(tuned[k], budget) for k in models}

    split = {k: model.combine(con, tune, tuned[k], rules, budget) for k in models}
    with_rules = {k: strategy.apply_rules(con, test, rules[: s["rules"]]) | (scored[k] >= s["threshold"])
                  for k, s in split.items()}
    results = {
        "rules": rules, "split": split,
        "test": {
            RULES: strategy.measure(strategy.apply_rules(con, test, rules), test),
            NEW: strategy.measure(scored[NEW] >= cuts[NEW], test),
            OLD: strategy.measure(scored[OLD] >= cuts[OLD], test),
            BOTH: strategy.measure(with_rules[OLD], test),
        },
        "quality": {f"{k}, test period": model.quality(scored[k], test) for k in models},
        "refund_frauds": scalar(con, "select count(*) from transactions where is_fraud and txn_type = 'refund' "
                                f"and event_ts::date between '{config['windows']['test'][0]}' and '{config['windows']['test'][1]}'"),
        "curve": [],
    }
    for b in config["curve_budgets"]:
        at = {RULES: strategy.apply_rules(con, test, strategy.choose_rules(pool, frames["train"], b))}
        at |= {k: scored[k] >= model.threshold_for(tuned[k], b) for k in (NEW, OLD)}
        measured = {k: strategy.measure(v, test) for k, v in at.items()}
        results["curve"].append({"budget": b, "recall": {k: v["recall"] for k, v in measured.items()},
                                 "alert_rate": {k: v["alert_rate"] for k, v in measured.items()}})

    print("Replaying the rules engine")
    results["engine"] = engine_replay.replay(con, **config["engine_replay"])

    print("Monitoring")
    later = features.window(con, ["2017-11-01", "2020-02-29"])
    old_train_scores = model.score(models[OLD], frames["old_train"])
    old = monitor.by_month(later, model.score(models[OLD], later), cuts[OLD], frames["old_train"], old_train_scores)
    recent = later[later["event_ts"] >= "2018-12-01"].reset_index(drop=True)
    new = monitor.by_month(recent, model.score(models[NEW], recent), cuts[NEW], frames["train"],
                           model.score(models[NEW], frames["train"]))
    results |= {"monitoring_old": old, "monitoring_new": new}

    save("customer_a_detection.json", results)
    charts.tradeoff(results["curve"], "A model trained on current fraud catches most of it")
    charts.monitoring(old, new, "The old model misses most new fraud, month after month")
    report.detection(results, config)
    report.monitoring(old, new)
    con.close()


def main() -> None:
    parser = argparse.ArgumentParser(prog="fraud_integration", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["integrate", "detect", "all"])
    parser.add_argument("customer", nargs="?", choices=["a", "b"], default="a")
    args = parser.parse_args()
    config = load_yaml("config.yaml")
    if args.command == "all":
        integrate(config, "b")
        integrate(config, "a")
        detect(config, "a")
    elif args.command == "integrate":
        integrate(config, args.customer)
    else:
        detect(config, args.customer)


if __name__ == "__main__":
    main()
