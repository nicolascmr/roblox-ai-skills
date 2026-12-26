"""Offline check. Pass a JSON object via stdin. See example.json."""

import datetime
import json
import statistics
import sys


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(n, low=0, high=10**12):
    check(type(n) in (float, int) and low <= n <= high, "numeric range")
    return n


def count(n, low=0, high=10**12):
    check(type(n) is int, "expected integer")
    return number(n, low, high)


def rows(items, limit=500):
    check(type(items) is list and 0 < len(items) <= limit, "empty or oversized list")
    return items


def label(s):
    check(
        type(s) is str and 1 <= len(s) <= 160 and s.isprintable() and s.strip(), "label"
    )
    return s


MODES = {}


def snapshot(games, on, target):
    values = {}
    groups = {}
    for g in rows(games, 5000):
        key = label(g["universe"])
        check(
            key.isascii() and key.isdigit() and key[0] != "0" and key not in values,
            "duplicate or invalid universe",
        )
        ccu = count(g.get("ccu", g.get("playing")))
        values[key] = ccu
        group = label(g.get("kind", "unclassified"))
        age = "unknown"
        if "created" in g:
            days = (on - datetime.date.fromisoformat(g["created"][:10])).days
            check(days >= 0, "creation after observation")
            age = "0-30" if days <= 30 else "31-180" if days <= 180 else "181+"
        groups.setdefault((group, age), []).append(ccu)
    total = sum(values.values())
    check(total > 0, "zero audience")
    cohorts = [
        dict(
            kind=k[0],
            ageDays=k[1],
            sample=len(v),
            median=statistics.median(v),
            shareAtTarget=sum(x >= target for x in v) / len(v),
        )
        for k, v in sorted(groups.items())
    ]
    return values, dict(
        sample=len(values),
        ccu=total,
        leaderShare=max(values.values()) / total,
        hhi=round(sum(10000 * (v / total) ** 2 for v in values.values()), 2),
        median=statistics.median(values.values()),
        cohorts=cohorts,
    )


def report(d):
    day = datetime.date.fromisoformat(d["day"])
    target = count(d.get("target", 1000), 1)
    values, result = snapshot(d["games"], day, target)
    if "before" in d:
        before = d["before"]
        prevday = datetime.date.fromisoformat(before["day"])
        check(prevday < day, "chronology")
        prev, metrics = snapshot(before["games"], prevday, target)
        shared = prev.keys() & values.keys()
        result.update(
            days=(day - prevday).days,
            previous=metrics,
            added=sorted(values.keys() - prev.keys()),
            missing=sorted(prev.keys() - values.keys()),
            changes={s: values[s] - prev[s] for s in sorted(shared)},
            matchedDelta=sum(values[s] - prev[s] for s in shared),
        )
    return result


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
    if len(sys.argv) > 1:
        check(len(sys.argv) == 2 and sys.argv[1] in MODES, "unknown mode")
        print(MODES[sys.argv[1]](data, result))
    else:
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
