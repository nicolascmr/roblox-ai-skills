"""Blender background only, isolated JSON primitives -> new GLB & contact sheet."""

import json
import math
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Vector


def need(ok):
    if not ok:
        raise ValueError("invalid batch or unsafe Blender invocation")


def vec(values, lo=-10000, hi=10000):
    need(type(values) is list and len(values) == 3)
    need(all(type(v) in (float, int) and lo <= v <= hi for v in values))
    return values


def create(part, objects):
    kind = part["kind"]
    if kind == "box":
        bpy.ops.mesh.primitive_cube_add(size=1)
    elif kind == "ball":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=12, ring_count=8)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(radius1=0.5, radius2=0, depth=1, vertices=12)
    elif kind == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=1, vertices=12)
    else:
        raise ValueError("unknown primitive")
    obj = bpy.context.object
    idx = len(objects)
    obj.name = "Part_%03d" % idx
    if "parent" in part:
        p = part["parent"]
        need(type(p) is int and 0 <= p < idx)
        obj.parent = objects[p]
    obj.location = vec(part["at"])
    pivot = Vector(vec(part.get("pivot", [0, 0, 0])))
    dims = vec(part["size"], 0.001)
    for vertex in obj.data.vertices:
        vertex.co = Vector([a * b for a, b in zip(vertex.co, dims)]) - pivot
    obj.data.update()
    mat = bpy.data.materials.new("Tint")
    mat.diffuse_color = (*vec(part["rgb"], 0, 1), 1)
    mat.use_nodes = True
    surface = next(
        node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED"
    )
    surface.inputs["Base Color"].default_value = mat.diffuse_color
    obj.data.materials.append(mat)
    obj.rotation_euler = [math.radians(x) for x in vec(part.get("degrees", [0, 0, 0]))]
    keys = part.get("keys", [])
    need(type(keys) is list and len(keys) <= 60)
    last = -1
    for frame, angles in keys:
        need(type(frame) is int and last < frame <= 240)
        obj.rotation_euler = [math.radians(x) for x in vec(angles)]
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)
        last = frame
    return obj


def project(objects, axes, x, y):
    # Orthographic painter's algorithm. Flat preview of poses, not final lighting.
    polys = []
    u, v, z = axes
    for obj in objects:
        tint = obj.data.materials[0].diffuse_color
        points = [obj.matrix_world @ p.co for p in obj.data.vertices]
        for face in obj.data.polygons:
            pts = [points[i] for i in face.vertices]
            color = "#" + "".join(
                "%02x" % round(255 * value ** (1 / 2.2)) for value in tint[:3]
            )
            polys.append(
                (sum(p[z] for p in pts) / len(pts), color, [(p[u], -p[v]) for p in pts])
            )
    xs, ys = zip(*(p for _, _, pts in polys for p in pts))
    scale = 184 / max(max(xs) - min(xs), max(ys) - min(ys), 0.0001)
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    for _, color, points in sorted(polys, reverse=(z == 1)):
        coords = " ".join(
            f"{x + 105 + scale * (a - cx):.2f},{y + 105 + scale * (b - cy):.2f}"
            for a, b in points
        )
        yield f'<polygon points="{coords}" fill="{color}" stroke="#101720" stroke-width=".28"/>'


def build(spec, dest):
    parts = spec["parts"]
    need(type(parts) is list and 0 < len(parts) <= 64)
    objects = []
    for part in parts:
        objects.append(create(part, objects))
    frames = spec.get("frames", [0])
    need(type(frames) is list and 0 < len(frames) <= 6)
    scene = bpy.context.scene
    scene.frame_start = 0
    scene.frame_end = max([1] + [key[0] for p in parts for key in p.get("keys", [])])
    scene.render.fps = 30
    xml = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="630" height="{len(frames) * 226}"><rect width="100%" height="100%" fill="#132030"/>'
    ]
    for i, frame in enumerate(frames):
        need(type(frame) is int and 0 <= frame <= 240)
        scene.frame_set(frame)
        for j, axes in enumerate([(0, 2, 1), (1, 2, 0), (0, 1, 2)]):
            xml.extend(project(objects, axes, j * 210, i * 226))
        xml.append(
            f'<text x="12" y="{i * 226 + 220}" fill="white">f{frame} · XZ / YZ / XY</text>'
        )
    with dest.with_suffix(".svg").open("x", encoding="utf-8") as out:
        out.write("".join(xml) + "</svg>")
    scene.frame_set(0)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    status = bpy.ops.export_scene.gltf(
        filepath=str(dest.with_suffix(".glb")),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_animations=True,
        export_frame_range=True,
    )
    need("FINISHED" in status)
    for obj in objects:
        bpy.data.objects.remove(obj, do_unlink=True)


need(
    bpy.app.background
    and not bpy.data.filepath
    and "--factory-startup" in sys.argv
    and "--disable-autoexec" in sys.argv
    and "--enable-autoexec" not in sys.argv
    and "-y" not in sys.argv
)
raw = sys.stdin.buffer.read(200001)
need(len(raw) <= 200000)
specs = json.loads(raw)["models"]
need(type(specs) is list and 0 < len(specs) <= 8)
folder = Path(tempfile.mkdtemp(prefix="models-", dir=Path.cwd()))
for i, spec in enumerate(specs):
    build(spec, folder / ("asset-%02d" % i))
print("RESULT", folder)
