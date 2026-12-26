"""Offline check. Pass a JSON object via stdin. See example.json."""

import json
import re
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
    bank, rejected, mix, rotation = {}, {}, {}, {}
    issues = []
    check(
        type(d["roles"]) is dict
        and len(d["roles"]) <= 200
        and (d["roles"] or "actions" in d),
        "roles",
    )
    for role, sounds in d["roles"].items():
        check(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,62}", role), "role")
        cfg = d.get("rules", {}).get(role, {})
        low = number(cfg.get("minSeconds", d.get("minSeconds", 0.01)), 0.001)
        high = number(cfg.get("maxSeconds", d.get("maxSeconds")), low)
        needed = count(cfg.get("minVariants", d.get("minVariants", 1)), 1, 500)
        takes = count(cfg.get("takes", 500), needed, 500)
        keep = {}
        rejected[role] = []
        for s in [] if "actions" in d and sounds == [] else rows(sounds):
            ident = s["id"]
            check(re.fullmatch(r"[1-9][0-9]{0,18}", ident), "asset id")
            length = number(s["seconds"])
            score = number(s.get("score", 0), -100000)
            reason = (
                "unloaded"
                if s["loaded"] is not True
                else "too short"
                if length < low
                else "too long"
                if length > high
                else None
            )
            if reason:
                rejected[role].append([ident, reason])
                continue
            if ident in keep:
                rejected[role].append([ident, "duplicate"])
            keep[ident] = max(score, keep.get(ident, score))
        ranked = sorted(keep, key=keep.get, reverse=True)
        rejected[role].extend([[x, "lower score"] for x in ranked[takes:]])
        valid = ranked[:takes]
        if len(valid) < needed:
            issues.append(role)
        bank[role] = ["rbxassetid://" + v for v in valid]
        mix[role] = dict(
            volume=number(cfg.get("volume", 0.5), 0, 1),
            voices=count(cfg.get("voices", 4), 1, 64),
        )
        rotation[role] = (valid * 2)[:10]
    result = dict(
        bank=bank, mix=mix, rejected=rejected, rotation=rotation, issues=issues
    )
    if "actions" in d:
        coverage = {}
        for action in rows(d["actions"]):
            name = label(action["name"])
            check(name not in coverage, "duplicate action")
            role = label(action["role"])
            observation = action.get("observation", "unknown")
            check(
                observation
                in ("unknown", "unwired", "wired", "triggered", "heard", "silent"),
                "observation",
            )
            reason = None
            if role not in bank:
                reason = "missing role"
            elif not bank[role]:
                reason = "no usable variant"
            elif mix[role]["volume"] == 0:
                reason = "muted role"
            elif observation in ("unwired", "silent", "unknown"):
                reason = observation
            coverage[name] = dict(role=role, observation=observation, gap=reason)
            if reason:
                issues.append([name, reason])
        result["coverage"] = coverage
        result["needsListening"] = [
            name for name, c in coverage.items() if c["observation"] != "heard"
        ]
    return result


def export(d, result):
    check(not result["issues"], "incomplete bank")
    lines = ["--!strict", "return {"]
    for k, v in result["bank"].items():
        sounds = ", ".join(json.dumps(s) for s in v)
        m = result["mix"][k]
        lines.append(
            '    ["%s"] = { ids = {%s}, volume = %s, voices = %s },'
            % (k, sounds, m["volume"], m["voices"])
        )
    return "\n".join(lines + ["}"])


MODES["--luau"] = export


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
