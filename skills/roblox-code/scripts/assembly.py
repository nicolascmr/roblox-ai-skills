"""Offline assembly report. JSON in, JSON out."""

import json
import sys


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def rows(items, limit=500):
    check(type(items) is list and 0 < len(items) <= limit, "empty or oversized list")
    return items


def label(s):
    check(
        type(s) is str and 1 <= len(s) <= 160 and s.isprintable() and s.strip(), "label"
    )
    return s


def vector(v, low):
    check(type(v) is list and len(v) == 3, "XYZ")
    check(all(type(x) is int and low <= x <= 100000 for x in v), "grid bounds")
    return v


def report(d):
    # Half-open integer boxes in one frame, after applying each quarter turn.
    boxes, links, issues = {}, {}, []
    rule = d.get("contact", "face")
    check(rule in ("face", "edge", "corner"), "contact")
    for p in rows(d["parts"], 256):
        name = label(p["name"])
        check(name not in boxes, "duplicate part")
        lo = vector(p["min"], -100000)
        size = vector(p["size"], 1)
        hi = [x + w for x, w in zip(lo, size)]
        links[name] = []
        for other, (a, b) in boxes.items():
            overlap = [min(j, y) - max(i, x) for i, j, x, y in zip(lo, hi, a, b)]
            if min(overlap) > 0:
                issues.append([name, other, "overlap"])
            elif min(overlap) == 0 and overlap.count(0) <= {"face": 1, "edge": 2, "corner": 3}[rule]:
                links[name].append(other)
                links[other].append(name)
        boxes[name] = lo, hi
    root = label(d["root"])
    check(root in boxes, "missing root")
    pending, connected = [root], {root}
    while pending:
        for node in links[pending.pop()]:
            if node not in connected:
                connected.add(node)
                pending.append(node)
    detached = sorted(set(boxes) - connected)
    if detached:
        issues.append(["detached", detached])
    floor = vector(d.get("minimum", [1, 1, 1]), 1)
    dims = [max(floor[k], max(b[k] for a, b in boxes.values()) -
                min(a[k] for a, b in boxes.values())) for k in range(3)]
    result = dict(issues=issues, detached=detached, size=dims)
    if "baseline" in d:
        x, y, z = vector(d["baseline"], 1)
        ratio = dims[0] * dims[2] / (x * z)
        result.update(areaRatio=ratio, volumeRatio=ratio * dims[1] / y)
        if "maxAreaRatio" in d:
            limit = d["maxAreaRatio"]
            check(type(limit) in (float, int) and 0 < limit <= 10**12, "limit")
            if ratio > limit:
                issues.append(["footprint", ratio])
    else:
        check("maxAreaRatio" not in d, "missing baseline")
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
    check(len(sys.argv) == 1, "no arguments")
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
