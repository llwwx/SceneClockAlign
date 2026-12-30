"""Maximize one-to-one scene matches, then minimize timestamp distance."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "SceneClockAlign"
TAGLINE = "Maximize one-to-one scene matches, then minimize timestamp distance."


def _micros(a, b):
    delta = abs(a - b)
    return ((delta.days * 86400) + delta.seconds) * 1_000_000 + delta.microseconds


def _align(a, b, tol):
    """Optimize cardinality first, then total absolute distance in integer microseconds."""
    n, m = len(a), len(b)
    dp = [[(0, 0)] * (m + 1) for _ in range(n + 1)]
    prev = [[""] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        for j in range(m + 1):
            choices = []
            if i:
                choices.append((dp[i - 1][j], "L"))
            if j:
                choices.append((dp[i][j - 1], "R"))
            if i and j:
                d = _micros(a[i - 1][0], b[j - 1][0])
                if d / 1_000_000 <= tol:
                    c, v = dp[i - 1][j - 1]
                    choices.append(((c + 1, v - d), "M"))
            if choices:
                dp[i][j], prev[i][j] = max(choices)
    i, j = n, m
    pairs = []
    ua = []
    ub = []
    while i or j:
        k = prev[i][j]
        if k == "M":
            pairs.append(
                {
                    "left": a[i - 1][1],
                    "right": b[j - 1][1],
                    "seconds": _micros(a[i - 1][0], b[j - 1][0]) / 1_000_000,
                }
            )
            i -= 1
            j -= 1
        elif k == "L":
            ua.append(a[i - 1][1])
            i -= 1
        else:
            ub.append(b[j - 1][1])
            j -= 1
    return pairs[::-1], ua[::-1], ub[::-1], -dp[n][m][1]


def _groups(data, side, field):
    from datetime import datetime, timezone

    entries = rows(data, side)
    if len(entries) > 500:
        raise ValueError("500 scene limit")
    seen = set()
    grouped = {}
    for record in entries:
        key = record["id"]
        when = datetime.fromisoformat(record["time"])
        if not isinstance(key, str) or not key or key in seen or when.utcoffset() is None:
            raise ValueError("unique id and explicit timezone required")
        seen.add(key)
        group = record.get(field) if field else ""
        if field and (not isinstance(group, str) or not group.strip()):
            raise ValueError(f"missing or invalid {field} on {side} scene {key}")
        grouped.setdefault(group, []).append((when.astimezone(timezone.utc), key))
    return grouped


def analyze(data, base_dir):
    field = data.get("match_by")
    if "match_by" in data and (not isinstance(field, str) or not field.strip()):
        raise ValueError("match_by must be a field name")
    a, b = _groups(data, "left", field), _groups(data, "right", field)
    tol = num(data["tolerance_seconds"])
    if tol < 0:
        raise ValueError("negative tolerance")
    pairs, ua, ub = [], [], []
    total = 0
    partitions = []
    for key in sorted(a.keys() | b.keys()):
        matched, left, right, distance = _align(sorted(a.get(key, [])), sorted(b.get(key, [])), tol)
        if field:
            partitions.append(
                {
                    "value": key,
                    "pairs": len(matched),
                    "unmatched_left": left,
                    "unmatched_right": right,
                }
            )
            for pair in matched:
                pair["group"] = key
        pairs.extend(matched)
        ua.extend(left)
        ub.extend(right)
        total += distance
    summary = {
        "pairs": len(pairs),
        "unmatched_left": len(ua),
        "unmatched_right": len(ub),
        "total_seconds": total / 1_000_000,
    }
    details = {"pairs": pairs, "unmatched_left": ua, "unmatched_right": ub}
    if field:
        summary["groups"] = len(partitions)
        details["groups"] = partitions
    return report(not (ua or ub), summary, details)


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
