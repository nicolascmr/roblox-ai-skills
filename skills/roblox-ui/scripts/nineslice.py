"""Generate a scalable PNG frame and report the stretch rectangle on stderr."""

import re
import sys

from PIL import Image, ImageDraw

if len(sys.argv) != 5 or not all(
    re.fullmatch("[0-9a-fA-F]{6}", s) for s in sys.argv[3:]
):
    sys.exit("nineslice.py 12 2 103249 48D7BE")
radius, width = map(int, sys.argv[1:3])
if not 1 <= width <= radius <= 128:
    sys.exit("1 <= stroke <= radius <= 128")
edge = radius + width + 1
size = edge * 2 + 4
image = Image.new("RGBA", (size * 4, size * 4))
ImageDraw.Draw(image).rounded_rectangle(
    (0, 0, size * 4 - 1, size * 4 - 1),
    radius * 4,
    fill="#" + sys.argv[3],
    outline="#" + sys.argv[4],
    width=width * 4,
)
print("SliceCenter", edge, edge, size - edge, size - edge, file=sys.stderr)
image.resize((size, size), Image.Resampling.LANCZOS).save(
    sys.stdout.buffer, format="PNG"
)
