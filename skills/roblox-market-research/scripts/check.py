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


import statistics

def report(d):
    games = {}
    for row in rows(d["games"]):
        key = row["universe"]
        check(isinstance(key,str) and key.isascii() and key.isdigit() and key[0]!='0' and key not in games,"duplicate or invalid universe")
        games[key] = count(row["ccu"])
    total = sum(games.values())
    check(total>0,"zero audience")
    return {"sample":len(games),"ccu":total,"leaderShare":max(games.values())/total,
            "hhi":round(sum((10000*v*v)/(total*total) for v in games.values()),2),
            "median":statistics.median(games.values())}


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
