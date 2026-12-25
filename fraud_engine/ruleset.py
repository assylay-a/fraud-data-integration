"""Loads and checks the rules file, and evaluates conditions.

A condition is one of:
    {field: amount_base, op: gte, value: 500}
    {field: ip_country, op: ne, other_field: card_country}
    {field: card_id, op: in_list, value: blocked_cards}
    {all: [...]}, {any: [...]}, {not: {...}}

A condition is true, false or unknown. It is unknown when a field it needs is
missing, and a rule only fires when its condition is true, so `not` never
turns missing data into a hit.
"""
from __future__ import annotations

import operator
from dataclasses import dataclass
from pathlib import Path

import yaml

from .history import FEATURE_TYPES
from .models import FIELD_TYPES

COMPARE = {
    "eq": operator.eq, "ne": operator.ne,
    "gt": operator.gt, "gte": operator.ge, "lt": operator.lt, "lte": operator.le,
}
MEMBERSHIP = {"in", "not_in", "in_list", "not_in_list"}
ACTIONS = {"score", "review", "decline"}
MODES = {"live", "shadow"}
TYPES = {**FIELD_TYPES, **FEATURE_TYPES}


class RuleSetError(ValueError):
    """The rules file is wrong. Nothing is scored with a broken rules file."""


def _type_of(value) -> str:
    if isinstance(value, bool):
        return "flag"
    if isinstance(value, (int, float)):
        return "number"
    return "text" if isinstance(value, str) else type(value).__name__


def _only_keys(data, allowed: set, where: str) -> None:
    if not isinstance(data, dict):
        raise RuleSetError(f"{where}: expected a mapping")
    extra = sorted(str(k) for k in data.keys() - allowed)
    if extra:
        raise RuleSetError(f"{where}: unknown keys: {', '.join(extra)}")


def _mapping(data, where: str) -> dict:
    if data is not None and not isinstance(data, dict):
        raise RuleSetError(f"{where}: expected a mapping")
    return data or {}


def _number(value, where: str) -> float:
    if _type_of(value) != "number":
        raise RuleSetError(f"{where} must be a number")
    return value


def _check_type(value, field: str, where: str) -> None:
    if _type_of(value) != TYPES[field]:
        hint = " (put quotes around country codes such as \"NO\")" if isinstance(value, bool) else ""
        raise RuleSetError(f"{where}: {field} is a {TYPES[field]}, but got {value!r}{hint}")


def _check_condition(cond, lists: dict, where: str) -> None:
    if not isinstance(cond, dict):
        raise RuleSetError(f"{where}: a condition must be a mapping")
    for word in ("all", "any"):
        if word in cond:
            _only_keys(cond, {word}, where)
            if not isinstance(cond[word], list) or not cond[word]:
                raise RuleSetError(f"{where}: '{word}' needs a list with at least one condition")
            for child in cond[word]:
                _check_condition(child, lists, where)
            return
    if "not" in cond:
        _only_keys(cond, {"not"}, where)
        return _check_condition(cond["not"], lists, where)

    _only_keys(cond, {"field", "op", "value", "other_field"}, where)
    field, op = cond.get("field"), cond.get("op")
    if field not in TYPES:
        raise RuleSetError(f"{where}: unknown field {field!r}")
    if op not in COMPARE and op not in MEMBERSHIP:
        raise RuleSetError(f"{where}: unknown op {op!r}")
    if ("value" in cond) == ("other_field" in cond):
        raise RuleSetError(f"{where}: give either 'value' or 'other_field'")
    if op in ("gt", "gte", "lt", "lte") and TYPES[field] != "number":
        raise RuleSetError(f"{where}: {op} needs a number field, and {field} is a {TYPES[field]}")

    if "other_field" in cond:
        other = cond["other_field"]
        if op not in COMPARE or TYPES.get(other) != TYPES[field]:
            raise RuleSetError(f"{where}: cannot compare {field} with {other!r} using {op}")
    elif op in ("in_list", "not_in_list"):
        if cond["value"] not in lists:
            raise RuleSetError(f"{where}: unknown list {cond['value']!r}")
        for item in lists[cond["value"]]:
            _check_type(item, field, where)
    elif op in ("in", "not_in"):
        if not isinstance(cond["value"], list):
            raise RuleSetError(f"{where}: {op} needs a list of values")
        for item in cond["value"]:
            _check_type(item, field, where)
    else:
        _check_type(cond["value"], field, where)


@dataclass(frozen=True)
class Rule:
    id: str
    description: str
    when: dict
    action: str
    points: int
    mode: str

    def fields(self) -> list[str]:
        found: list[str] = []

        def walk(cond):
            for child in cond.get("all") or cond.get("any") or ([cond["not"]] if "not" in cond else []):
                walk(child)
            found.extend(cond[k] for k in ("field", "other_field") if k in cond)

        walk(self.when)
        return list(dict.fromkeys(found))


@dataclass(frozen=True)
class RuleSet:
    version: str
    base_currency: str
    fx_rates: dict
    review_at: float
    decline_at: float
    lists: dict
    rules: tuple[Rule, ...]

    @classmethod
    def load(cls, path: str | Path) -> "RuleSet":
        try:
            data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise RuleSetError(f"{path} is not valid YAML: {exc}") from None
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: dict) -> "RuleSet":
        keys = {"version", "base_currency", "fx_rates", "thresholds", "lists", "rules"}
        _only_keys(data, keys, "rules file")
        missing = sorted(keys - {"lists"} - data.keys())
        if missing:
            raise RuleSetError(f"rules file: missing {', '.join(missing)}")

        _only_keys(data["thresholds"], {"review", "decline"}, "thresholds")
        review = _number(data["thresholds"].get("review"), "thresholds.review")
        decline = _number(data["thresholds"].get("decline"), "thresholds.decline")
        if not 0 < review < decline <= 100:
            raise RuleSetError("thresholds must satisfy 0 < review < decline <= 100")

        for code, rate in _mapping(data["fx_rates"], "fx_rates").items():
            if _number(rate, f"fx_rates.{code}") <= 0:
                raise RuleSetError(f"fx_rates.{code} must be above zero")
        if (data["fx_rates"] or {}).get(data["base_currency"]) != 1:
            raise RuleSetError("fx_rates must list the base currency with rate 1")

        lists = {}
        for name, items in _mapping(data.get("lists"), "lists").items():
            if not isinstance(items or [], list):
                raise RuleSetError(f"lists.{name} must be a list")
            lists[name] = frozenset(items or ())
        if not isinstance(data["rules"], list):
            raise RuleSetError("rules must be a list")
        rules, seen = [], set()
        for i, raw in enumerate(data["rules"]):
            _only_keys(raw, {"id", "description", "when", "action", "points", "mode"}, f"rule {i + 1}")
            rule_id = raw.get("id")
            where = f"rule {rule_id or i + 1}"
            if not isinstance(rule_id, str) or not raw.get("description"):
                raise RuleSetError(f"{where}: id and description are required")
            if rule_id in seen:
                raise RuleSetError(f"{where}: id is used twice")
            seen.add(rule_id)
            action, mode = raw.get("action"), raw.get("mode", "live")
            if action not in ACTIONS or mode not in MODES:
                raise RuleSetError(f"{where}: bad action {action!r} or mode {mode!r}")
            if (action == "score") != ("points" in raw):
                raise RuleSetError(f"{where}: 'points' goes with action 'score', and only there")
            points = _number(raw.get("points", 0), f"{where}: points")
            _check_condition(raw.get("when"), lists, where)
            rules.append(Rule(rule_id, raw["description"], raw["when"], action, points, mode))
        if not rules:
            raise RuleSetError("rules file: there are no rules")
        return cls(
            str(data["version"]), data["base_currency"], data["fx_rates"], review, decline,
            lists, tuple(rules),
        )

    def test(self, cond: dict, facts: dict) -> bool | None:
        """True, False, or None when a needed field is missing."""
        if "all" in cond or "any" in cond:
            word = "all" if "all" in cond else "any"
            results = [self.test(c, facts) for c in cond[word]]
            settles = word == "any"  # one True settles `any`, one False settles `all`
            if settles in results:
                return settles
            return None if None in results else not settles
        if "not" in cond:
            result = self.test(cond["not"], facts)
            return None if result is None else not result

        left = facts.get(cond["field"])
        if left is None:
            return None
        op = cond["op"]
        if op in COMPARE:
            right = facts.get(cond["other_field"]) if "other_field" in cond else cond["value"]
            return None if right is None else COMPARE[op](left, right)
        group = self.lists[cond["value"]] if op.endswith("_list") else cond["value"]
        return (left in group) == (not op.startswith("not_"))
