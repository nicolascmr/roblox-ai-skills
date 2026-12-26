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


WEIGHTS = {
    "demand": 10,
    "room": 12,
    "first_minutes": 15,
    "return_hook": 12,
    "cold_start": 10,
    "depth": 10,
    "scope": 8,
    "discovery": 8,
    "money": 7,
    "risk": 8,
}

def report(d):
    scores = d["scores"]
    check(type(scores) is dict and scores.keys()==WEIGHTS.keys(), "ten dimensions required")
    check(type(d["blockers"]) is list,"list of blockers")
    loss = {k:w*(10-number(scores[k],0,10))/10 for k,w in WEIGHTS.items()}
    return {"score":round(100-sum(loss.values()),2),"largestGaps":sorted(loss,key=loss.get,reverse=True)[:3],
            "issues":d["blockers"]}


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
