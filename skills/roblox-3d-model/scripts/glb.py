"""GLB 2.0 metadata only. Never resolve a URI or load a binary buffer."""

import json
import struct
import sys


def inspect(stream):
    magic, version, length, size, kind = struct.unpack("<4sIIII", stream.read(20))
    if (
        (magic, version, kind) != (b"glTF", 2, 0x4E4F534A)
        or size > 8388608
        or size + 20 > length
    ):
        raise ValueError("invalid GLB 2 header or JSON over 8 MiB")
    content = stream.read(size)
    if len(content) != size:
        raise ValueError("short JSON chunk")
    data = json.loads(content)
    if data["asset"]["version"] != "2.0" or not data["meshes"]:
        raise ValueError("expected glTF 2 meshes")
    triangles = 0
    for mesh in data["meshes"]:
        for part in mesh["primitives"]:
            index = part.get("indices", part["attributes"]["POSITION"])
            if type(index) is not int or index < 0 or part.get("mode", 4) != 4:
                raise ValueError("expected TRIANGLES and valid accessor")
            n = data["accessors"][index]["count"]
            if type(n) is not int or n <= 0 or n % 3:
                raise ValueError("invalid triangle count")
            triangles += n // 3
    if not triangles:
        raise ValueError("empty geometry")
    external = sum(
        "uri" in entry for key in ["buffers", "images"] for entry in data.get(key, [])
    )
    return dict(
        meshes=len(data["meshes"]),
        triangles=triangles,
        uriCount=external,
        materials=len(data.get("materials", [])),
        skins=len(data.get("skins", [])),
    )


try:
    budget = int(sys.argv[1])
    if budget <= 0:
        raise ValueError("positive triangle budget required")
    report = inspect(sys.stdin.buffer)
    print(json.dumps(report))
    sys.exit(int(report["triangles"] > budget or report["uriCount"] > 0))
except (
    IndexError,
    ValueError,
    KeyError,
    TypeError,
    RecursionError,
    struct.error,
    AttributeError,
):
    sys.exit("Invalid budget or unsupported GLB metadata")
