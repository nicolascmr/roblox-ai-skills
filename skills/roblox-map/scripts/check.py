"""Offline check. Pass a JSON object via stdin. See example.json."""

import json
import math
import sys
from dataclasses import dataclass, field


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

EPS = 1e-6


# --------------------------------------------------------------------------
# vectors (plain tuples; numpy is overkill at this scale and hurts clarity)
# --------------------------------------------------------------------------


def vadd(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vmul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def vdot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def vlen(a):
    return math.sqrt(vdot(a, a))


def vdist(a, b):
    return vlen(vsub(a, b))


def vnorm(a):
    n = vlen(a)
    return (0.0, 0.0, 0.0) if n < EPS else (a[0] / n, a[1] / n, a[2] / n)


def vlerp(a, b, t):
    return (
        a[0] + (b[0] - a[0]) * t,
        a[1] + (b[1] - a[1]) * t,
        a[2] + (b[2] - a[2]) * t,
    )


# --------------------------------------------------------------------------
# boxes
# --------------------------------------------------------------------------


@dataclass
class Box:
    """A yaw-rotated box. `yaw` is degrees about +Y, matching Roblox's
    CFrame.Angles(0, math.rad(yaw), 0)."""

    name: str
    centre: tuple
    size: tuple
    yaw: float = 0.0
    # A wedge's top surface is a ramp rather than a flat face. `ramp_axis` is
    # the LOCAL axis the surface rises along: "+x", "-x", "+z" or "-z".
    # `None` means an ordinary box.
    ramp_axis: str | None = None
    solid: bool = True  # CanCollide
    visible: bool = True  # Transparency < 1
    roles: list = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    # -- basis ------------------------------------------------------------

    @property
    def axis_aligned(self) -> bool:
        return abs(self.yaw % 90.0) < 1e-9

    @property
    def half(self):
        return (self.size[0] / 2.0, self.size[1] / 2.0, self.size[2] / 2.0)

    def _basis(self):
        r = math.radians(self.yaw)
        c, s = math.cos(r), math.sin(r)
        if self.axis_aligned:
            c, s = round(c), round(s)
        # right, up, forward in world space
        return ((c, 0.0, -s), (0.0, 1.0, 0.0), (s, 0.0, c))

    def to_local(self, p):
        d = vsub(p, self.centre)
        rx, ry, rz = self._basis()
        return (vdot(d, rx), vdot(d, ry), vdot(d, rz))

    def to_world(self, p):
        rx, ry, rz = self._basis()
        return vadd(
            self.centre, vadd(vadd(vmul(rx, p[0]), vmul(ry, p[1])), vmul(rz, p[2]))
        )

    # -- extents ----------------------------------------------------------

    def aabb(self):
        """World-space axis-aligned bounds. Exact for yaw%90==0, conservative
        otherwise, which is all any broadphase needs."""
        hx, hy, hz = self.half
        if self.axis_aligned:
            if abs((self.yaw / 90.0) % 2.0 - 1.0) < 1e-9:  # 90 or 270
                hx, hz = hz, hx
            return (
                (self.centre[0] - hx, self.centre[1] - hy, self.centre[2] - hz),
                (self.centre[0] + hx, self.centre[1] + hy, self.centre[2] + hz),
            )
        r = math.radians(self.yaw)
        c, s = abs(math.cos(r)), abs(math.sin(r))
        ex = hx * c + hz * s
        ez = hx * s + hz * c
        return (
            (self.centre[0] - ex, self.centre[1] - hy, self.centre[2] - ez),
            (self.centre[0] + ex, self.centre[1] + hy, self.centre[2] + ez),
        )

    @property
    def top(self):
        return self.centre[1] + self.half[1]

    @property
    def bottom(self):
        return self.centre[1] - self.half[1]

    def contains(self, p, pad=0.0) -> bool:
        lx, ly, lz = self.to_local(p)
        hx, hy, hz = self.half
        inside_box = (
            abs(lx) <= hx + pad + EPS
            and abs(ly) <= hy + pad + EPS
            and abs(lz) <= hz + pad + EPS
        )
        if not inside_box or self.ramp_axis is None:
            return inside_box
        # A WEDGE DOES NOT OCCUPY THE AIR ABOVE ITS SLOPE, and treating it as if
        # it does is not a conservative approximation - it is a wrong answer that
        # deletes real standable surface.
        #
        # Measured on a farm map: the ground beside a climbing road
        # is a wedge whose BOX spans from the verge up to the top of the climb.
        # The road's surface at the low end of that same segment sits inside
        # that box, so _is_top_surface rejected every road node at the foot of
        # every ramp, opened an 18-stud hole in the node graph that the union
        # step could not bridge, and reported 45 of 65 road segments unreachable
        # on a route whose surface is continuous to within 0.27 studs. Bisecting
        # showed it exactly: road alone PASSES, road plus ground FAILS, and no
        # sampling resolution helps because the nodes are rejected rather than
        # missed.
        #
        # surface_height() already models the ramp correctly. This makes
        # contains() agree with it instead of contradicting it.
        return p[1] <= self.surface_height(p[0], p[2]) + pad + EPS

    # -- walkable surface -------------------------------------------------

    def surface_height(self, x, z):
        """Height of the walkable top surface directly above (x, z), or None
        if (x, z) is outside the footprint."""
        lx, ly, lz = self.to_local((x, self.centre[1], z))
        hx, hy, hz = self.half
        if abs(lx) > hx + EPS or abs(lz) > hz + EPS:
            return None
        if self.ramp_axis is None:
            return self.top
        # Ramp: rises linearly from the bottom of the box to its top along the
        # named local axis. t runs 0 (low edge) to 1 (high edge).
        sign = 1.0 if self.ramp_axis[0] == "+" else -1.0
        coord = lx if self.ramp_axis[1] == "x" else lz
        halfspan = hx if self.ramp_axis[1] == "x" else hz
        t = (sign * coord + halfspan) / (2.0 * halfspan)
        t = min(1.0, max(0.0, t))
        return self.bottom + self.size[1] * t

    def surface_slope_deg(self):
        """Angle of the walkable surface from horizontal."""
        if self.ramp_axis is None:
            return 0.0
        span = self.size[0] if self.ramp_axis[1] == "x" else self.size[2]
        return math.degrees(math.atan2(self.size[1], span))


# --------------------------------------------------------------------------
# overlap
# --------------------------------------------------------------------------


def aabb_overlap(a: Box, b: Box, tol=0.0) -> bool:
    (alo, ahi), (blo, bhi) = a.aabb(), b.aabb()
    for i in range(3):
        if ahi[i] <= blo[i] + tol or bhi[i] <= alo[i] + tol:
            return False
    return True


def _sat_axes(a: Box, b: Box):
    ax, _, az = a._basis()
    bx, _, bz = b._basis()
    return [ax, az, bx, bz]


def boxes_overlap(a: Box, b: Box, tol=0.0) -> bool:
    """True if the two boxes interpenetrate by more than `tol`.

    Touching faces are NOT an overlap, which matters: greybox parts are meant
    to sit flush against each other.
    """
    if not aabb_overlap(a, b, tol):
        return False
    # Y is a separating axis candidate on its own (yaw-only rotation).
    if a.top <= b.bottom + tol or b.top <= a.bottom + tol:
        return False
    if a.axis_aligned and b.axis_aligned:
        return True  # AABB test above already settled X and Z
    for axis in _sat_axes(a, b):
        ra = _project_radius(a, axis)
        rb = _project_radius(b, axis)
        d = abs(vdot(vsub(b.centre, a.centre), axis))
        if d >= ra + rb - tol:
            return False
    return True


def _project_radius(box: Box, axis):
    rx, _, rz = box._basis()
    hx, _, hz = box.half
    return hx * abs(vdot(rx, axis)) + hz * abs(vdot(rz, axis))


def vector(v, minimum=-100000):
    check(len(v) == 3, "XYZ")
    return tuple(number(x, minimum, 100000) for x in v)


def sweep(a, end, b):
    # Slab intervals on all SAT axes. For fixed yaw the intersection
    # of the five time intervals is exact for linear centre motion.
    lo, hi = 0.0, 1.0
    for axis in _sat_axes(a, b) + [(0, 1, 0)]:
        radius = (
            a.half[1] + b.half[1]
            if axis[1]
            else _project_radius(a, axis) + _project_radius(b, axis)
        )
        offset = vdot(vsub(a.centre, b.centre), axis)
        delta = vdot(vsub(end, a.centre), axis)
        if abs(delta) < 1e-10:
            if abs(offset) >= radius - 1e-10:
                return None
            continue
        t1, t2 = sorted(((-radius - offset) / delta, (radius - offset) / delta))
        lo, hi = max(lo, t1), min(hi, t2)
        if hi <= lo:
            return None
    return lo, hi


def blocks(d):
    check(isinstance(d["obstacles"], list) and len(d["obstacles"]) <= 500, "obstacles")
    return [
        Box(
            str(i),
            vector(b["center"]),
            vector(b["size"], 0.001),
            number(b["yaw"], -360, 360),
        )
        for i, b in enumerate(d["obstacles"])
    ]


def compare_casts(d, result):
    fleet = d.get("vehicles", [dict(name="body", size=d.get("size"))])
    path = d["path"]
    check(len(path) >= 2 and len(fleet) * (len(path) - 1) <= 500, "split casts")
    samples = {}
    for row in [] if d["blockcasts"] == [] else rows(d["blockcasts"]):
        key = (label(row["vehicle"]), count(row["segment"], 1, len(path) - 1))
        check(key not in samples, "duplicate cast")
        samples[key] = row
    obstacles = blocks(d)
    tolerance = number(d.get("distanceTolerance", 0.05), 0, 1024)
    comparisons = []
    for vehicle in fleet:
        name = vehicle["name"]
        pad = vehicle.get("padding", d.get("padding"))
        width, height, depth = vehicle["size"]
        dims = (width + 2 * pad, height, depth + 2 * pad)
        dy = vehicle.get("offsetY", 0)
        for i, (a, b) in enumerate(zip(path, path[1:]), 1):
            start = (a[0], a[1] + dy, a[2])
            end = (b[0], b[1] + dy, b[2])
            car = Box(name, start, dims, a[3])
            length = vdist(start, end)
            row = samples.pop((name, i), None)
            record = dict(vehicle=name, segment=i)
            if row is None:
                status = "missing"
            elif "skip" in row:
                check(
                    row["skip"] in ("turn", "stationary", "limit")
                    and "hit" not in row
                    and "distance" not in row,
                    "skip",
                )
                status = row["skip"]
            elif (a[3] - b[3]) % 360 or length == 0 or length > 1024 or max(dims) > 512:
                status = "unsupported"
            elif abs(number(row["yaw"], -360, 360) - a[3]) > 1e-5 or any(
                vdist(vector(row[k]), value) > 1e-4
                for k, value in (("origin", start), ("finish", end), ("size", dims))
            ):
                status = "geometry mismatch"
            elif any(boxes_overlap(car, block) for block in obstacles):
                status = "initial overlap"
            else:
                check(
                    type(row["hit"]) is bool and (row["hit"] or "distance" not in row),
                    "hit and distance",
                )
                actual = (
                    number(row["distance"], 0, length + 0.001)
                    if "distance" in row
                    else None
                )
                expected = min(
                    (
                        hit[0] * length
                        for block in obstacles
                        if (hit := sweep(car, end, block))
                    ),
                    default=None,
                )
                record.update(
                    geometryDistance=expected,
                    engineDistance=actual,
                    engineHit=row["hit"],
                )
                if (expected is not None) != row["hit"]:
                    status = "hit mismatch"
                elif row["hit"] and actual is None:
                    status = "hit only"
                elif expected is not None and abs(expected - actual) > tolerance:
                    status = "distance mismatch"
                else:
                    status = "match"
            comparisons.append(dict(record, status=status))
            if status != "match":
                result["issues"].append(["blockcast", name, i, status])
    check(not samples, "unknown vehicle")
    result["comparisons"] = comparisons
    result["matches"] = sum(c["status"] == "match" for c in comparisons)
    result["hitOnly"] = sum(c["status"] == "hit only" for c in comparisons)


def report(d):
    result = geometry(d)
    if "blockcasts" in d:
        compare_casts(d, result)
    return result


def geometry(d):
    if "vehicles" not in d:
        return route(d, 500000)
    check("size" not in d, "choose size or vehicles")
    fleet = rows(d["vehicles"], 24)
    results = {}
    failed = []
    for spec in fleet:
        name = label(spec["name"])
        check(
            name not in results and set(spec) <= {"name", "size", "padding", "offsetY"},
            "vehicle spec",
        )
        offset = number(spec.get("offsetY", 0), -100000)
        path = [
            [x, number(y, -(10**12)) + offset, z, yaw]
            for x, y, z, yaw in rows(d["path"], 2000)
        ]
        cfg = dict(
            d,
            path=path,
            size=spec["size"],
            padding=spec.get("padding", d.get("padding")),
        )
        result = route(cfg, 500000 // len(fleet))
        results[name] = dict(
            result, size=cfg["size"], padding=cfg["padding"], offsetY=offset
        )
        if result["issues"]:
            failed.append(name)
    return {"vehicles": results, "issues": failed}


def route(d, budget):
    pad = number(d["padding"])
    w, h, length = vector(d["size"], 0.001)
    size = w + 2 * pad, h, length + 2 * pad
    radius = math.hypot(size[0], size[2]) / 2
    obs = blocks(d)
    path = [
        Box("body", vector([x, y, z]), size, number(yaw, -360, 360))
        for x, y, z, yaw in rows(d["path"], 2000)
    ]
    issues = []
    if len(obs) > count(d.get("maxObstacles", 500)):
        issues.append("obstacle budget")
    steps = 0
    for i, car in enumerate(path):
        for block in obs:
            if boxes_overlap(car, block):
                issues.append([i, block.name, "pose"])
                break
        if not i:
            continue
        prev = path[i - 1]
        turn = (car.yaw - prev.yaw + 180) % 360 - 180
        n = max(1, math.ceil(abs(turn) / number(d.get("yawStep", 3), 0.25, 45)))
        steps += n * max(1, len(obs))
        check(steps <= budget, "split trajectory")
        # At most this displacement from the midpoint rotation over this interval.
        extra = 2 * radius * math.sin(math.radians(abs(turn) / n) / 4)
        envelope = (size[0] + 2 * extra, h, size[2] + 2 * extra)
        for j in range(n):
            start = vlerp(prev.centre, car.centre, j / n)
            end = vlerp(prev.centre, car.centre, (j + 1) / n)
            moving = Box("envelope", start, envelope, prev.yaw + turn * (j + 0.5) / n)
            for block in obs:
                hit = sweep(moving, end, block)
                if hit:
                    t = (j + sum(hit) / 2) / n
                    candidate = Box(
                        "sample",
                        vlerp(prev.centre, car.centre, t),
                        size,
                        prev.yaw + turn * t,
                    )
                    state = (
                        "crossing"
                        if boxes_overlap(candidate, block)
                        else "possible during turn"
                    )
                    issues.append([i - 1, block.name, state, round(t, 6)])
                    break
            else:
                continue
            break
    rays = []
    for r in d.get("rays", []):
        check(len(rays) < 250, "ray budget")
        start, end = vector(r["from"]), vector(r["to"])
        length = vdist(start, end)
        check(length > 0, "zero length ray")
        hits = []
        for block in obs:
            # Tiny box approximates a segment, including grazing contacts.
            hit = sweep(Box("point", start, (1e-7,) * 3), end, block)
            if hit:
                hits.append((hit[0] * length, block.name))
        rays.append(min(hits) if hits else None)
        if "clear" in r and r["clear"] != bool(not hits):
            issues.append(["ray", len(rays) - 1, "unexpected visibility"])
    return {
        "sampleCount": len(path),
        "distance": sum(vdist(p.centre, q.centre) for p, q in zip(path, path[1:])),
        "rays": rays,
        "issues": issues,
    }


def plan(d, result):
    shapes = []
    for b in blocks(d):
        shapes.append(
            [
                b.to_world((i * b.half[0], 0, j * b.half[2]))
                for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]
        )
    shapes.append([p[:3] for p in d["path"]])
    xs, ys = zip(*[(p[0], p[2]) for g in shapes for p in g])
    view = (
        f"{min(xs) - 4} {min(ys) - 4} {max(xs) - min(xs) + 8} {max(ys) - min(ys) + 8}"
    )
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}">']
    for i, g in enumerate(shapes):
        points = " ".join(f"{p[0]},{p[2]}" for p in g)
        if i < len(shapes) - 1:
            svg.append(f'<polygon points="{points}" fill="#536782"/>')
        else:
            c = "#d83c4b" if result["issues"] else "#009876"
            svg.append(
                f'<polyline points="{points}" fill="none" stroke="{c}" stroke-width=".35"/>'
            )
    return "".join(svg) + "</svg>"


MODES["--svg"] = plan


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
