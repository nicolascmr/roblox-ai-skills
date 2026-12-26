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



def report(d):
    fps = count(d["fps"],1,240)
    cursor,issues,cuts = 0,[],[]
    for shot in rows(d["shots"]):
        start = count(shot["start"])
        stop = count(shot["end"],start+1)
        if start!=cursor:
            issues.append([shot["beat"],"gap or overlap",start-cursor])
        cuts.append([shot["beat"],start/fps,(stop-start)/fps])
        cursor = stop
    if cursor/fps>number(d["limitSeconds"]):
        issues.append("over budget")
    return {"seconds":cursor/fps,"cuts":cuts,"issues":issues}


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
