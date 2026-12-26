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
    wallet = number(d["start"])
    seconds = number(d["secondsPerRun"],.01)
    rewards = [number(v) for v in rows(d["rewards"])]
    prices = [number(p,.01) for p in rows(d["prices"])]
    milestones = []
    for i in range(count(d["maxRuns"],1,100000)+1):
        if i:
            wallet += rewards[(i-1)%len(rewards)]
        while len(milestones)<len(prices) and wallet>=prices[len(milestones)]:
            wallet -= prices[len(milestones)]
            milestones.append({"run":i,"minutes":round(i*seconds/60,3)})
        if len(milestones)==len(prices):
            break
    return {"purchases":milestones,"issues":["unreachable in horizon"] if len(milestones)<len(prices) else []}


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
