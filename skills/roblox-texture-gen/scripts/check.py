"""Offline check. Pass a JSON object via stdin. See example.json."""

import json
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


def label(s):
    check(
        type(s) is str and 1 <= len(s) <= 160 and s.isprintable() and s.strip(), "label"
    )
    return s


MODES = {}


def report(d):
    target, source = d["target"], d["source"]
    route = {
        ("MeshPart", "prompt"): "generate_texture",
        ("Model", "prompt"): "generate_texture",
        ("BasePart", "tile"): "generate_material",
        ("MeshPart", "image"): "upload_image",
    }[target, source]
    issues = []
    if source == "image":
        if d["assetType"] != "Image":
            issues.append("verify Image id")
        if max(count(d["width"], 1), count(d["height"], 1)) > count(d["maxEdge"], 1):
            issues.append("over budget")
        if d.get("surfaceAppearance"):
            issues.append("inspect SurfaceAppearance before setting TextureID")
        if "id" in d:
            ident = label(d["id"]).removeprefix("rbxassetid://")
            if not (ident.isascii() and ident.isdigit() and ident[0] != "0"):
                issues.append("unresolved asset id")
    if source == "tile" and "result" in d:
        r = d["result"]
        if label(r["base"]) != d.get("material") or label(r["name"]) != d.get(
            "variant"
        ):
            issues.append("material and variant must match result")
    return {"route": route, "issues": issues}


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
    if len(sys.argv) > 1:
        check(len(sys.argv) == 2 and sys.argv[1] in MODES, "unknown mode")
        print(MODES[sys.argv[1]](data, result))
    else:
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
