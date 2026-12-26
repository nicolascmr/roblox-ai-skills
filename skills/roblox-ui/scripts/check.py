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
    def rect(box):
        x,y,w,h = box
        number(x,-100000)
        number(y,-100000)
        return x,y,x+number(w,.01),y+number(h,.01)
    left,top,right,bottom = rect(d["safe"])
    gap,minimum = number(d["gap"]),number(d["minTouch"])
    seen,issues = {},[]
    for item in rows(d["items"]):
        name = item["name"]
        check(isinstance(name,str) and name and name not in seen, "unique name required")
        x,y,r,b = rect(item["rect"])
        if x < left or y < top or r > right or b > bottom:
            issues.append([name,"outside safe rect"])
        if item.get("touch") and min(r-x,b-y) < minimum:
            issues.append([name,"small touch target"])
        for other,(u,v,s,t) in seen.items():
            space = max(u-r,x-s,v-b,y-t)
            if space < gap:
                issues.append([name,other,"gap",space])
        seen[name] = x,y,r,b
    return {"checked":len(seen),"issues":issues}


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
