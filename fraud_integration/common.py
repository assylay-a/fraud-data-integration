"""Settings, database connections and small helpers."""
from __future__ import annotations

import json
import os
from pathlib import Path

import duckdb
import yaml

ROOT = Path(__file__).resolve().parent.parent


def load_yaml(path) -> dict:
    with open(ROOT / path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def connect(config: dict, customer: str) -> duckdb.DuckDBPyConnection:
    """Open the work database, with the customer's own schema as the default."""
    path = ROOT / config["database"]
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    con.execute(f"create schema if not exists cust_{customer}")
    con.execute(f"use cust_{customer}")
    # Set TOKEN_SALT for real data, and keep it secret. With the public default,
    # anyone could rebuild the tokens from a list of card numbers.
    con.execute("set variable token_salt = ?", [os.environ.get("TOKEN_SALT", "demo-only")])
    return con


def scalar(con, sql: str):
    return con.execute(sql).fetchall()[0][0]  # fetchone() would leave the result open


def save(name: str, content, folder: str = "results") -> Path:
    path = ROOT / folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(content, str):
        content = json.dumps(content, indent=2, default=str) + "\n"
    path.write_text(content, encoding="utf-8")
    return path


def table(headers: list[str], rows) -> str:
    """A Markdown table."""
    lines = ["| " + " | ".join(headers) + " |", "|" + " --- |" * len(headers)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def pct(x, digits: int = 1) -> str:
    return "-" if x is None else f"{100 * x:.{digits}f}%"
