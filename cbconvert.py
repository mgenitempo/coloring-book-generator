"""
cbconvert.py - Staged coloring-book conversion pipeline. Each step is independent,
batchable (file OR folder), and saves to its own stage folder. Run steps whenever.

  Step 1  lineart  : color/photo -> line art        -> line-art/<name>_line-art.png
  Step 2  mono     : line art   -> monochrome master -> monochrome/<name>_monochrome.png
  Step 3  variants : master     -> reverse/gray/dotted -> variants/<name>_<variant>.png

Examples:
  python cbconvert.py lineart  assets/            --out build --transparent
  python cbconvert.py mono     build/line-art/    --out build --thickness 3
  python cbconvert.py variants build/monochrome/  --out build
  python cbconvert.py lineart  photo.png --method edges      (flat clipart)

Notes:
  - Step 1 is best-effort algorithmic (XDoG / region edges). For tough painterly
    sources, drop an AI-generated line art into line-art/ and just run steps 2-3.
  - Pure image processing, no API keys / credits.
"""

import argparse
import os

import numpy as np
from PIL import Image
from scipy import ndimage

IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


# ---------- shared helpers ----------

def iter_inputs(path: str):
    if os.path.isdir(path):
        for name in sorted(os.listdir(path)):
            if os.path.splitext(name)[1].lower() in IMG_EXT:
                yield os.path.join(path, name)
    else:
        yield path


def stem(path: str) -> str:
    base = os.path.splitext(os.path.basename(path))[0]
    for suf in ("_line-art", "_monochrome", "_reverse", "_gray", "_dotted"):
        if base.endswith(suf):
            base = base[: -len(suf)]
    return base


def border_connected(mask: np.ndarray) -> np.ndarray:
    labels, n = ndimage.label(mask)
    if n == 0:
        return np.zeros_like(mask, dtype=bool)
    border = set(labels[0, :]) | set(labels[-1, :]) | set(labels[:, 0]) | set(labels[:, -1])
    border.discard(0)
    return np.isin(labels, list(border))


def save(img: Image.Image, out_dir: str, name: str) -> str:
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, name)
    img.save(path)
    print(f"[saved] {path}")
    return path


# ---------- step 1: line art ----------

def sketch(gray: np.ndarray, blur=1.2, thresh=0.16) -> np.ndarray:
    """Robust line art from any image: blurred gradient magnitude -> black lines."""
    g = ndimage.gaussian_filter(gray.astype(np.float32) / 255.0, blur)
    gx = ndimage.sobel(g, axis=1)
    gy = ndimage.sobel(g, axis=0)
    mag = np.hypot(gx, gy)
    mag /= np.max(mag) + 1e-6
    line = mag > thresh
    return np.where(line, 0, 255).astype(np.uint8)  # black lines on white


def lineart_edges(path: str, colors: int, smooth: int) -> np.ndarray:
    """Region-boundary line art (good for flat clipart): black lines on white."""
    img = Image.open(path).convert("RGB")
    if smooth > 0:
        img = img.filter(__import__("PIL.ImageFilter", fromlist=["ImageFilter"]).MedianFilter(smooth * 2 + 1))
    labels = np.asarray(img.quantize(colors=max(2, colors)))
    edge = np.zeros(labels.shape, dtype=bool)
    edge[:, :-1] |= labels[:, :-1] != labels[:, 1:]
    edge[:-1, :] |= labels[:-1, :] != labels[1:, :]
    lbl, n = ndimage.label(edge)
    if n:
        sizes = ndimage.sum(np.ones_like(lbl), lbl, range(1, n + 1))
        edge = np.isin(lbl, [i + 1 for i, s in enumerate(sizes) if s >= 10])
    return np.where(edge, 0, 255).astype(np.uint8)  # black lines on white


def cmd_lineart(args):
    out_dir = os.path.join(args.out, "line-art")
    for path in iter_inputs(args.input):
        if args.method == "edges":
            line = lineart_edges(path, args.colors, args.smooth)
        else:
            line = sketch(np.asarray(Image.open(path).convert("L")), thresh=args.thresh)
        if args.transparent:
            ink = line < 128
            rgba = np.zeros((*line.shape, 4), np.uint8)
            rgba[ink] = (0, 0, 0, 255)            # black lines, rest transparent
            img = Image.fromarray(rgba, "RGBA")
        else:
            img = Image.fromarray(line, "L")
        save(img, out_dir, f"{stem(path)}_line-art.png")


# ---------- step 2: monochrome master ----------

def cmd_mono(args):
    out_dir = os.path.join(args.out, "monochrome")
    for path in iter_inputs(args.input):
        im = Image.open(path)
        gray = np.asarray(im.convert("L"))
        ink = gray < 128
        thick = ndimage.binary_dilation(ink, iterations=max(1, args.thickness))
        nonink = ~ink
        background = border_connected(nonink) if not args.solid else np.zeros_like(ink, bool)
        white = thick | background           # white = carved lines + outer background
        out = np.where(white, 255, 0).astype(np.uint8)   # black fills elsewhere
        save(Image.fromarray(out, "L"), out_dir, f"{stem(path)}_monochrome.png")


# ---------- step 3: variants ----------

def dot_pattern(shape, spacing=10, radius=2) -> np.ndarray:
    yy, xx = np.mgrid[0 : shape[0], 0 : shape[1]]
    cy, cx = yy % spacing, xx % spacing
    return ((cy - spacing // 2) ** 2 + (cx - spacing // 2) ** 2) <= radius * radius


def gradient_for(shape) -> np.ndarray:
    try:
        from meshgrad import make_gradient
        rng = np.random.default_rng()
        g = np.asarray(make_gradient(shape[1], shape[0], rng, blobs=7, swirl=0.5, palette=None).convert("RGB"))
        return g[: shape[0], : shape[1]]
    except Exception:
        return np.broadcast_to(np.array([200, 170, 150], np.uint8), (*shape, 3)).copy()


def cmd_variants(args):
    out_dir = os.path.join(args.out, "variants")
    which = set(args.which.split(","))
    for path in iter_inputs(args.input):
        gray = np.asarray(Image.open(path).convert("L"))
        black = gray < 128                       # colorable fill areas
        white = ~black
        background = border_connected(white)     # outer sky/paper
        lines = white & ~background              # carved white lines

        if "gray" in which:
            out = np.full((*gray.shape, 3), 255, np.uint8)
            out[black] = (128, 128, 128)
            save(Image.fromarray(out, "RGB"), out_dir, f"{stem(path)}_gray.png")

        if "reverse" in which:
            grad = gradient_for(gray.shape)
            out = np.full((*gray.shape, 3), 255, np.uint8)
            out[black] = grad[black]
            save(Image.fromarray(out, "RGB"), out_dir, f"{stem(path)}_reverse.png")

        if "dotted" in which:
            out = np.full(gray.shape, 255, np.uint8)
            dots = dot_pattern(gray.shape, args.dot_spacing, args.dot_radius)
            out[black & dots] = 0                 # dots inside colorable areas
            edge = ndimage.binary_dilation(lines, iterations=2) & ~lines
            out[edge] = 0                          # thin black edge so white lines read
            save(Image.fromarray(out, "L"), out_dir, f"{stem(path)}_dotted.png")


# ---------- cli ----------

def main() -> int:
    p = argparse.ArgumentParser(description="Staged coloring-book conversion")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("lineart", help="Step 1: color -> line art")
    a.add_argument("input"); a.add_argument("--out", default="build")
    a.add_argument("--method", choices=["sketch", "edges"], default="sketch")
    a.add_argument("--thresh", type=float, default=0.16, help="sketch: edge sensitivity (lower=more lines)")
    a.add_argument("--transparent", action="store_true")
    a.add_argument("--colors", type=int, default=8); a.add_argument("--smooth", type=int, default=2)
    a.set_defaults(func=cmd_lineart)

    b = sub.add_parser("mono", help="Step 2: line art -> monochrome master")
    b.add_argument("input"); b.add_argument("--out", default="build")
    b.add_argument("--thickness", type=int, default=3); b.add_argument("--solid", action="store_true")
    b.set_defaults(func=cmd_mono)

    c = sub.add_parser("variants", help="Step 3: master -> reverse/gray/dotted")
    c.add_argument("input"); c.add_argument("--out", default="build")
    c.add_argument("--which", default="reverse,gray,dotted")
    c.add_argument("--dot-spacing", type=int, default=10); c.add_argument("--dot-radius", type=int, default=2)
    c.set_defaults(func=cmd_variants)

    args = p.parse_args()
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
