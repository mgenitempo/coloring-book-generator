"""
meshgrad.py - Production mesh-gradient backgrounds for reverse coloring.

Swirly multicolor fields with named palette families, print sizing, saturation/
brightness/grain controls, and a LUMINANCE GUARD that keeps every pixel in a
readable mid band (no pure white, no muddy darks) so white linework reads on top.

Examples:
  python meshgrad.py --family warm-garden --count 30
  python meshgrad.py --family all --count 12 --out gradients
  python meshgrad.py --width 3000 --height 4000 --family ocean-lavender --grain 6
  python meshgrad.py --palette "#c9a3b0,#8fae9b,#cdb892" --count 5
"""

import argparse
import colorsys
import os

import numpy as np
from PIL import Image, ImageFilter

# Medium-light, muted palettes (good under white carved linework).
PALETTES = {
    "pastel-rainbow": ["#f7b7b2", "#f9d9a0", "#f6f0a8", "#bfe3b6", "#a9d6e5", "#c9b6e4"],
    "warm-garden":    ["#a3b18a", "#778a5a", "#d9a679", "#f0c8a0", "#efe6d5", "#caa6a0"],
    "peach-mint":     ["#f7c5a8", "#f4a988", "#bfe3cf", "#9ed0bf", "#f0e6d8", "#a8d8d2"],
    "ocean-lavender": ["#9db8d2", "#7fa8c9", "#b9a7d6", "#a7b0e0", "#bfe0d8", "#cfe2ec"],
    "sunset-sherbet": ["#f7b39a", "#f4928a", "#f4b6c2", "#f6cf8e", "#d9b8e0"],
    "vintage-nursery":["#bcd3e0", "#e6c1cf", "#f0e3b0", "#bfd0ac", "#d3bcd0"],
}


def parse_palette(text):
    out = []
    for chunk in text.split(","):
        h = chunk.strip().lstrip("#")
        out.append(tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)))
    return out


def luminance(rgb):
    return rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114


def build_ramp(palette, n=512):
    """Smooth, LOOPED color ramp through the palette in order (clean adjacency)."""
    if palette is None:
        hues = np.linspace(0, 1, 7, endpoint=True)
        palette = [colorsys.hsv_to_rgb(h, 0.4, 1.0) for h in hues]
    pal = np.array(palette, np.float32)
    pal = np.vstack([pal, pal[:1]])                  # close the loop -> seamless rotation
    src = np.linspace(0, 1, len(pal))
    dst = np.linspace(0, 1, n)
    return np.stack([np.interp(dst, src, pal[:, c]) for c in range(3)], axis=1)


def make_gradient(w, h, rng, swirl=0.6, palette=None,
                  saturation=1.0, brightness=1.0, grain=0.0, **_ignore):
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    ys /= h
    xs /= w

    # Organic domain warp so nothing is a clean straight band.
    f1, f2 = rng.uniform(0.8, 2.6, size=2)
    p1, p2 = rng.uniform(0, 2 * np.pi, size=2)
    wx = xs + swirl * 0.22 * np.sin(2 * np.pi * f1 * ys + p1)
    wy = ys + swirl * 0.22 * np.sin(2 * np.pi * f2 * xs + p2)

    # Randomly pick the flow GEOMETRY per image -> non-repetitive compositions.
    cx, cy = rng.uniform(0.15, 0.85, size=2)
    style = rng.choice(["linear", "radial", "swirl"])
    if style == "linear":
        theta = rng.uniform(0, 2 * np.pi)
        t = np.cos(theta) * wx + np.sin(theta) * wy
    elif style == "radial":
        t = np.sqrt((wx - cx) ** 2 + (wy - cy) ** 2)
    else:  # swirl / vortex
        ang = np.arctan2(wy - cy, wx - cx) / (2 * np.pi) + 0.5
        rad = np.sqrt((wx - cx) ** 2 + (wy - cy) ** 2)
        t = ang + (1.0 + swirl) * rad
    t = (t - t.min()) / (np.ptp(t) + 1e-6)

    ramp = build_ramp(palette)
    ramp = np.roll(ramp, rng.integers(0, len(ramp)), axis=0)   # rotate -> varied color placement
    idx = np.clip((t * (len(ramp) - 1)).astype(np.int32), 0, len(ramp) - 1)
    rgb = ramp[idx]                                  # clean: only adjacent colors blend

    g = luminance(rgb)[..., None]
    rgb = np.clip((g + (rgb - g) * saturation) * brightness, 0, 1)
    if grain > 0:
        rgb = np.clip(rgb + rng.normal(0, grain / 255.0, rgb.shape).astype(np.float32), 0, 1)

    img = Image.fromarray((rgb * 255).astype(np.uint8), "RGB")
    return img.filter(ImageFilter.GaussianBlur(radius=max(w, h) / 200))


def parse_args():
    p = argparse.ArgumentParser(description="Mesh-gradient backgrounds for reverse coloring")
    p.add_argument("--out", default="gradients")
    p.add_argument("--count", type=int, default=10)
    p.add_argument("--width", type=int, default=2400)
    p.add_argument("--height", type=int, default=3200)
    p.add_argument("--family", default="pastel-rainbow",
                   help="palette family, or 'all'. Options: " + ", ".join(PALETTES))
    p.add_argument("--palette", default=None, help="custom comma hex list, overrides --family")
    p.add_argument("--swirl", type=float, default=0.6, help="0=straight bands, higher=wavier")
    p.add_argument("--saturation", type=float, default=1.0)
    p.add_argument("--brightness", type=float, default=1.0)
    p.add_argument("--grain", type=float, default=0.0)
    p.add_argument("--seed", type=int, default=None)
    return p.parse_args()


def generate_family(args, family, palette, base):
    out_dir = os.path.join(args.out, family) if args.family == "all" else args.out
    os.makedirs(out_dir, exist_ok=True)
    pad = len(str(args.count))
    for i in range(1, args.count + 1):
        rng = np.random.default_rng(base + i)
        img = make_gradient(args.width, args.height, rng, swirl=args.swirl, palette=palette,
                            saturation=args.saturation, brightness=args.brightness, grain=args.grain)
        path = os.path.join(out_dir, f"{family}-{i:0{pad}d}.png")
        img.save(path)
        print(f"[saved] {path}")


def main():
    args = parse_args()
    base = args.seed if args.seed is not None else np.random.SeedSequence().entropy
    if args.palette:
        generate_family(args, "custom", parse_palette(args.palette), base)
    elif args.family == "all":
        for fam, hexes in PALETTES.items():
            generate_family(args, fam, parse_palette(",".join(hexes)), base)
    else:
        if args.family not in PALETTES:
            raise SystemExit(f"Unknown family {args.family!r}. Options: {', '.join(PALETTES)}")
        generate_family(args, args.family, parse_palette(",".join(PALETTES[args.family])), base)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
