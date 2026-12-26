"""White alpha sprites for tinting. One PNG atlas, no source path."""

import math
import struct
import sys
import zlib


def chunk(tag, body):
    return (
        struct.pack(">I", len(body))
        + tag
        + body
        + struct.pack(">I", zlib.crc32(tag + body))
    )


def intensity(kind, x, y, t):
    r = math.hypot(x, y)
    phi = math.atan2(y, x)
    if kind == "ring":
        return math.exp(-(((r - 0.14 - 0.68 * t) / 0.064) ** 2)) * (1 - 0.9 * t)
    if kind == "flash":
        return (
            math.exp(-r * (4 + 7 * t))
            * (0.5 + 2 * abs(math.cos(4 * phi + t)) ** 14)
            * (1 - 0.9 * t)
        )
    if kind == "smoke":
        edge = r + 0.07 * math.sin(5 * phi + 7 * t) + 0.06 * math.cos(3 * phi + t * 8)
        return (
            (0.5 + 0.5 * math.cos(8 * x + t) * math.cos(8 * y - 2 * t))
            * max(0, 1 - edge / (0.45 + 0.45 * t))
            * (1 - 0.88 * t)
        )
    if kind == "beam":
        return (
            math.exp(-abs(y) * 8)
            * math.cos(x * math.pi / 2) ** 2
            * (0.8 + 0.2 * math.cos(14 * x - t * 6.28))
        )
    raise ValueError("ring, flash, smoke or beam")


def render(kind, tile, grid):
    if (
        tile not in (32, 64, 128, 256, 512)
        or grid not in (1, 2, 4, 8)
        or grid * tile > 1024
    ):
        raise ValueError("tile 32..512, grid 1/2/4/8, max edge 1024")
    n = tile * grid
    raw = bytearray()
    for y in range(n):
        raw.append(0)
        for x in range(n):
            t = (y // tile * grid + x // tile) / max(1, grid * grid - 1)
            u, v = [2 * (c % tile) / (tile - 1) - 1 for c in (x, y)]
            a = intensity(kind, u, v, t) * min(1, (1 - max(abs(u), abs(v))) * 16)
            raw.extend((255, 255, 255, round(max(0, min(1, a)) * 255)))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


if len(sys.argv) != 4:
    sys.exit("flipbook.py ring 128 4")
sys.stdout.buffer.write(render(sys.argv[1], int(sys.argv[2]), int(sys.argv[3])))
