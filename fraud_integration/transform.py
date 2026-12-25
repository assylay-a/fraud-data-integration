"""Steps 3 and 4: apply a mapping file to turn raw data into the target schema."""
from __future__ import annotations

from .common import load_yaml, scalar

SCHEMA = "mappings/target_schema.yaml"


class MappingError(ValueError):
    pass


def check_mapping(mapping: dict, schema: dict) -> None:
    """Every target field must be mapped or marked unavailable, and nothing else."""
    missing = set(schema["fields"]) - set(mapping["fields"])
    unknown = set(mapping["fields"]) - set(schema["fields"])
    if missing or unknown:
        raise MappingError(f"not mapped: {sorted(missing)}, not in the schema: {sorted(unknown)}")
    for name, m in mapping["fields"].items():
        if m.get("status") not in ("confirmed", "assumed", "unavailable"):
            raise MappingError(f"{name}: status must be confirmed, assumed or unavailable")


def transform(con, mapping: dict, schema: dict | None = None) -> dict:
    schema = schema or load_yaml(SCHEMA)
    check_mapping(mapping, schema)

    columns = [r[0] for r in con.execute("describe raw_transactions").fetchall()]
    all_columns = ", ".join(f'"src_{i}"' for i in range(len(columns)))
    originals = ", ".join(f't."{c}" as "src_{i}"' for i, c in enumerate(columns))
    fields = ",\n  ".join(
        f"cast({m['expr']} as {schema['fields'][name]['type']}) as {name}"
        for name, m in ((n, mapping["fields"][n]) for n in schema["fields"])
    )
    reasons = " ".join(
        f"when {rule.format(all_source_columns=all_columns)} then '{reason}'"
        for reason, rule in mapping["rejects"].items()
    )
    names = ", ".join(schema["fields"])
    con.execute(f"""
        create or replace table staged as
        with mapped as (
            select t.source_row, {originals},
              {fields}
            from {mapping['source']}
        )
        select source_row, {names}, case {reasons} end as reject_reason from mapped
    """)
    con.execute(f"""create or replace table transactions as
        select source_row, {names} from staged where reject_reason is null""")
    con.execute("""create or replace table rejects as
        select source_row, reject_reason from staged where reject_reason is not null""")
    return {
        "source_rows": scalar(con, "select count(*) from raw_transactions"),
        "loaded": scalar(con, "select count(*) from transactions"),
        "rejected": dict(con.execute(
            "select reject_reason, count(*) from rejects group by 1 order by 1").fetchall()),
    }
