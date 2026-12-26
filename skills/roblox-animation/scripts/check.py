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
    names = [label(n) for n in rows(d["joints"], 128)]
    check(len(set(names)) == len(names), "unique channels")
    keys = rows(d["keys"])
    check(
        len(keys) > 1 and keys[0]["t"] == 0 and type(d["loop"]) is bool, "clip format"
    )
    issues, peak, speeds = [], 0, []
    limit = number(d["peakDegPerSec"])
    rig = d.get("rig", names)
    for name in names:
        if name not in rig:
            issues.append(["missing channel", name])
    # Converts a measured basis by signed permutation, no rig convention assumed.
    axes = d.get("axes", list(range(1, len(names) + 1)))
    check(
        len(axes) == len(names)
        and sorted(abs(a) for a in axes) == list(range(1, len(names) + 1)),
        "basis",
    )
    mapped = []
    last, prev = 0, []
    for i, key in enumerate(keys):
        t = number(key["t"], 0, 3600)
        values = [number(x, -10000, 10000) for x in rows(key["angles"])]
        check(len(values) == len(names), "one angle per channel")
        mapped.append(
            {
                "t": t,
                "angles": [values[abs(a) - 1] * (1 if a > 0 else -1) for a in axes],
            }
        )
        if i:
            check(t > last, "increasing time required")
            velocity = [(b - a) / (t - last) for a, b in zip(prev, values)]
            speeds.append(velocity)
            for name, v in zip(names, velocity):
                peak = max(peak, abs(v))
                if abs(v) > limit:
                    issues.append([t, name, v])
        prev, last = values, t
    if d["loop"]:
        if keys[0]["angles"] != prev:
            issues.append("loop position seam")
        for name, a, b in zip(names, speeds[0], speeds[-1]):
            if abs(a - b) > number(d.get("seamTolerance", 1)):
                issues.append(["loop velocity seam", name, a - b])
    marked = []
    previous = -1
    for m in d.get("markers", []):
        stamp = number(m["t"])
        if stamp < previous or stamp > last:
            issues.append(["marker time", label(m["name"])])
        previous = stamp
        marked.append(label(m["name"]))
    for s in d.get("requiredMarkers", []):
        if marked.count(label(s)) != 1:
            issues.append(["marker count", s])
    return {"duration": last, "peak": peak, "mappedKeys": mapped, "issues": issues}


def sheet(d, result):
    import html

    n = len(d["joints"])
    check(n <= 40, "split plots")
    frames = result["mappedKeys"]
    xml = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 {90 * n}"><rect width="100%" height="100%" fill="#132135"/>'
    ]
    for i, name in enumerate(d["joints"]):
        y = i * 90 + 45
        size = max(1, max(abs(k["angles"][i]) for k in frames))
        points = " ".join(
            f"{180 + 620 * k['t'] / result['duration']},{y - k['angles'][i] / size * 34}"
            for k in frames
        )
        xml.append(
            f'<text x="12" y="{y}" font-family="sans-serif" fill="#ecf1ff">{html.escape(name)}</text><polyline points="{points}" stroke="#68e0ce" fill="none" stroke-width="2"/>'
        )
    return "".join(xml) + "</svg>"


MODES["--svg"] = sheet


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
