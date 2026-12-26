"""Offline check. Pass a JSON object via stdin. See example.json."""

import datetime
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


def wilson(k, n, z=1.96):
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def aggregate(rows_in, asof, horizon, minimum):
    n = k = 0
    keys = set()
    segments = {}
    excluded = []
    for c in rows(rows_in, 5000):
        day = datetime.date.fromisoformat(c["day"])
        segment = label(c.get("segment", "all"))
        check((day, segment) not in keys, "duplicate day/segment")
        keys.add((day, segment))
        check(day <= asof, "future cohort")
        size = count(c["eligible"], 1)
        returned = count(c["returned"], 0, size)
        if (asof - day).days < horizon or c.get("complete", True) is not True:
            excluded.append([str(day), segment])
            continue
        n += size
        k += returned
        a, b = segments.get(segment, (0, 0))
        segments[segment] = a + returned, b + size
    check(n > 0, "no mature cohort")
    check(len(segments) == 1 or "all" not in segments, "do not mix totals and segments")

    def metric(a, b):
        return dict(
            eligible=b,
            returned=a,
            rate=a / b,
            wilson95=wilson(a, b),
            smallSample=b < minimum,
        )

    return dict(
        **metric(k, n),
        bySegment={s: metric(a, b) for s, (a, b) in segments.items()},
        excluded=excluded,
    )


def report(d):
    asof = datetime.date.fromisoformat(d["asOf"])
    check(asof <= datetime.date.today(), "future observation")
    h = count(d["horizon"], 0, 3650)
    minimum = count(d.get("minimum", 100), 1)
    result = aggregate(d["cohorts"], asof, h, minimum)
    if "before" in d:
        before = aggregate(d["before"], asof, h, minimum)
        after_days = {c["day"] for c in d["cohorts"]}
        check(
            max(datetime.date.fromisoformat(c["day"]) for c in d["before"])
            < min(map(datetime.date.fromisoformat, after_days)),
            "periods must be disjoint",
        )
        result.update(
            before=before, deltaPoints=100 * (result["rate"] - before["rate"])
        )
    if "funnel" in d:
        stages = rows(d["funnel"])
        funnel = []
        prev = count(stages[0]["users"], 1)
        for stage in stages:
            n = count(stage["users"], 0, prev)
            funnel.append(
                dict(
                    step=label(stage["step"]),
                    lost=prev - n,
                    conversion=n / prev if prev else None,
                    wilson95=wilson(n, prev) if prev else None,
                )
            )
            prev = n
        result.update(
            funnel=funnel,
            largestLoss=max(funnel, key=lambda r: r["lost"])["step"]
            if any(r["lost"] for r in funnel)
            else None,
        )
    if "economy" in d:
        # Aggregated frequency table; never expand a player-level list.
        hist = sorted((number(v), count(n, 1)) for v, n in rows(d["economy"]))
        total = sum(n for _, n in hist)

        def quantile(p):
            cumulative = 0
            for value, n in hist:
                cumulative += n
                if cumulative >= total * p:
                    return value

        result["economy"] = dict(
            quartiles=[quantile(p) for p in (0.25, 0.5, 0.75)],
            atZero=sum(n for value, n in hist if value == 0) / total,
        )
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
