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


import re

def report(d):
    bank,issues = {},[]
    check(type(d["roles"]) is dict and d["roles"],"roles")
    for role,sounds in d["roles"].items():
        check(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,62}",role),"role")
        valid = []
        for s in rows(sounds):
            ident = s["id"]
            check(re.fullmatch(r"[1-9][0-9]{0,18}",ident),"asset id")
            if s["loaded"] is True and 0<number(s["seconds"])<=number(d["maxSeconds"]) and ident not in valid:
                valid.append(ident)
        if len(valid)<count(d["minVariants"],1):
            issues.append(role)
        bank[role] = ["rbxassetid://"+v for v in valid]
    return {"bank":bank,"issues":issues}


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
