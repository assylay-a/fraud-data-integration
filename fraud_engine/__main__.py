"""Command line: check a rules file, score payments, or run a backtest."""
from __future__ import annotations

import argparse
import json
import sys

from .backtest import backtest, format_report, replay
from .ruleset import RuleSet


def read_rows(path: str) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{path} line {n}: {exc}") from None
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(prog="fraud_engine", description=__doc__)
    parser.add_argument("command", choices=["check", "score", "backtest"])
    parser.add_argument("payments", nargs="?", help="JSON Lines file, one payment per line")
    parser.add_argument("--rules", default="rules/card_payments.yaml")
    args = parser.parse_args()
    if args.command != "check" and not args.payments:
        parser.error(f"{args.command} needs a payments file")
    try:
        ruleset = RuleSet.load(args.rules)
        if args.command == "check":
            print(f"OK: {len(ruleset.rules)} rules, version {ruleset.version}")
        elif args.command == "score":
            for _, _, decision in replay(ruleset, read_rows(args.payments)):
                print(json.dumps(decision.to_dict()))
        else:
            print(format_report(backtest(ruleset, read_rows(args.payments))))
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
