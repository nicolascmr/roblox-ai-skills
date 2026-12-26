"""Offline check. Pass a JSON object via stdin. See example.json."""

import json
import math
import random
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


def percentiles(values):
    data = sorted(values)
    return (
        [data[math.ceil(q * len(data)) - 1] for q in (0.1, 0.5, 0.9)] if data else None
    )


def report(d):
    start = number(d["start"])
    seconds = number(d["secondsPerRun"], 0.01)
    rewards = [number(v) for v in rows(d["rewards"])]
    prices = [number(p, 0.01) for p in rows(d["prices"])]
    runs = count(d["maxRuns"], 1, 100000)
    boosts = d.get("multipliers", [1] * len(prices))
    check(len(boosts) == len(prices), "one multiplier per purchase")
    factors = [1] + [number(x, 0, 100) for x in boosts]

    def trial(profile, rng):
        failure = number(profile.get("failure", 0), 0, 1)
        weights = [number(x) for x in profile.get("weights", [])]
        if weights:
            check(len(weights) == len(rewards) and sum(weights) > 0, "reward weights")
            import itertools

            weights = list(itertools.accumulate(weights))
        pace = number(profile.get("timeFactor", 1), 0.01, 100)
        wallet = start
        purchases = []
        income = 0
        for i in range(runs + 1):
            if i:
                reward = (
                    rng.choices(rewards, cum_weights=weights)[0]
                    if weights
                    else rewards[(i - 1) % len(rewards)]
                )
                gain = 0 if rng.random() < failure else reward * factors[len(purchases)]
                wallet += gain
                income += gain
            while len(purchases) < len(prices) and wallet >= prices[len(purchases)]:
                wallet -= prices[len(purchases)]
                purchases.append(
                    {"run": i, "minutes": round(i * seconds * pace / 60, 4)}
                )
        return purchases, wallet, income

    baseline, wallet, income = trial({}, random.Random(0))
    result = dict(
        purchases=baseline,
        endingBalance=wallet,
        income=income,
        issues=["unreachable in horizon"] if len(baseline) < len(prices) else [],
    )
    if "profiles" in d:
        profiles = rows(d["profiles"], 12)
        trials = count(d.get("trials", 100), 1, 2000)
        check(
            trials * len(profiles) * (runs + len(prices) + len(rewards)) <= 1500000,
            "split simulation",
        )
        result["strategies"] = {}
        for profile in profiles:
            name = label(profile["name"])
            check(name not in result["strategies"], "duplicate profile")
            rng = random.Random(count(d.get("seed", 1)))
            samples = [trial(profile, rng) for _ in range(trials)]
            milestones = []
            for j in range(len(prices)):
                times = [p[j]["minutes"] for p, _, _ in samples if len(p) > j]
                milestones.append(
                    dict(reached=len(times) / trials, minutes=percentiles(times))
                )
            result["strategies"][name] = dict(
                milestones=milestones,
                balances=percentiles([v for _, v, _ in samples]),
                netFlow=percentiles([v - start for _, v, _ in samples]),
            )
    if "requiredEvents" in d:
        from collections import Counter

        required = [label(s) for s in rows(d["requiredEvents"])]
        check(len(set(required)) == len(required), "duplicate event specification")
        events = [label(s) for s in rows(d["events"], 2000)] if d.get("events") else []
        counts = Counter(events)
        for event in required:
            if counts[event] != 1:
                result["issues"].append([event, counts[event]])
        if [s for s in events if s in required] != required:
            result["issues"].append("funnel order or count")
    if "shop" in d:
        declared = d["shop"]
        actual = d["catalog"]
        for key in sorted(set(declared) | set(actual)):
            if (
                key not in actual
                or key not in declared
                or number(actual[key]) != number(declared[key])
            ):
                result["issues"].append(["price or product mismatch", label(key)])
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
