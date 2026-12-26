"""Offline check. Pass a JSON object via stdin. See example.json."""
import json
import math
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


import datetime
def wilson(k, n, z=1.96):
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)



def report(d):
    n = k = 0
    days = set()
    for c in rows(d["cohorts"]):
        day = datetime.date.fromisoformat(c["day"])
        check(day not in days,"duplicate cohort")
        days.add(day)
        size = count(c["eligible"],1)
        n += size
        k += count(c["returned"],0,size)
    return {"eligible":n,"returned":k,"rate":k/n,"wilson95":wilson(k,n)}


try:
    raw = sys.stdin.buffer.read(1_000_001)
    check(len(raw) <= 1_000_000, "input over 1 MB")
    data = json.loads(raw)
    check(type(data) is dict, "expected object")
    result = report(data)
    print(json.dumps(result, indent=2, allow_nan=False))
    if result.get("issues"):
        sys.exit(1)
except (ValueError, KeyError, TypeError, ArithmeticError, RecursionError, AttributeError) as error:
    print("Invalid input:", ascii(str(error)[:150]), file=sys.stderr)
    sys.exit(2)
