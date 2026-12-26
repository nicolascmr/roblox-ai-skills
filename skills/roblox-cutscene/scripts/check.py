"""Offline check. Pass a JSON object via stdin. See example.json."""

import html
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


def label(s):
    check(
        type(s) is str and 1 <= len(s) <= 160 and s.isprintable() and s.strip(), "label"
    )
    return s


MODES = {}


def report(d):
    fps = count(d["fps"], 1, 240)
    out_fps = count(d.get("outFps", fps), 1, 240)
    factor = number(d.get("stretch", 1), 0.01, 100)
    cursor, issues, cuts, retimed = 0, [], [], []
    for shot in rows(d["shots"], 180):
        start = count(shot["start"])
        stop = count(shot["end"], start + 1)
        beat = label(shot["beat"])
        if start != cursor:
            issues.append([beat, "gap or overlap", start - cursor])
        cuts.append([beat, start / fps, (stop - start) / fps])
        a, b = [round(t * factor * out_fps / fps) for t in (start, stop)]
        if a == b:
            issues.append([beat, "retiming collapses shot"])
        retimed.append(dict(beat=beat, start=a, end=b))
        cursor = stop
        for actor in shot.get("actors", []):
            x, z = [number(v, -1e8, 1e8) for v in actor["deltaXZ"]]
            yaw = math.radians(number(actor["yaw"], -360, 360))
            distance = math.hypot(x, z)
            if (
                distance > 0
                and distance * fps / (stop - start) > 0.01
                and actor.get("backwards") is not True
            ):
                dot = -(math.sin(yaw) * x + math.cos(yaw) * z) / distance
                if dot < number(d.get("minDot", 0.5), -1, 1):
                    issues.append([beat, label(actor["name"]), "facing", dot])
        if "camera" in shot:
            cam = shot["camera"]
            for key in ["eye", "target"]:
                check(
                    len(cam[key]) == 3
                    and all(number(v, -1e6, 1e6) == v for v in cam[key]),
                    "XYZ",
                )
            if cam["eye"] == cam["target"]:
                issues.append([beat, "zero camera axis"])
            number(cam["fov"], 1, 120)
            retimed[-1]["camera"] = cam
    if retimed[-1]["end"] / out_fps > number(d["limitSeconds"]):
        issues.append("over budget")
    return {
        "seconds": cursor / fps,
        "cuts": cuts,
        "fps": out_fps,
        "retimed": retimed,
        "issues": issues,
    }


def storyboard(d, r):
    xml = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {210 * math.ceil(len(r["cuts"]) / 3)}">'
    ]
    for i, shot in enumerate(r["retimed"]):
        x, y = i % 3 * 300, i // 3 * 210
        xml.append(
            f'<g transform="translate({x} {y})"><rect width="294" height="203" fill="#172332"/><text x="12" y="23" fill="white" font-family="sans-serif">{i + 1} · {html.escape(shot["beat"][:22])}</text>'
        )
        if "camera" in shot:
            c = shot["camera"]
            a, b = c["eye"], c["target"]
            angle = math.degrees(math.atan2(b[2] - a[2], b[0] - a[0]))
            half = min(70, 50 * math.tan(math.radians(c["fov"] / 2)))
            xml.append(
                f'<g transform="translate(147 101) rotate({angle})"><path d="M-55 0 L40 {half} V{-half} Z" fill="#286276"/><circle cx="-55" r="6" fill="#eee"/><circle cx="40" r="9" fill="#ffb962"/></g>'
            )
        xml.append(
            f'<text x="12" y="186" font-family="monospace" fill="#96dfd9">{shot["start"]}–{shot["end"]} @ {r["fps"]} fps</text></g>'
        )
    return "".join(xml) + "</svg>"


MODES["--svg"] = storyboard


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
