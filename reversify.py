"""
reversify.py - Convert existing art into the reverse / paper-cut linocut look:
bold filled BLACK shapes carved apart by THICK WHITE lines.

Two input modes:
  lineart  - a normal coloring page (black outlines on white). Lines -> thick
             white carved lines; enclosed regions -> black; outer background
             (sky) stays white. Deterministic and reliable.
  clipart  - flat color clipart. Subject -> black silhouette; internal color
             boundaries -> white carved lines; background stays white. Heuristic.

Examples:
  python reversify.py page.png --mode lineart --thickness 3 --out out
  python reversify.py clip.png --mode clipart --colors 8 --thickness 3 --out out
  python reversify.py page.png --mode lineart --solid       (no white sky, all black)
"""

import argparse
import os

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage


def load_gray(path: str) -> np.ndarray:
    return np.asarray(Image.open(path).convert("L"))


def border_connected(mask: np.ndarray) -> np.ndarray:
    """Return the subset of `mask` (True=region) connected to the image border."""
    labels, n = ndimage.label(mask)
    if n == 0:
        return np.zeros_like(mask, dtype=bool)
    border = set(labels[0, :]) | set(labels[-1, :]) | set(labels[:, 0]) | set(labels[:, -1])
    border.discard(0)
    return np.isin(labels, list(border))


def to_image(white_mask: np.ndarray) -> Image.Image:
    out = np.where(white_mask, 255, 0).astype(np.uint8)
    return Image.fromarray(out, "L")


def reversify_lineart(gray: np.ndarray, threshold: int, thickness: int, keep_bg: bool) -> Image.Image:
    ink = gray < threshold                      # the black outlines
    thick_line = ndimage.binary_dilation(ink, iterations=max(1, thickness))
    nonink = ~ink
    background = border_connected(nonink) if keep_bg else np.zeros_like(ink, dtype=bool)
    # White where a (thickened) line or the outer background sits; black elsewhere.
    white_mask = thick_line | background
    return to_image(white_mask)


def reversify_clipart(path: str, colors: int, threshold: int, thickness: int, keep_bg: bool, smooth: int) -> Image.Image:
    img = Image.open(path).convert("RGB")
    if smooth > 0:
        # Kill JPEG noise / texture so quantization yields clean flat regions.
        img = img.filter(ImageFilter.MedianFilter(size=smooth * 2 + 1))
    quant = img.quantize(colors=max(2, colors), method=Image.MEDIANCUT)
    labels = np.asarray(quant)                  # palette index per pixel

    # Internal edges = where the quantized label changes between neighbors.
    edge = np.zeros(labels.shape, dtype=bool)
    edge[:, :-1] |= labels[:, :-1] != labels[:, 1:]
    edge[:-1, :] |= labels[:-1, :] != labels[1:, :]
    # Drop speckle: keep only edge components above a minimum size.
    lbl, n = ndimage.label(edge)
    if n:
        sizes = ndimage.sum(np.ones_like(lbl), lbl, range(1, n + 1))
        keep = {i + 1 for i, s in enumerate(sizes) if s >= 12}
        edge = np.isin(lbl, list(keep))
    thick_edge = ndimage.binary_dilation(edge, iterations=max(1, thickness))

    # Background = the quantized region(s) connected to the border (the paper).
    gray = np.asarray(img.convert("L"))
    bright = gray > threshold                    # light areas, candidate background
    background = border_connected(bright) if keep_bg else np.zeros_like(bright, dtype=bool)

    # Subject = black fill; internal carved lines + background = white.
    white_mask = thick_edge | background
    return to_image(white_mask)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Convert art to reverse/paper-cut style")
    p.add_argument("input", help="Input image path")
    p.add_argument("--mode", choices=["lineart", "clipart"], default="lineart")
    p.add_argument("--threshold", type=int, default=128, help="0-255 ink/bg cutoff")
    p.add_argument("--thickness", type=int, default=3, help="White line thickness (dilation iters)")
    p.add_argument("--colors", type=int, default=8, help="clipart: color quantization count")
    p.add_argument("--smooth", type=int, default=2, help="clipart: pre-smoothing strength (0=off)")
    p.add_argument("--solid", action="store_true", help="No white background (everything black except lines)")
    p.add_argument("--out", default="out", help="Output folder")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    os.makedirs(args.out, exist_ok=True)
    keep_bg = not args.solid

    if args.mode == "lineart":
        result = reversify_lineart(load_gray(args.input), args.threshold, args.thickness, keep_bg)
    else:
        result = reversify_clipart(args.input, args.colors, args.threshold, args.thickness, keep_bg, args.smooth)

    base = os.path.splitext(os.path.basename(args.input))[0]
    path = os.path.join(args.out, f"{base}-reverse.png")
    result.save(path)
    print(f"[saved] {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
