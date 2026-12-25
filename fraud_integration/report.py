"""Writes the reports in results/ from the numbers of the run."""
from __future__ import annotations

from .common import load_yaml, pct, save, table
from .health import completeness, label_calendar


def num(x) -> str:
    if isinstance(x, float):
        return f"{x:,.0f}" if x == int(x) else f"{x:,.4g}"
    return f"{x:,}" if isinstance(x, int) else str(x)


def integration(con, customer: str, name: str, mapping: dict, counts: dict, health: dict) -> None:
    schema = load_yaml("mappings/target_schema.yaml")
    rows = [(f"`{f}`", schema["fields"][f]["type"], "yes" if schema["fields"][f]["required"] else "",
             m["status"], m.get("note", "")) for f, m in mapping["fields"].items()]
    save(f"customer_{customer}_mapping.md",
         f"# {name}: field mapping\n\nGenerated from `mappings/customer_{customer}.yaml`, which also holds the SQL "
         "for each field. \"Assumed\" means the customer still has to confirm it.\n\n"
         + table(["Target field", "Type", "Required", "Status", "Note"], rows))

    rejected = sum(counts["rejected"].values())
    text = (f"# {name}: data health report\n\n**Decision: {health['decision']}**\n\n"
            f"{num(counts['source_rows'])} rows received, {num(counts['loaded'])} loaded and "
            f"{num(rejected)} rejected, so every row is accounted for.\n\n## Checks\n\n")
    order = {"block": 0, "warn": 1, "pass": 2}
    checks = sorted(health["checks"], key=lambda c: order[c["result"]])
    text += table(["Result", "Check", "Value", "Limit", "What it means"],
                  [(c["result"], f"`{c['id']}`", num(c["value"]), c["limit"], c["meaning"]) for c in checks])
    text += "\n## How complete each field is\n\n" + table(
        ["Field", "Filled"], [(f"`{f}`", pct(v)) for f, v in completeness(con)])
    calendar = [r for r in label_calendar(con) if r[0] >= "2015-01"]
    if calendar:
        text += ("\n## Fraud labels by month since 2015\n\nBusy months with no fraud at all are treated as missing "
                 "labels.\n\n" + table(["Month", "Transactions", "Frauds"], [(m, num(n), num(int(f))) for m, n, f in calendar]))
    save(f"customer_{customer}_health.md", text)


def issues(con, customer: str, name: str) -> None:
    text = f"# {name}: issue log\n\nEvery number comes from the query stored with the issue in `checks/issues_customer_{customer}.yaml`.\n"
    for i in load_yaml(f"checks/issues_customer_{customer}.yaml")["issues"]:
        values = con.execute(i["sql"]).fetchall()[0] if "sql" in i else ()
        text += (f"\n## {i['id']} {i['title']}\n\n- **Severity:** {i['severity']}\n"
                 f"- **Evidence:** {i['evidence'].format(*map(num, values))}.\n"
                 f"- **Impact:** {i['impact']}\n- **Action:** {i['action']}\n")
    save(f"customer_{customer}_issues.md", text)


RESULT_HEAD = ["Approach", "Alerts", "Alert rate", "Fraud caught", "Fraud value caught", "Alerts that are fraud", "False alarms per fraud"]


def result_row(label: str, m: dict) -> tuple:
    per = m["false_alarms_per_fraud"]
    return (label, num(m["alerts"]), pct(m["alert_rate"], 2), f"{num(m['frauds_caught'])} of {num(m['frauds'])} ({pct(m['recall'])})",
            pct(m["value_recall"]), pct(m["precision"]), "-" if per is None else f"{per:.1f}")


def detection(r: dict, config: dict) -> None:
    w, budget = config["windows"], pct(config["alert_budget"], 2)
    dates = lambda k: f"{w[k][0]} to {w[k][1]}"
    text = (f"# Customer A: fraud detection results\n\n"
            f"Purchases only. Rules and models were built on {dates('train')}, alert thresholds were set on "
            f"{dates('tune')} for a budget of {budget} of payments, and everything below was measured on "
            f"{dates('test')}.\n\n## Results on the test period\n\n"
            + table(RESULT_HEAD, [result_row(k, v) for k, v in r["test"].items()])
            + "\nThresholds were fixed before the test period, so alert rates there drift from the budget.\n"
            f"\nThe old model is the same model trained on {dates('old_train')}. The data is synthetic, so these "
            "figures show that the method works, not how much real fraud it would catch. The list of candidate rules was "
            "written after looking at yearly fraud totals that included 2019, so the rule results may be slightly flattering.\n\n## Chosen rules\n\n"
            + table(["Rule", "Description", "Extra alerts", "Extra fraud caught", "Precision of extra alerts"],
                    [(f"`{x['id']}`", x["description"], num(x["extra_alerts"]), num(x["extra_frauds"]), pct(x["extra_precision"]))
                     for x in r["rules"]])
            + "\nCounts are from the training period. \"Extra\" means not already caught by a rule above it.\n"
            "\n## Fraud caught at other alert budgets\n\n![Fraud caught against share of payments alerted](tradeoff.png)\n\n"
            + table(["Budget", *r["curve"][0]["recall"]], [(pct(c["budget"], 2), *(pct(v) for v in c["recall"].values())) for c in r["curve"]])
            + "\n## Model quality\n\n" + table(["Model", "Average precision", "ROC AUC", "Fraud rate"],
                [(k, f"{v['average_precision']:.3f}", f"{v['roc_auc']:.3f}", pct(v["fraud_rate"], 2)) for k, v in r["quality"].items()])
            + f"\n## Not covered\n\n{num(r['refund_frauds'])} frauds in the test period are on negative amounts. They are not scored and not counted above.\n")
    save("customer_a_detection.md", text)

    e = r["engine"]
    text = (f"# Customer A: rules engine replay\n\nThe starter rules, untuned, on {num(e['payments'])} purchases from "
            f"{config['engine_replay']['start']} to {config['engine_replay']['end']}.\n\n"
            f"- **Fraud caught:** {e['frauds_caught']} of {e['frauds']}, from {num(e['alerts'])} alerts.\n"
            f"- **Rules that can never run:** {len(e['rules_never_able_to_run'])} of {e['rules_total']}, because the customer does not send their fields: "
            + ", ".join(f"`{x}`" for x in e["rules_never_able_to_run"]) + ".\n"
            f"- **Feature agreement:** the engine and the SQL features disagreed on {e['feature_mismatches']} payments. "
            "Three behaviour counts were compared on every payment.\n\n## How often each rule fired\n\n"
            + table(["Rule", "Payments"], [(f"`{k}`", num(v)) for k, v in e["rules_fired"].items()]))
    save("customer_a_engine_replay.md", text)


def monitoring(old: list[dict], new: list[dict]) -> None:
    fresh = {m["month"]: m for m in new}
    rows = []
    for m in old:
        n = fresh.get(m["month"])
        rows.append((m["month"], num(m["frauds"]), pct(m["recall"]), pct(n["recall"]) if n else "-",
                     pct(m["alert_rate"], 2), f"{m['score_psi']:.3f}", f"`{m['worst_input']}` {m['worst_input_psi']:.3f}"))
    save("customer_a_monitoring.md",
         "# Customer A: model monitoring\n\nThe old model was trained on 2015 and 2016. The new model was trained on January "
         "to August 2018 and is shown only for months after its tuning window. PSI compares each month with the old model's training "
         "data: above 0.1 is worth a look, above 0.25 is a large shift.\n\n![Share of fraud caught each month](monitoring.png)\n\n"
         + table(["Month", "Frauds", "Caught by old model", "Caught by new model", "Old model alert rate", "Score PSI", "Most shifted input"], rows)
         + "\nMonths with no frauds have no usable labels.\n")
