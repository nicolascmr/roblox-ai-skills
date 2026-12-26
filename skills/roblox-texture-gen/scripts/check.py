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
    target,source = d["target"],d["source"]
    routes = {("MeshPart","prompt"):"generate_texture",("Model","prompt"):"generate_texture",
              ("BasePart","tile"):"generate_material",("MeshPart","image"):"upload_image"}
    route = routes[target,source]
    issues = []
    if source=="image":
        if d["assetType"]!="Image":
            issues.append("verify Image id")
        if max(count(d["width"],1),count(d["height"],1))>count(d["maxEdge"],1):
            issues.append("over budget")
    return {"route":route,"issues":issues}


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
