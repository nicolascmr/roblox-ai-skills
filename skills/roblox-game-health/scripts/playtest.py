"""Offline playtest report. JSON in, JSON out."""

import json
import sys


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(n, low=0, high=10**12):
    check(type(n) in (float, int) and low <= n <= high, "numeric range")
    return n


def rows(items, limit=500):
    check(type(items) is list and 0 < len(items) <= limit, "empty or oversized list")
    return items


def label(s):
    check(
        type(s) is str and 1 <= len(s) <= 160 and s.isprintable() and s.strip(), "label"
    )
    return s


def report(d):
    check(
        set(d) <= {"mode", "format", "steps", "trials", "targetSeconds"},
        "playtest fields",
    )
    mode = d["mode"]
    check(mode in ("human", "simulation"), "one population")
    device = label(d["format"])
    steps = [label(s) for s in rows(d["steps"], 40)]
    check(len(set(steps)) == len(steps), "duplicate step")
    target = number(d["targetSeconds"], 0.001, 86400) if "targetSeconds" in d else None
    trials = rows(d["trials"], 500)
    reached = [0] * len(steps)
    assisted = interrupted = complete = 0
    elapsed = []
    issues = []
    for trial in trials:
        check(
            set(trial) == {"seconds", "assisted", "outcome"},
            "anonymous observations only",
        )
        outcome = trial["outcome"]
        check(outcome in ("completed", "stopped", "interrupted"), "outcome")
        check(type(trial["assisted"]) is bool, "assisted")
        times = trial["seconds"]
        check(type(times) is list and len(times) <= len(steps), "times")
        previous = 0
        for t in times:
            previous = number(t, previous, 86400)
        check(
            (len(times) == len(steps)) == (outcome == "completed"),
            "completion mismatch",
        )
        if outcome == "interrupted":
            interrupted += 1
            continue
        if trial["assisted"]:
            assisted += 1
            continue
        for i in range(len(times)):
            reached[i] += 1
        if outcome == "completed":
            complete += 1
            elapsed.append(times[-1])
    eligible = len(trials) - assisted - interrupted
    if not eligible:
        issues.append("no uninterrupted unassisted trials")
    funnel = []
    prior = eligible
    for step, n in zip(steps, reached):
        funnel.append(dict(step=step, reached=n, stoppedBefore=prior - n))
        prior = n
    elapsed.sort()
    result = dict(
        mode=mode,
        format=device,
        trials=len(trials),
        excludedAssisted=assisted,
        excludedInterrupted=interrupted,
        eligible=eligible,
        completed=complete,
        funnel=funnel,
        issues=issues,
    )
    if complete:
        result["medianCompletionSeconds"] = (
            elapsed[complete // 2] + elapsed[(complete - 1) // 2]
        ) / 2
    if target is not None:
        result["underTarget"] = sum(t < target for t in elapsed)
        result["targetSeconds"] = target
        if result["underTarget"] < eligible:
            issues.append("incomplete or over time")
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
