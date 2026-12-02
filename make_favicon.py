#!/usr/bin/env python3
"""Generate the AI Body Blueprint favicon set.

Brand (from index.html / og-image.svg): a "smart fitness" robot mark on a dark
navy tile, teal->blue accent gradient (#00f2c3 -> #0099ff), page bg #0a0f1a.

Mark geometry lives in a 32-unit design space and is drawn with PIL at a
supersample, then LANCZOS-downscaled per size so each frame gets its own AA.

Usage:
  python3 make_favicon.py            # (re)generate the full set
  python3 make_favicon.py --check    # print metrics, write nothing
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent

# brand palette
NAVY_DARK = (10, 15, 26)      # #0a0f1a
NAVY_TILE = (15, 52, 96)      # #0f3460
TEAL = (0, 242, 195)          # #00f2c3
BLUE = (0, 153, 255)          # #0099ff

# 32-unit design space
SS = 8  # supersample factor


def _sc(v: float) -> int:
    return round(v * SS)


def draw_mark(size_units: int = 32) -> Image.Image:
    """Draw the robot mark at `size_units` logical units, supersampled."""
    W = size_units * SS
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # tile: rounded rect (rx = 7/32)
    d.rounded_rectangle(
        [_sc(0.5), _sc(0.5), _sc(31.5), _sc(31.5)],
        radius=_sc(7),
        fill=NAVY_TILE + (255,),
    )

    # antenna (min stroke ~3/32)
    d.rounded_rectangle(
        [_sc(16 - 1.5), _sc(6.5), _sc(16 + 1.5), _sc(12.5)],
        radius=_sc(1.5),
        fill=TEAL + (255,),
    )
    # antenna tip dot
    d.ellipse(
        [_sc(16 - 2.2), _sc(5.5 - 2.2), _sc(16 + 2.2), _sc(5.5 + 2.2)],
        fill=BLUE + (255,),
    )

    # head
    d.rounded_rectangle(
        [_sc(5), _sc(12), _sc(27), _sc(28)],
        radius=_sc(6),
        fill=TEAL + (255,),
    )

    # eyes (dark navy punched into the teal face)
    for ex in (12, 20):
        d.ellipse(
            [_sc(ex - 2.8), _sc(20 - 2.8), _sc(ex + 2.8), _sc(20 + 2.8)],
            fill=NAVY_DARK + (255,),
        )

    return img


def _ink_coverage(im: Image.Image) -> float:
    """Fraction of non-transparent pixels (the mark + tile)."""
    hist = im.getchannel("A").histogram()
    return 1.0 - hist[0] / sum(hist)


def _write_ico(frames: list[tuple[int, Image.Image]], path: Path) -> None:
    import io

    entries = []
    for size, im in frames:
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        entries.append((buf.getvalue(), size, size))
    with path.open("wb") as f:
        f.write(struct.pack("<HHH", 0, 1, len(entries)))
        offset = 6 + 16 * len(entries)
        for png, w, h in entries:
            f.write(struct.pack("<BBBBHHII", w % 256, h % 256, 0, 0, 1, 32, len(png), offset))
            offset += len(png)
        for png, _, _ in entries:
            f.write(png)


def build(check: bool = False) -> None:
    mark = draw_mark(32)
    sizes = {"favicon-16.png": 16, "favicon-32.png": 32, "favicon-48.png": 48,
             "apple-touch-icon.png": 180}
    rendered = {n: mark.resize((s, s), Image.LANCZOS) for n, s in sizes.items()}

    if check:
        for name, size in sizes.items():
            print(f"{name:22s} {size}x{size}  ink={_ink_coverage(rendered[name]):.1%}")
        return

    for name, im in rendered.items():
        im.save(ROOT / name)
    _write_ico(
        [(16, rendered["favicon-16.png"]), (32, rendered["favicon-32.png"]),
         (48, rendered["favicon-48.png"])],
        ROOT / "favicon.ico",
    )
    print("wrote favicon-16/32/48.png, apple-touch-icon.png, favicon.ico")


if __name__ == "__main__":
    build(check="--check" in sys.argv)
