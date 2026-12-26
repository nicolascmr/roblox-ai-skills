"""Offline inventory report. JSON in, JSON out."""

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


def activity(data, roots, parts):
    fields = {
        "active",
        "parked",
        "unknown",
        "projected",
        "visibleEstimate",
        "compared",
        "moved",
        "comparedParts",
        "movedParts",
    }
    check(set(data) == fields, "activity fields")
    for k in fields:
        count(data[k], 0, parts if k.endswith("Parts") else roots)
    check(data["active"] + data["parked"] + data["unknown"] == roots, "pool states")
    check(data["visibleEstimate"] <= data["projected"], "visibility")
    check(
        data["moved"] <= data["compared"] <= data["comparedParts"]
        and data["moved"] <= data["movedParts"] <= data["comparedParts"],
        "movement",
    )
    check(
        bool(data["compared"]) == bool(data["comparedParts"])
        and bool(data["moved"]) == bool(data["movedParts"]),
        "movement counts",
    )
    check(
        data["comparedParts"] - data["movedParts"] >= data["compared"] - data["moved"]
        and parts - data["comparedParts"] >= roots - data["compared"],
        "movement coverage",
    )
    return data


def report(d):
    sources = {}
    check(d["sources"] or d["runtime"], "empty inventory")
    for source in [] if d["sources"] == [] else rows(d["sources"]):
        name = label(source["name"])
        check(name not in sources, "duplicate source")
        sources[name] = count(source["triangles"], 1, 10**8)
    issues = []
    results = {}
    mapped = set()
    totals = {"instances": 0, "meshParts": 0, "otherParts": 0, "collidable": 0}
    projected = 0
    sampled = {}
    check(type(d["runtime"]) is list and len(d["runtime"]) <= 500, "runtime")
    for item in d["runtime"]:
        name = label(item["name"])
        check(name not in results, "duplicate family")
        source = item.get("source")
        if source is not None:
            check(label(source) in sources, "unknown source")
            mapped.add(source)
        link = item.get("verifiedImport", False)
        check(type(link) is bool, "verifiedImport")
        counts = {k: count(item[k], 0, 10**6) for k in totals}
        mesh, other = counts["meshParts"], counts["otherParts"]
        check(
            counts["instances"] > 0
            and mesh + other >= counts["instances"]
            and counts["collidable"] <= mesh + other,
            "runtime counts",
        )
        shape = "mixed" if mesh and other else "mesh" if mesh else "primitives"
        for k, v in counts.items():
            totals[k] += v
        estimate = None
        if link:
            check(
                source is not None and mesh >= counts["instances"],
                "import needs a mesh per instance and a source",
            )
            estimate = sources[source] * counts["instances"]
            projected += estimate
        if "expected" in item:
            check(
                item["expected"] in ("mesh", "primitives", "mixed"),
                "expected representation",
            )
            if shape != item["expected"]:
                issues.append([name, "unexpected representation"])
        results[name] = dict(
            source=source,
            representation=shape,
            sourceTriangleEstimate=estimate,
            **counts,
        )
        if "activity" in item:
            data = activity(item["activity"], counts["instances"], mesh + other)
            results[name]["activity"] = data
            for key, value in dict(
                data, instances=counts["instances"], parts=mesh + other
            ).items():
                sampled[key] = sampled.get(key, 0) + value
    for k, v in d.get("limits", {}).items():
        check(k in totals, "runtime budget")
        if totals[k] > count(v):
            issues.append([k, "runtime budget exceeded"])
    return dict(
        runtime=results,
        sampled=sampled,
        totals=totals,
        sourceOnly=sorted(set(sources) - mapped),
        verifiedImportSourceTriangles=projected,
        issues=issues,
    )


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
