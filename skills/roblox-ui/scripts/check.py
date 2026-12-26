"""Offline check. Pass a JSON object via stdin. See example.json."""

import html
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


def rect(box):
    x, y, w, h = box
    return (
        number(x, -100000),
        number(y, -100000),
        x + number(w, 0.01),
        y + number(h, 0.01),
    )


def space(a, b):
    return max(a[0] - b[2], a[1] - b[3], b[0] - a[2], b[1] - a[3])


def inside(a, b):
    return a[0] >= b[0] and a[1] >= b[1] and a[2] <= b[2] and a[3] <= b[3]


def report(d):
    safe = rect(d["safe"])
    gap, minimum = number(d["gap"]), number(d["minTouch"])
    seen, issues, groups = {}, [], {}
    for item in (
        []
        if d.get("expectEmpty") is True and d["items"] == []
        else rows(d["items"], 250)
    ):
        name = label(item["name"])
        check(name not in seen, "duplicate element")
        for key in [
            "visible",
            "touch",
            "dynamic",
            "bound",
            "icon",
            "loaded",
            "active",
            "background",
            "allowTruncation",
            "TextFits",
        ]:
            if key in item:
                check(type(item[key]) is bool, key)
        if item.get("visible", True) is False:
            continue

        r = rect(item["rect"])
        x, y, right, bottom = r
        w, h = right - x, bottom - y

        def fail(reason, name=name):
            issues.append([name, reason])

        if not inside(r, safe):
            fail("outside safe area")
        if "clip" in item and not inside(r, rect(item["clip"])):
            fail("clipped")
        if item.get("touch") and min(w, h) < minimum:
            fail("small target")
        if d.get("modal") and item.get("background") and item.get("active"):
            fail("input leak")
        if item.get("dynamic") and not item.get("bound"):
            fail("unbound label")
        if item.get("icon") and not item.get("loaded"):
            fail("unloaded icon")
        if "required" in item and set(item["required"]) - set(item.get("children", [])):
            fail("missing child")
        if "gradient" in item:
            seq = [number(t, 0, 1) for t in rows(item["gradient"], 32)]
            if seq != sorted(set(seq)) or seq[0] != 0 or seq[-1] != 1:
                fail("gradient")
        if "expectedStroke" in item and item.get("stroke") != item["expectedStroke"]:
            fail("stroke")
        bounds = item.get("TextBounds", item.get("textBounds"))
        if (
            bounds is None
            and item.get("TextFits") is False
            and not item.get("allowTruncation")
        ):
            fail("text overflow")
        if bounds is not None:
            tw, th = bounds
            pl, pt, pr, pb = [number(t) for t in item.get("padding", [0] * 4)]
            cw, ch = w - pl - pr, h - pt - pb
            check(min(cw, ch) > 0, "no content area")
            fw, fh = number(tw) / cw, number(th) / ch
            if (max(fw, fh) > 1.001 or item.get("TextFits") is False) and not item.get(
                "allowTruncation"
            ):
                fail("text overflow")
            if fh < number(item.get("minFillY", 0), 0, 1):
                fail("text too small")
        if "group" in item:
            groups.setdefault(label(item["group"]), []).append(r)
        # Compare disjoint siblings, including those from different ScreenGuis.
        for other, (s, layer) in seen.items():
            if layer == item.get("layer") and space(r, s) < gap:
                issues.append([name, other, "gap", space(r, s)])
        seen[name] = (r, item.get("layer"))
    if not seen and d.get("expectEmpty") is not True:
        issues.append(["screen", "empty"])
    if seen and d.get("expectEmpty") is True:
        issues.append(["screen", "still visible"])
    for name in sorted(set(d.get("expected", [])) - seen.keys()):
        issues.append([label(name), "missing visible element"])
    check(len(d.get("groups", [])) <= 100, "group limit")
    for spec in d.get("groups", []):
        name = label(spec["name"])
        members = groups[name]
        target = rect(spec.get("within", d["safe"]))
        check(spec.get("center", "x") in ("x", "y", "xy"), "group center")
        for axis in spec.get("center", "x"):
            i = "xy".index(axis)
            low = min(m[i] for m in members)
            high = max(m[i + 2] for m in members)
            delta = (low + high - target[i] - target[i + 2]) / 2
            if abs(delta) > number(spec.get("tolerance", 1)):
                issues.append([name, "off center " + axis, delta])
        if "maxGap" in spec:
            connected = {members[0]}
            queue = [members[0]]
            for m in queue:
                for t in members:
                    if t not in connected and space(t, m) <= number(spec["maxGap"]):
                        connected.add(t)
                        queue.append(t)
            if len(connected) < len(members):
                issues.append([name, "fragmented group"])
    return {"checked": len(seen), "issues": issues}


def draw(d, result):
    x, y, w, h = d["safe"]
    flagged = {v for a in result["issues"] for v in a[:2]}
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x - 8} {y - 8} {w + 16} {h + 16}"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#101825"/>'
    ]
    for item in d["items"]:
        if not item.get("visible", True):
            continue
        x, y, w, h = item["rect"]
        color = "#ff846a" if item["name"] in flagged else "#56dbbf"
        svg.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" fill-opacity=".16" stroke="{color}"/><text x="{x + 3}" y="{y + 14}" fill="{color}" font-family="sans-serif" font-size="12">{html.escape(item["name"])}</text>'
        )
    return "".join(svg) + "</svg>"


MODES["--svg"] = draw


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
