#!/usr/bin/env python3
"""Print images as one-colour square cells with a Bayer 8x8 threshold. Writes OUT.png and OUT.svg."""
import argparse

import numpy as np
from PIL import Image

import prep

p = argparse.ArgumentParser(description=__doc__)
prep.add_args(p)
p.set_defaults(ink="#0C0BDC", ground="#EDE7DA", light=315)
g = p.add_argument_group("cells")
g.add_argument("--cell", type=int, help="cell size in whole px (default: 1%% of the long side)")
args = p.parse_args()

W, H = prep.parse_size(args.size)
cell = args.cell or max(2, round(max(W, H) / 100))
if cell < 2:
    prep.die("--cell must be at least 2")
prep.open_out(args)
tone, cover = prep.build(args, cell, floor=0.2)

# One average per cell; the canvas edge may cut the last row and column.
rows, cols = -(-H // cell), -(-W // cell)


def cells(a):
    a = np.pad(a, ((0, rows * cell - H), (0, cols * cell - W)), mode="edge")
    return a.reshape(rows, cell, cols, cell).mean((1, 3))


share = cells(cover)
level = cells(tone) / np.maximum(share, 1e-6)

b = np.array([[0]])
for _ in range(3):
    b = np.block([[4 * b, 4 * b + 2], [4 * b + 3, 4 * b + 1]])
threshold = np.tile((b + 0.5) / 64, (rows // 8 + 1, cols // 8 + 1))[:rows, :cols]
on = (share >= 0.5) & (level > threshold)

m = np.kron(on, np.ones((cell, cell), bool))[:H, :W]
ink = prep.rgb(args.ink)
clear = args.ground == "none"
px = np.empty((H, W, 4), np.uint8)
px[:] = ink + (0,) if clear else prep.rgb(args.ground) + (255,)
px[m] = ink + (255,)
Image.fromarray(px).convert("RGBA" if clear else "RGB").save(args.out + ".png")

# Trace outlines instead of writing one rect per cell: no hairline seams, one editable shape.
grid = np.pad(on, 1)
nxt = {}
for y, x in zip(*np.nonzero(on)):
    for out, a, c in ((grid[y, x + 1], (x, y), (x + 1, y)), (grid[y + 1, x + 2], (x + 1, y), (x + 1, y + 1)),
                      (grid[y + 2, x + 1], (x + 1, y + 1), (x, y + 1)), (grid[y + 1, x], (x, y + 1), (x, y))):
        if not out:
            nxt.setdefault((int(a[0]), int(a[1])), []).append((int(c[0]), int(c[1])))
path = []
while nxt:
    start = at = next(iter(nxt))
    d0, loop = None, []
    while True:
        opts = nxt[at]
        # Where two cells touch only at a corner, turn right so each keeps its own outline.
        to = opts[0]
        if len(opts) > 1 and d0:
            to = next((o for o in opts if (o[0] - at[0], o[1] - at[1]) == (-d0[1], d0[0])), to)
        opts.remove(to)
        if not opts:
            del nxt[at]
        d1 = (to[0] - at[0], to[1] - at[1])
        if d1 != d0:
            loop.append(at)
        at, d0 = to, d1
        if at == start:
            break
    s = "M%d %d" % (loop[0][0] * cell, loop[0][1] * cell)
    for (x0, y0), (x1, y1) in zip(loop, loop[1:]):
        s += "H%d" % (x1 * cell) if y0 == y1 else "V%d" % (y1 * cell)
    path.append(s + "Z")

hexa = "#%02X%02X%02X"
with open(args.out + ".svg", "w") as f:
    f.write('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
            'shape-rendering="crispEdges">\n' % (W, H, W, H))
    if not clear:
        f.write('<rect width="%d" height="%d" fill="%s"/>\n' % (W, H, hexa % prep.rgb(args.ground)))
    f.write('<path fill="%s" d="%s"/>\n</svg>\n' % (hexa % ink, "".join(path)))

prep.report(args, tone, cover, "%d cells of %d px on a %dx%d grid" % (on.sum(), cell, cols, rows))
