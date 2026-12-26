"""Validate effect tree structure only; never instantiate or evaluate it."""

import json
import math
import sys


def walk(node, parent, path, issues):
    cls = node["class"]
    if cls == "SurfaceAppearance" and parent != "MeshPart":
        issues.append([path, "SurfaceAppearance needs MeshPart"])
    if cls in ("Script", "LocalScript", "ModuleScript"):
        issues.append([path, "executable content"])
    for key, prop in node.get("props", {}).items():
        if not isinstance(prop, dict):
            continue
        for kind in ("ColorSequence", "NumberSequence"):
            if kind not in prop:
                continue
            seq = prop[kind]
            if type(seq) is not list or not 2 <= len(seq) <= 20:
                raise ValueError("sequence length")
            last = -1
            for row in seq:
                t, val = row[:2]
                if not 0 <= t <= 1 or last >= t:
                    issues.append([path, key, "time"])
                last = t
                if kind == "ColorSequence":
                    if len(val) != 3 or not all(0 <= c <= 1 for c in val):
                        issues.append([path, key, "color"])
                elif not math.isfinite(val) or (
                    len(row) > 2 and not 0 <= row[2] <= 1e9
                ):
                    issues.append([path, key, "range"])
            if seq[0][0] != 0 or last != 1:
                issues.append([path, key, "endpoints"])
    for i, child in enumerate(node.get("children", [])):
        walk(child, cls, path + "/" + str(i), issues)


try:
    raw = sys.stdin.buffer.read(500001)
    if len(raw) > 500000:
        raise ValueError("size")
    data = json.loads(raw)
    issues = []
    if not data["instances"]:
        raise ValueError("instances")
    for i, node in enumerate(data["instances"]):
        walk(node, None, str(i), issues)
    print(json.dumps({"issues": issues}))
    sys.exit(int(bool(issues)))
except (
    KeyError,
    IndexError,
    ValueError,
    TypeError,
    ArithmeticError,
    AttributeError,
    RecursionError,
):
    print("Invalid effect", file=sys.stderr)
    sys.exit(2)
