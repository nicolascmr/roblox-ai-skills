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
    names = rows(d["joints"])
    check(len(set(names))==len(names),"unique channels")
    keys = rows(d["keys"])
    check(len(keys)>1 and keys[0]["t"]==0 and type(d["loop"]) is bool,"clip format")
    prev,issues,peak = None,[],0
    for key in keys:
        t = number(key["t"])
        values = [number(x,-10000,10000) for x in rows(key["angles"])]
        check(len(values)==len(names),"one angle per channel")
        if prev is not None:
            check(t>last,"increasing time required")
            for name,a,b in zip(names,prev,values):
                speed = abs(b-a)/(t-last)
                peak = max(peak,speed)
                if speed>number(d["peakDegPerSec"]):
                    issues.append([t,name,speed])
        prev,last = values,t
    if d["loop"] and keys[0]["angles"]!=prev:
        issues.append("loop seam")
    return {"duration":last,"peak":peak,"issues":issues}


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
