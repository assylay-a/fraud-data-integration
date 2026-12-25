"""Step 5: decide whether the data is fit for fraud detection."""
from __future__ import annotations

from .common import load_yaml, scalar

SCHEMA_FIELDS = "mappings/target_schema.yaml"


def run_checks(con, busy_month: int = 10_000) -> dict:
    results = []
    for check in load_yaml("checks/health.yaml")["checks"]:
        value = scalar(con, check["sql"].replace("{busy_month}", str(busy_month)))
        value = float(value or 0)
        ok = value <= check["max"] if "max" in check else value >= check["min"]
        limit = f"at most {check['max']}" if "max" in check else f"at least {check['min']}"
        results.append({
            "id": check["id"], "value": round(value, 5), "limit": limit,
            "result": "pass" if ok else check["severity"], "meaning": check["meaning"],
        })
    outcomes = {r["result"] for r in results}
    decision = "no-go" if "block" in outcomes else "go with conditions" if "warn" in outcomes else "go"
    return {"decision": decision, "checks": results}


def label_calendar(con) -> list[tuple]:
    """Payments and frauds per month. Gaps show where labels are missing."""
    return con.execute("""
        select strftime(event_ts, '%Y-%m') as month, count(*), sum(is_fraud::int)
        from transactions where event_ts is not null group by 1 order by 1""").fetchall()


def completeness(con) -> list[tuple]:
    """Share of rows filled in, for each target field."""
    fields = list(load_yaml(SCHEMA_FIELDS)["fields"])
    row = con.execute(
        "select " + ", ".join(f"avg(({f} is not null)::int)" for f in fields) + " from transactions"
    ).fetchall()[0]
    return list(zip(fields, row))
