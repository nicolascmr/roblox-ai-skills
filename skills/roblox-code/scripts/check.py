"""Offline check. Pass a JSON object via stdin. See example.json."""

import json
import re
import sys
from pathlib import Path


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
DROPPED = ("Position", "Orientation", "Rotation")
# Only 3D parts are placed this way: a GUI object's Position and Rotation are real, serialized properties.
PARTS = (
    "Part",
    "MeshPart",
    "WedgePart",
    "CornerWedgePart",
    "TrussPart",
    "SpawnLocation",
    "Seat",
    "VehicleSeat",
)


def walk(node: dict, path: str, out: list[str], depth=0) -> None:
    name = node.get("name") or node.get("Name") or "?"
    check(depth <= 64 and len(path) <= 1600 and len(out) < 500, "split model")
    label(name)
    here = f"{path}/{name}"
    props = node.get("properties") or node.get("Properties") or {}
    is_part = (node.get("className") or node.get("ClassName")) in PARTS
    for key in DROPPED if is_part else ():
        if key in props:
            out.append(f"{here}: {key} is dropped by Rojo, set CFrame")
    for child in node.get("children") or node.get("Children") or []:
        walk(child, here, out, depth + 1)


def report(d):
    issues = []
    if "model" in d:
        check(type(d["model"]) is dict, "model")
        walk(d["model"], "root", issues)
    if "sources" in d:
        check(len(d.get("forbidden", [])) <= 20, "forbidden list")
        for unit in rows(d["sources"]):
            name = label(unit["path"])
            source = unit["source"]
            check(type(source) is str, "source")
            if d.get("strict") and not source.lstrip().startswith("--!strict"):
                issues.append([name, "missing strict"])
            for i, line in enumerate(source.splitlines(), 1):
                check(len(issues) < 500, "split diagnostics")
                line = line.partition("--")[0]
                if (
                    re.search(
                        r"""Instance\s*\.new\s*\(\s*["'](?:RemoteEvent|UnreliableRemoteEvent|RemoteFunction)["']""",
                        line,
                    )
                    and d.get("registry")
                    and name != d["registry"]
                ):
                    issues.append([name, i, "verify remote outside registry"])
                for word in d.get("forbidden", []):
                    check(
                        len(d["forbidden"]) <= 20 and len(label(word)) <= 64,
                        "forbidden list",
                    )
                    if word in line:
                        issues.append([name, i, word])
    check("model" in d or "sources" in d or "config" in d, "model / sources / config")
    return {"issues": issues}


def luau(v, depth=0):
    check(depth < 20, "depth")
    if type(v) is str:
        check(v.isprintable(), "printable string")
        return json.dumps(v, ensure_ascii=False)
    if type(v) is bool:
        return "true" if v else "false"
    if type(v) in (float, int):
        return str(number(v, -(10**12)))
    if type(v) is list:
        return "{" + ", ".join(luau(x, depth + 1) for x in v) + "}"
    check(type(v) is dict, "null not supported")
    return (
        "{"
        + ", ".join("[" + luau(k) + "] = " + luau(x, depth + 1) for k, x in v.items())
        + "}"
    )


def export(d, result):
    check(not result["issues"], "fix issues first")
    return "--!strict\nreturn " + luau(d["config"])


MODES["--luau"] = export


def unique(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), "duplicate key")
    return result


def scan(root, d):
    check(not root.is_symlink() and root.is_dir(), "explicit source directory")
    check(set(d) <= {"strict", "forbidden", "registry"}, "scan options")
    issues = []
    files = total = 0
    for p in root.rglob("*"):
        if not (p.name.endswith(".luau") or p.name.endswith(".model.json")):
            continue
        if p.is_symlink() or not p.is_file():
            continue
        name = p.relative_to(root).as_posix()
        files += 1
        size = p.stat().st_size
        total += size
        check(
            files <= 5000 and size <= 4000000 and total <= 64000000, "split source tree"
        )
        raw = p.read_text(encoding="utf-8-sig")
        if name.endswith(".luau"):
            result = report(dict(d, sources=[dict(path=name, source=raw)]))
        else:
            result = report({"model": json.loads(raw, object_pairs_hook=unique)})
        if result["issues"]:
            issues.append(dict(file=name, findings=result["issues"]))
        check(len(issues) <= 100, "split diagnostics")
    check(files > 0, "empty source tree")
    return dict(checked=files, issues=issues)


try:
    raw = sys.stdin.buffer.read(1_000_001)
    check(len(raw) <= 1_000_000, "input over 1 MB")
    data = json.loads(
        raw,
        object_pairs_hook=unique,
        parse_constant=lambda _: check(False, "non-finite number"),
    )
    check(type(data) is dict, "expected object")
    if sys.argv[1:2] == ["--scan"]:
        check(len(sys.argv) == 3, "--scan source-folder")
        result = scan(Path(sys.argv[2]), data)
        print(json.dumps(result, indent=2))
        sys.exit(int(bool(result["issues"])))
    result = report(data)
    if len(sys.argv) > 1:
        check(len(sys.argv) == 2 and sys.argv[1] in MODES, "unknown mode")
        print(MODES[sys.argv[1]](data, result))
    else:
        print(json.dumps(result, indent=2, allow_nan=False))
    if result.get("issues"):
        sys.exit(1)
except (
    OSError,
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
