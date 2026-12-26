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
WEIGHTS = {
    "demand": 10,
    "room": 12,
    "first_minutes": 15,
    "return_hook": 12,
    "cold_start": 10,
    "depth": 10,
    "scope": 8,
    "discovery": 8,
    "money": 7,
    "risk": 8,
}

TRAITS = {
    "fantasy_proven": (10, "Market", "The activity's new games get players"),
    "theme_proven": (6, "Market", "The theme's own new games get players"),
    "no_dominant_leader": (6, "Market", "No single game owns the niche"),
    "copies_work": (6, "Market", "Copies of the leader reach 1,000"),
    "wave_live": (4, "Market", "The niche's newest hit is recent"),
    "specific_hook": (6, "Market", "A specific, recognisable hook"),
    "action_in_10s": (8, "First 2 minutes", "Core action within 10 s"),
    "win_in_60s": (8, "First 2 minutes", "Guaranteed win inside 60 s"),
    "nothing_to_learn": (5, "First 2 minutes", "Nothing to learn first"),
    "day2_hook_in_2min": (9, "Coming back", "Day-2 hook shown in the first 2 minutes"),
    "solo": (8, "Coming back", "Fully fun alone"),
    "title_says_it": (4, "Getting clicked", "The title says what you do"),
    "one_image": (4, "Getting clicked", "One picture shows the fun"),
    "not_a_clone": (4, "Getting clicked", "Not a clone"),
    "build_in_2_weeks": (
        5,
        "Build, money, rules",
        "Ships in 2 weeks with the pipeline",
    ),
    "first_purchase": (4, "Build, money, rules", "A first purchase in session 1"),
    "rules_clear": (3, "Build, money, rules", "No rating or rule problem"),
}

CAPS = {
    "needs_two_humans": 45,
    "no_early_win": 55,
    "needs_prior_skill": 55,
    "no_return_hook": 60,
    "copy_without_twist": 50,
    "rules_risk": 30,
}


def evaluate(d, caps):
    scores = d["scores"]
    check(
        isinstance(scores, dict) and scores.keys() == WEIGHTS.keys(),
        "ten dimensions required",
    )
    evidence = d["evidence"]
    for key in WEIGHTS:
        label(evidence[key])
    issues = d["blockers"]
    check(isinstance(issues, list), "list of blockers")
    unknown = [label(k) for k in issues if k not in caps]
    loss = {k: w * (10 - number(scores[k], 0, 10)) / 10 for k, w in WEIGHTS.items()}
    raw = round(100 - sum(loss.values()), 2)
    limit = min([caps[k] for k in issues if k in caps] + [100])
    return dict(
        raw=raw,
        score=None if unknown else min(raw, limit),
        ceiling=limit,
        largestGaps=[
            k for k in sorted(loss, key=loss.get, reverse=True) if loss[k] > 0
        ][:3],
        issues=issues,
    )


def report(d):
    caps = dict(CAPS)
    for k, v in d.get("caps", {}).items():
        caps[label(k)] = number(v, 0, 100)
    result = evaluate(d, caps)
    if "before" in d:
        before = evaluate(d["before"], caps)
        result["before"] = before
        if None not in [result["score"], before["score"]]:
            result["delta"] = result["score"] - before["score"]
    if "traits" in d:
        check(TRAITS.keys() == d["traits"].keys(), "17 traits")
        profile = 0
        for k, (weight, *_) in TRAITS.items():
            trait = d["traits"][k]
            label(trait["evidence"])
            profile += weight * {"yes": 1, "no": 0, "bad": -1}[trait["answer"]]
        result["profile"] = max(profile, 0)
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
