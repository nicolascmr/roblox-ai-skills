"""Offline decisions report. JSON in, JSON out."""

import json
import sys


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def rows(items, limit=500):
    check(type(items) is list and 0 < len(items) <= limit, "empty or oversized list")
    return items


def label(s):
    check(
        type(s) is str and 1 <= len(s) <= 160 and s.isprintable() and s.strip(), "label"
    )
    return s


def report(d):
    check(set(d) == {"cases"}, "decision fields")
    # Compare outcomes from the same fixture, including the independent project rule.
    issues = []
    observed = {}
    for case in rows(d["cases"]):
        name = label(case["name"])
        check(name not in observed, "duplicate case")
        check(
            set(case)
            <= {"name", "expected", "client", "server", "changed", "expectedChange"},
            "case fields",
        )
        expected = case["expected"]
        check(type(expected) is bool, "expected boolean")
        flags = []
        for side in ("client", "server"):
            decision = case[side]
            check(decision is None or type(decision) is bool, "boolean or null")
            if decision is None:
                flags.append(side + " unobserved")
            elif decision != expected:
                flags.append(side + " unexpected decision")
        if (
            None not in (case["client"], case["server"])
            and case["client"] != case["server"]
        ):
            flags.append("client/server disagreement")
        changed = case.get("changed")
        check(changed is None or type(changed) is bool, "changed boolean or null")
        wanted = case.get("expectedChange", False if not expected else None)
        if "expectedChange" in case:
            check(type(wanted) is bool, "expectedChange boolean")
        if wanted is not None and changed != wanted:
            flags.append(
                "mutation unobserved" if changed is None else "unexpected mutation"
            )
        observed[name] = flags
        issues.extend([name, f] for f in flags)
    return dict(checked=len(observed), cases=observed, issues=issues)


def unique(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), "duplicate key")
    return result


try:
    raw = sys.stdin.buffer.read(1_000_001)
    check(len(raw) <= 1_000_000, "input over 1 MB")
    data = json.loads(
        raw,
        object_pairs_hook=unique,
        parse_constant=lambda _: check(False, "non-finite number"),
    )
    check(type(data) is dict, "expected object")
    result = report(data)
    check(len(sys.argv) == 1, "no arguments")
    print(json.dumps(result, indent=2, allow_nan=False))
    if result.get("issues"):
        sys.exit(1)
except (
    ValueError,
    KeyError,
    TypeError,
    ArithmeticError,
    RecursionError,
    AttributeError,
    IndexError,
) as error:
    print("Invalid input:", ascii(str(error)[:150]), file=sys.stderr)
    sys.exit(2)
