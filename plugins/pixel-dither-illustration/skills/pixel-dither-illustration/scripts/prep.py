"""Turn source images into an ink map (0 = bare ground, 1 = full ink) laid out on a canvas.

Same file in the dots and the squares skill, so both treat a picture identically.
"""
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = 1400  # sources are analysed at this size; the grid is far coarser than that


def add_args(p):
    p.add_argument("images", nargs="+", help="source image(s): PNG, JPEG, WebP, TIFF")
    p.add_argument("-o", "--out", required=True, help="output path without extension")
    p.add_argument("--size", default="1600x1600", help="canvas in px, WxH")
    p.add_argument("--ink", help="ink colour")
    p.add_argument("--ground", help="ground colour, or 'none' for transparent")
    g = p.add_argument_group("subject")
    g.add_argument("--cutout", default="auto",
                   help="auto | flat | vision | none (use the full frame) | path to a mask PNG, white = subject")
    g.add_argument("--tol", type=float, default=28, help="flat cutout: colour distance still counted as background")
    g.add_argument("--holes", action="store_true",
                   help="flat cutout: also remove enclosed background-coloured areas (ring, handle)")
    g = p.add_argument_group("layout")
    g.add_argument("--scale", type=float, default=0.86, help="subject size as a share of the canvas")
    g.add_argument("--in-place", action="store_true",
                   help="keep the subject where it is in the source, which fills the canvas (for replacing a picture)")
    g.add_argument("--place", action="append", metavar="X,Y,SCALE[,ROT[,N]]",
                   help="put a copy at centre X,Y (0-1, may bleed off), longest side SCALE x canvas "
                        "width, rotated ROT degrees clockwise, from image N (1-based). Repeatable; later = on top")
    g = p.add_argument_group("tone")
    g.add_argument("--polarity", choices=["auto", "light", "dark"], default="auto",
                   help="which tones get the most ink; auto = light if the ink is lighter than the ground")
    g.add_argument("--gamma", type=float, default=1.0, help=">1 = less ink in the midtones, <1 = more")
    g.add_argument("--contrast", type=float, default=1.0)
    g.add_argument("--detail", type=float, default=0.0,
                   help="0-3: local contrast, brings out small features such as a face")
    g.add_argument("--save-mask", metavar="PNG", help="also save the cutout of the first image, to edit and pass to --cutout")
    g.add_argument("--floor", type=float, default=None, help="least ink inside the subject; holds the outline")
    g.add_argument("--blur", type=float, default=0.6, help="smoothing in grid steps; more = simpler shapes")
    g.add_argument("--relief", type=float, default=None,
                   help="0-1: replace the picture's tones with a modelled 3D light (auto: 1 for flat art, else 0)")
    g.add_argument("--light", type=float, default=45, help="relief light direction, degrees clockwise from the top")


def die(msg):
    sys.exit("error: " + msg)


def parse_size(s):
    try:
        w, h = (int(v) for v in s.lower().split("x"))
        assert w > 0 and h > 0
        return w, h
    except (ValueError, AssertionError):
        die("--size must look like 1600x1200")


def rgb(c):
    try:
        return ImageColor.getrgb(c)[:3]
    except ValueError:
        die("unknown colour %r" % c)


def luma(c):
    c = np.asarray(c, float)
    return (0.299 * c[..., 0] + 0.587 * c[..., 1] + 0.114 * c[..., 2]) / 255


def blur(a, sigma):
    """Gaussian blur of a float array (Pillow only blurs 8-bit images)."""
    if sigma <= 0:
        return a
    pad = int(3 * sigma) + 1
    b = np.pad(a, pad, mode="edge")
    fy = np.fft.fftfreq(b.shape[0])[:, None]
    fx = np.fft.rfftfreq(b.shape[1])[None]
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (fy ** 2 + fx ** 2))
    return np.fft.irfft2(np.fft.rfft2(b) * g, b.shape)[pad:-pad, pad:-pad]


# ---------------------------------------------------------------- cutout

def border(a):
    return np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])


def flat_mask(im, tol, holes):
    a = np.asarray(im.convert("RGB")).astype(float)
    edge = border(a)
    bg = np.median(edge, axis=0)
    share = (np.linalg.norm(edge - bg, axis=1) < tol).mean()
    near = np.linalg.norm(a - bg, axis=2) < tol
    if not holes:  # keep only the background that reaches the border
        h, w = near.shape
        f = Image.new("L", (w + 2, h + 2), 255)
        f.paste(Image.fromarray((near * 255).astype(np.uint8)), (1, 1))
        ImageDraw.floodfill(f, (0, 0), 128)
        near = np.asarray(f)[1:-1, 1:-1] == 128
    m = Image.fromarray(((~near) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
    return np.asarray(m) / 255.0, share


def vision_mask(im):
    """Subject mask from Apple's Vision framework (macOS 14+). Runs locally. None if unavailable."""
    if sys.platform != "darwin" or not shutil.which("swift"):
        return None
    with tempfile.TemporaryDirectory() as d:
        src, dst = os.path.join(d, "in.png"), os.path.join(d, "out.png")
        im.convert("RGB").save(src)
        r = subprocess.run(["swift", os.path.join(HERE, "cutout_macos.swift"), src, dst],
                           capture_output=True, text=True)
        if r.returncode or not os.path.exists(dst):
            print("note: Vision cutout failed: " + (r.stderr.strip().splitlines() or ["?"])[-1])
            return None
        return np.asarray(Image.open(dst).convert("L").resize(im.size)) / 255.0


def get_mask(im, args):
    mode = args.cutout
    if mode == "none":
        return np.ones((im.height, im.width)), "full frame"
    if mode not in ("auto", "flat", "vision"):
        if not os.path.exists(mode):
            die("--cutout: no such mask file: " + mode)
        return np.asarray(Image.open(mode).convert("L").resize(im.size)) / 255.0, "mask file"
    if mode == "auto":
        alpha = np.asarray(im.getchannel("A")) / 255.0
        if (alpha < 0.5).mean() > 0.01:
            return alpha, "alpha channel"
    if mode in ("auto", "flat"):
        m, share = flat_mask(im, args.tol, args.holes)
        if mode == "flat" or (share > 0.9 and 0.01 < m.mean() < 0.97):
            return m, "flat background"
    m = vision_mask(im)
    if m is not None and m.mean() > 0.005:
        return m, "macOS Vision"
    die("could not separate the subject from its background. Pass --cutout MASK.png "
        "(white = subject), or --cutout none to print the full frame.")


# ---------------------------------------------------------------- tone

def relief(mask, angle):
    """Shade a silhouette as if it were inflated: a stand-in for a simple 3D model."""
    full = mask.shape
    q = Image.fromarray(np.pad(mask, 8).astype(np.float32), "F")  # smooth shapes: a third of the size is enough
    m = (np.asarray(q.resize((max(1, q.width // 3), max(1, q.height // 3)), Image.BOX)) > 0.5).astype(float)
    # Half the thickness of the shape: how far it can be blurred before its core fades.
    s, core = 2.0, 2.0
    while s < max(m.shape) / 3 and blur(m, s)[m > 0].max(initial=0) > 0.75:
        core, s = s, s * 1.3
    height = sum(np.clip(blur(m, core * k) - 0.5, 0, 1) * core * k for k in (0.25, 0.5, 1.0, 1.5)) * m
    gy, gx = np.gradient(blur(height, core * 0.15))
    n = np.dstack([-gx * 2.4, -gy * 2.4, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    t = np.radians(angle)
    lit = np.clip(n[..., 0] * np.sin(t) * 0.75 - n[..., 1] * np.cos(t) * 0.75 + n[..., 2] * 0.66, 0, 1)
    lit = Image.fromarray(lit.astype(np.float32), "F").resize(q.size, Image.BICUBIC)
    return np.asarray(lit)[8:8 + full[0], 8:8 + full[1]]


def stretch(t, mask):
    inside = t[mask > 0.5]
    lo, hi = np.percentile(inside, [2, 98])
    return np.clip((t - lo) / max(hi - lo, 1e-3), 0, 1)


def load(path, args, light_ink):
    """One source -> (ink, mask), cropped to the subject."""
    if not os.path.exists(path):
        die("no such image: " + path)
    try:
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGBA")
    except OSError:
        die("cannot read %s. Convert it to PNG first (macOS: sips -s format png IN --out OUT.png)" % path)
    k = WORK / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    mask, how = get_mask(im, args)
    if not (mask > 0.5).any():
        die("the cutout is empty for " + path)
    if args.save_mask and path == args.images[0]:
        Image.fromarray((mask * 255).astype(np.uint8)).save(args.save_mask)
    tone = luma(np.asarray(im))
    if args.detail > 0:
        s = WORK * 0.015
        near = blur(tone * mask, s) / np.maximum(blur(mask, s), 1e-3)
        tone = tone + args.detail * (tone - near) * mask
    lo, hi = np.percentile(tone[mask > 0.5], [5, 95])
    r = args.relief if args.relief is not None else (1.0 if hi - lo < 0.06 else 0.0)
    tone = stretch(tone, mask) if r < 1 else np.zeros_like(tone)
    if r > 0:
        tone = (1 - r) * tone + r * stretch(relief(mask, args.light), mask)
    tone = np.clip((tone - 0.5) * args.contrast + 0.5, 0, 1)
    ink = (tone if light_ink else 1 - tone) ** args.gamma
    if args.in_place:
        ys, xs = np.array([0, mask.shape[0] - 1]), np.array([0, mask.shape[1] - 1])
    else:
        ys, xs = np.nonzero(mask > 0.5)
    box = slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1)
    print("%s: cutout by %s, subject covers %d%% of the source, relief %.2g"
          % (os.path.basename(path), how, round(100 * (mask > 0.5).mean()), r))
    return ink[box], mask[box]


# ---------------------------------------------------------------- layout

def build(args, step, floor):
    """Returns (ink map, mask) at canvas size. `step` is the grid pitch in px."""
    W, H = parse_size(args.size)
    ink_l = luma(rgb(args.ink))
    ground_l = luma(rgb(args.ground)) if args.ground != "none" else (0.0 if ink_l > 0.5 else 1.0)
    light_ink = ink_l > ground_l if args.polarity == "auto" else args.polarity == "light"
    floor = floor if args.floor is None else args.floor
    src = [load(p, args, light_ink) for p in args.images]

    spots = []
    if args.place:
        for i, s in enumerate(args.place):
            try:
                v = [float(x) for x in s.split(",")]
                x, y, k = v[:3]
                rot = v[3] if len(v) > 3 else 0.0
                n = int(v[4]) - 1 if len(v) > 4 else i % len(src)
                ink, mask = src[n]
                assert n >= 0 and k > 0
            except (ValueError, IndexError, AssertionError):
                die("bad --place %r, expected X,Y,SCALE[,ROT[,N]]" % s)
            spots.append((ink, mask, x * W, y * H, k * W / max(ink.shape), rot))
    else:
        n = len(src)  # several images without --place: side by side
        for i, (ink, mask) in enumerate(src):
            h, w = ink.shape
            if (args.cutout == "none" or args.in_place) and n == 1:
                k = max(W / w, H / h)  # full frame covers the canvas
            else:
                k = args.scale * min(W / n / w, H / h)
            spots.append((ink, mask, (i + 0.5) * W / n, H / 2, k, 0.0))

    tone = np.zeros((H, W), np.float32)
    cover = np.zeros((H, W), np.float32)
    for ink, mask, cx, cy, k, rot in spots:
        size = max(1, round(ink.shape[1] * k)), max(1, round(ink.shape[0] * k))
        # Blur ink weighted by the mask, so the background never bleeds into the edge.
        small = [Image.fromarray(a.astype(np.float32), "F").resize(size, Image.BOX if k < 1 else Image.BICUBIC)
                 for a in (ink * mask, mask)]
        pad = int(step * 3)
        a, m = (np.pad(np.asarray(s), pad) for s in small)
        r = args.blur * step
        t = blur(a, r) / np.maximum(blur(m, r), 1e-3)
        t, m = (Image.fromarray(v.astype(np.float32), "F").rotate(-rot, Image.BICUBIC, expand=True) for v in (t, m))
        at = round(cx - t.width / 2), round(cy - t.height / 2)
        lt, lm = Image.new("F", (W, H)), Image.new("F", (W, H))
        lt.paste(t, at)
        lm.paste(m, at)
        on = np.asarray(lm) > 0.5
        tone[on] = np.asarray(lt)[on]
        cover[on] = 1
    tone = np.clip(tone, 0, 1)
    if args.cutout != "none":
        tone = floor + (1 - floor) * tone
    return tone * cover, cover


def report(args, tone, cover, extra):
    t = tone[cover > 0]
    if not t.size:
        die("nothing landed on the canvas; check --place")
    print("%s; ink inside subject: %d%% light, %d%% mid, %d%% solid"
          % (extra, *(round(100 * v) for v in ((t < .35).mean(), ((t >= .35) & (t < .8)).mean(), (t >= .8).mean()))))
    print("wrote %s.png and %s.svg" % (args.out, args.out))


def open_out(args):
    if args.out.lower().endswith((".png", ".svg")):
        args.out = args.out[:-4]
    for ext in (".png", ".svg"):
        if any(os.path.realpath(i) == os.path.realpath(args.out + ext) for i in args.images + [args.cutout]):
            die("--out would overwrite the source image; pick another name")
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
