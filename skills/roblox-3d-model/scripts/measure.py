"""Bounded read-only GLB 2 scene analysis. SyphoDev glb_tool.py geometry, adapted."""

import json
import math
import struct
import sys

import numpy as np


def require(ok, message="invalid or unsupported GLB"):
    if not ok:
        raise ValueError(message)


def index(i):
    require(type(i) is int and i >= 0)
    return i


def read_glb():
    buf = sys.stdin.buffer
    magic, version, length, n, kind = struct.unpack("<4sIIII", buf.read(20))
    require(
        (magic, version, kind) == (b"glTF", 2, 0x4E4F534A)
        and n <= 8000000
        and length <= 64000000
    )
    data = json.loads(buf.read(n))
    size, kind = struct.unpack("<II", buf.read(8))
    require(kind == 0x004E4942 and n + size + 28 == length)
    binary = buf.read(size)
    require(len(binary) == size and data["asset"]["version"] == "2.0")
    require(
        len(data["buffers"]) == 1
        and not any(
            "uri" in entry
            for key in ["buffers", "images"]
            for entry in data.get(key, [])
        ),
        "external/data URI refused",
    )
    actual = index(data["buffers"][0]["byteLength"])
    require(0 <= size - actual <= 3)
    return data, memoryview(binary)[:actual]


def accessor(gj, binary, i, position):
    a = gj["accessors"][index(i)]
    view = gj["bufferViews"][index(a["bufferView"])]
    require(view["buffer"] == 0 and "sparse" not in a and "extensions" not in view)
    dt = np.dtype(
        {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]]
    )
    require(
        (a["type"] == "VEC3" and dt.kind == "f")
        if position
        else (a["type"] == "SCALAR" and dt.kind == "u")
    )
    columns = 3 if position else 1
    stride = index(view.get("byteStride", columns * dt.itemsize))
    start = index(view.get("byteOffset", 0))
    offset = index(a.get("byteOffset", 0))
    n = index(a["count"])
    require(0 < n <= 1500000 and columns * dt.itemsize <= stride <= 252)
    require(
        offset + (n - 1) * stride + columns * dt.itemsize
        <= index(view["byteLength"])
        <= len(binary) - start
    )
    return np.ndarray(
        (n, columns),
        dtype=dt,
        buffer=binary,
        offset=start + offset,
        strides=(stride, dt.itemsize),
    )


def node_matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], float).reshape(4, 4).T
    t = np.array(node.get("translation", [0, 0, 0]), float)
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    s = np.array(node.get("scale", [1, 1, 1]), float)
    r = np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )
    m = np.eye(4)
    m[:3, :3] = r * s
    m[:3, 3] = t
    return m


def boundary_edges(v, t, tol=1e-5):
    key = np.round(v / tol).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    tt = inv[t]
    tt = tt[(tt[:, 0] != tt[:, 1]) & (tt[:, 1] != tt[:, 2]) & (tt[:, 0] != tt[:, 2])]
    e = np.concatenate([tt[:, [0, 1]], tt[:, [1, 2]], tt[:, [2, 0]]])
    e.sort(axis=1)
    _, counts = np.unique(e, axis=0, return_counts=True)
    return int((counts == 1).sum()), int((counts > 2).sum())


def geometry(gj, binary):
    visited = set()
    verts = []
    tris = []
    base = total = instances = 0
    uv = True

    def visit(i, parent, depth):
        nonlocal base, total, uv, instances
        require(
            depth <= 64 and index(i) not in visited and len(visited) < 10000,
            "cycle, depth or duplicate node",
        )
        visited.add(i)
        node = gj["nodes"][i]
        require("EXT_mesh_gpu_instancing" not in node.get("extensions", {}))
        matrix = parent @ node_matrix(node)
        require(np.isfinite(matrix).all() and np.max(np.abs(matrix)) <= 1e9)
        if "mesh" in node:
            instances += 1
            for part in gj["meshes"][index(node["mesh"])]["primitives"]:
                require(
                    part.get("mode", 4) == 4
                    and "KHR_draco_mesh_compression" not in part.get("extensions", {})
                )
                uv = uv and "TEXCOORD_0" in part["attributes"]
                v = accessor(gj, binary, part["attributes"]["POSITION"], True)
                require(len(v) + base <= 750000, "vertex budget")
                t = (
                    accessor(gj, binary, part["indices"], False)
                    if "indices" in part
                    else np.arange(len(v))
                )
                total += len(t)
                require(
                    total <= 1500000 and len(t) % 3 == 0 and t.max() < len(v),
                    "indices or triangle budget",
                )
                verts.append(v @ matrix[:3, :3].T + matrix[:3, 3])
                tris.append(t.astype(np.int64).reshape(-1, 3) + base)
                base += len(v)
        for child in node.get("children", []):
            visit(child, matrix, depth + 1)

    for i in gj["scenes"][index(gj.get("scene", 0))]["nodes"]:
        visit(i, np.eye(4), 0)
    require(verts)
    v = np.concatenate(verts)
    require(np.isfinite(v).all() and np.max(np.abs(v)) < 1e10)
    return v, np.concatenate(tris), instances, uv


def measure():
    info, binary = read_glb()
    v, t, instances, uv = geometry(info, binary)
    lo, hi = v.min(axis=0), v.max(axis=0)
    size = hi - lo
    edges, nonman = boundary_edges(v, t)
    axis = 0 if size[0] >= size[2] else 2
    bins = np.minimum(
        9, ((v[:, axis] - lo[axis]) / max(size[axis], 1e-10) * 10).astype(int)
    )
    profile = [
        np.ptp(v[bins == i], axis=0).round(5).tolist() if np.any(bins == i) else None
        for i in range(10)
    ]
    colors = [
        m.get("pbrMetallicRoughness", {}).get("baseColorFactor", [1, 1, 1, 1])
        for m in info.get("materials", [])[:128]
    ]
    require(all(len(c) == 4 and all(0 <= v <= 1 for v in c) for c in colors))
    result = dict(
        instances=instances,
        triangles=len(t),
        vertices=len(v),
        dimensions=size.tolist(),
        center=((lo + hi) / 2).tolist(),
        uv=uv,
        boundaryEdges=edges,
        nonManifold=nonman,
        profileAxis="XYZ"[axis],
        profile=profile,
        linearRGBA=colors,
    )
    issues = []
    if len(sys.argv) > 1:
        budget = int(sys.argv[1])
        require(budget > 0)
        if len(t) > budget:
            issues.append("scene triangle budget")
    if len(sys.argv) > 2:
        require(len(sys.argv) == 6, "budget sizeX sizeY sizeZ tolerance")
        *target, tolerance = map(float, sys.argv[2:])
        require(all(math.isfinite(x) and x >= 0 for x in target + [tolerance]))
        if np.max(abs(size - target)) > tolerance:
            issues.append("dimensions")
    print(json.dumps(dict(**result, issues=issues), allow_nan=False))
    return bool(issues)


try:
    sys.exit(int(measure()))
except (
    ValueError,
    TypeError,
    IndexError,
    KeyError,
    AttributeError,
    ArithmeticError,
    struct.error,
    RecursionError,
) as err:
    print("Invalid GLB:", ascii(str(err)[:120]), file=sys.stderr)
    sys.exit(2)
