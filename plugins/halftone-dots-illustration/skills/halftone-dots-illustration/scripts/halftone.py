#!/usr/bin/env python3
"""Print images as a one-colour 45-degree halftone. Writes OUT.png and OUT.svg."""
import argparse

import numpy as np
from PIL import Image, ImageDraw

import prep

p = argparse.ArgumentParser(description=__doc__)
prep.add_args(p)
p.set_defaults(ink="#FADF59", ground="#0C0BDC", gamma=1.25)
g = p.add_argument_group("dots")
g.add_argument("--pitch", type=float, help="distance between neighbouring dots, px (default: 1%% of the long side)")
g.add_argument("--min-dot", type=float, default=0.17, help="smallest dot radius, in pitches")
g.add_argument("--max-dot", type=float, default=0.74, help="largest dot radius, in pitches; above 0.71 dots fuse solid")
args = p.parse_args()

W, H = prep.parse_size(args.size)
pitch = args.pitch or max(W, H) / 100
if pitch < 3:
    prep.die("--pitch is too small to read as dots")
prep.open_out(args)
tone, cover = prep.build(args, pitch, floor=0.0)

# A square grid turned 45 degrees = rows half a diagonal apart, every other row shifted.
half = pitch / 2 ** 0.5
dots = []
for j in range(int(H / half) + 2):
    for i in range(j % 2, int(W / half) + 2, 2):
        x, y = i * half, j * half
        px, py = min(int(x), W - 1), min(int(y), H - 1)
        if cover[py, px]:
            r = pitch * (args.min_dot + (args.max_dot - args.min_dot) * tone[py, px])
            if r > 0.05 * pitch:
                dots.append((x, y, r))

SS = 4 if max(W, H) <= 3000 else 2
m = Image.new("L", (W * SS, H * SS), 0)
d = ImageDraw.Draw(m)
for x, y, r in dots:
    d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=255)
m = m.resize((W, H), Image.BOX)
ink = prep.rgb(args.ink)
if args.ground == "none":
    out = Image.new("RGBA", (W, H), ink + (0,))
    out.putalpha(m)
else:
    out = Image.new("RGB", (W, H), prep.rgb(args.ground))
    out.paste(ink, (0, 0), m)
out.save(args.out + ".png")

hexa = "#%02X%02X%02X"
with open(args.out + ".svg", "w") as f:
    f.write('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n' % (W, H, W, H))
    if args.ground != "none":
        f.write('<rect width="%d" height="%d" fill="%s"/>\n' % (W, H, hexa % prep.rgb(args.ground)))
    # All dots in one path: a single layer in design tools instead of thousands.
    d = "".join("M%.2f %.2fa%.2f %.2f 0 1 0 %.2f 0a%.2f %.2f 0 1 0 %.2f 0Z" % (x - r, y, r, r, 2 * r, r, r, -2 * r)
                for x, y, r in dots)
    f.write('<path fill="%s" d="%s"/>\n</svg>\n' % (hexa % ink, d))

prep.report(args, tone, cover, "%d dots, pitch %.3g px" % (len(dots), pitch))
