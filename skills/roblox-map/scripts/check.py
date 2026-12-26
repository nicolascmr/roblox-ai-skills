"""Offline check. Pass a JSON object via stdin. See example.json."""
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


from dataclasses import dataclass, field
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
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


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
    solid: bool = True          # CanCollide
    visible: bool = True        # Transparency < 1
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
        # right, up, forward in world space
        return ((c, 0.0, -s), (0.0, 1.0, 0.0), (s, 0.0, c))

    def to_local(self, p):
        d = vsub(p, self.centre)
        rx, ry, rz = self._basis()
        return (vdot(d, rx), vdot(d, ry), vdot(d, rz))

    def to_world(self, p):
        rx, ry, rz = self._basis()
        return vadd(self.centre, vadd(vadd(vmul(rx, p[0]), vmul(ry, p[1])), vmul(rz, p[2])))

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
        inside_box = (abs(lx) <= hx + pad + EPS
                      and abs(ly) <= hy + pad + EPS
                      and abs(lz) <= hz + pad + EPS)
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



def report(d):
    def vector(v,minimum=-100000):
        check(len(v)==3, "XYZ")
        return tuple(number(x,minimum,100000) for x in v)
    padding = number(d["padding"])
    w,h,l = vector(d["size"],.001)
    blocks = [Box(str(i),vector(b["center"]),vector(b["size"],.001),number(b["yaw"],-360,360))
              for i,b in enumerate(rows(d["obstacles"]))]
    issues = []
    for i,(x,y,z,yaw) in enumerate(rows(d["path"],2000)):
        car = Box("body",vector([x,y,z]),(w+2*padding,h,l+2*padding),number(yaw,-360,360))
        for block in blocks:
            if boxes_overlap(car,block):
                issues.append([i,block.name])
                break
    return {"sampleCount":len(d["path"]),"issues":issues}


try:
    raw = sys.stdin.buffer.read(1_000_001)
    check(len(raw) <= 1_000_000, "input over 1 MB")
    data = json.loads(raw)
    check(type(data) is dict, "expected object")
    result = report(data)
    print(json.dumps(result, indent=2, allow_nan=False))
    if result.get("issues"):
        sys.exit(1)
except (ValueError, KeyError, TypeError, ArithmeticError, RecursionError, AttributeError) as error:
    print("Invalid input:", ascii(str(error)[:150]), file=sys.stderr)
    sys.exit(2)
