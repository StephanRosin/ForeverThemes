#!/usr/bin/env python3
"""Writes the textures of the Classic 2.0 theme (Media/Themes/Classic2*.tga)
from the gold raw images (~/Bilder/ForeverGold, Nano Banana, magenta
background; the options windows' gold style, made in ForeverBuffWheel's
tools/make_gold). The raw images are not in this repository.

* Classic2Back.tga, 256 x 256, tiles: the backdrop (from B2, as the gold
  options windows: B1 shows repeating spots when tiled).
* Classic2Frame.tga, 256 x 256, tiles: hammered gold, the frame band's
  material (border_gold; its top-to-bottom sheen evened out).
* Classic2Banner.tga: the title band (02, its plain part), stretched over the title.
* Classic2Corner.tga, 64 x 64: the corner bracket, top left (corner_tl).
* Classic2Bar.tga, 256 x 32: a light bar texture (drawn here).
* Classic2CornerLarge.tga, 128 x 128: the options window's own corner (01),
  for big windows; its arms are LARGE_ARM of its side thick, fading out.
* Classic2HeadingEnd.tga: the scroll at the end of a heading's line (10).
* Classic2BannerOrnament.tga: the title band's ornamented right end (02),
  for title bands without buttons there.
* Classic2Watermark.tga, 256 x 256: the faint filigree (B5).
* Classic2Icon<Name>.tga, 64 x 64: embossed gold icons (small_icons, a 5 x 2
  grid, and the options windows' symbols), drawn untinted (Lib.Icon).

Run from the repository root:  python3 tools/make_classic2.py [raw folder]
Deterministic for the same raw images.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Bilder/ForeverGold")
OUT = os.path.join("Media", "Themes")
MAGENTA = np.array([255.0, 0.0, 255.0])
HD, ICON, CORNER = 256, 64, 64


def raw(name):
    return Image.open(os.path.join(SRC, name + ".png")).convert("RGB")


def trim(im):
    return im.crop(im.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox())


def keyed(im):
    """Magenta out: alpha from its share, colour unmixed, no pink seam
    (as make_gold)."""
    a = np.asarray(im).astype(float)
    magenta = np.minimum(a[..., 0], a[..., 2]) - a[..., 1]
    alpha = np.clip(1 - (magenta - 40) / 170, 0, 1)
    al = np.maximum(alpha, 1e-3)[..., None]
    color = np.clip((a - (1 - al) * MAGENTA) / al, 0, 255)
    r, g, b = color[..., 0], color[..., 1], color[..., 2]
    spill = (r > g + 8) & (b > g + 8)
    color[..., 2] = np.where(spill, g * 0.7, b)
    alpha[alpha < 0.15] = 0
    out = Image.fromarray(np.dstack([color, alpha * 255]).astype(np.uint8), "RGBA")
    out.putalpha(out.getchannel("A").filter(ImageFilter.MinFilter(3)))
    return trim(out)


def square(im, size, pad=0):
    """Fits im into a transparent size x size square, centred."""
    im = im.copy()
    im.thumbnail((size - 2 * pad, size - 2 * pad), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(im, ((size - im.width) // 2, (size - im.height) // 2), im)
    return canvas


def save(im, name):
    im.save(os.path.join(OUT, name + ".tga"))


def back():
    im = raw("B2").resize((HD, HD), Image.LANCZOS)
    return im.convert("RGBA")


def frame():
    """Hammered gold; the slow light change top to bottom (and left to
    right) taken out, so strips on every side look alike when they repeat."""
    a = np.asarray(raw("border_gold").resize((HD, HD), Image.LANCZOS)).astype(float)
    lum = a.mean(axis=2)
    rows = lum.mean(axis=1, keepdims=True)
    cols = lum.mean(axis=0, keepdims=True)
    k = np.ones(31) / 31
    smooth = lambda v: np.convolve(np.concatenate([v[-15:], v, v[:15]]), k, mode="valid")
    gain = lum.mean() / (smooth(rows[:, 0])[:, None] * smooth(cols[0])[None, :] / lum.mean())
    # Toned to the options windows' darker bronze.
    tone = np.array([0.74, 0.68, 0.6])
    return Image.fromarray(np.clip(a * gain[..., None] * tone, 0, 255).astype(np.uint8)).convert("RGBA")


def banner():
    """The plain part of the band: its ornament (right end) would lie under
    the header's buttons."""
    band = keyed(raw("02"))
    band = band.crop((0, 0, int(band.width * 0.7), band.height))
    return band.resize((512, 64), Image.LANCZOS)


def corner():
    return square(keyed(raw("corner_tl")), CORNER)


def bar():
    """Light, slightly rounded: lit at the top, a darker line at the foot."""
    y = np.linspace(0, 1, 32)[:, None]
    v = 0.96 - 0.22 * y + 0.06 * np.exp(-((y - 0.18) / 0.12) ** 2)
    v[-2:] *= 0.75
    v = np.repeat(v, 256, axis=1)
    g = np.clip(v * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([g, g, g, np.full_like(g, 255)]), "RGBA")


LARGE_ARM = 44 / 160


def corner_large():
    """The top-left corner of the options window's frame: its band and the
    gem block, the inside clear, the arms fading out at their ends."""
    a = np.asarray(keyed(raw("01")).crop((0, 0, 160, 160))).astype(float)
    y, x = np.mgrid[0:160, 0:160]
    inner = (x >= 44) & (y >= 44) & ~((x < 64) & (y < 64))
    a[inner, 3] = 0
    fade = np.clip((160 - np.maximum(x, y)) / 36, 0, 1)
    a[..., 3] *= fade
    return Image.fromarray(a.astype(np.uint8), "RGBA").resize((128, 128), Image.LANCZOS)


def heading_end():
    rule = keyed(raw("10"))
    piece = rule.crop((rule.width - 120, 0, rule.width, rule.height))
    return piece.resize((128, round(128 * piece.height / piece.width)), Image.LANCZOS)


def banner_ornament():
    band = keyed(raw("02"))
    # Only the scroll and gem: shorter, so a title runs into it less.
    piece = band.crop((int(band.width * 0.82), 0, band.width, band.height))
    return piece.resize((256, round(256 * piece.height / piece.width)), Image.LANCZOS)


def watermark():
    return square(keyed(raw("B5")), 256)


# small_icons.png: 5 x 2 cells, in this order.
GRID = ["ChevronUp", "ChevronDown", "ChevronRight", "Resize", "Mode",
        "Session", "SortLevel", "SortRecent", "Undock", "Infinity"]
# The options windows' symbols (grafik-liste.md numbers).
SINGLE = {"Gear": "23", "Lock": "77", "Unlock": "78", "Reset": "51"}


def icons():
    sheet = raw("small_icons")
    w, h = sheet.size
    out = {}
    for i, name in enumerate(GRID):
        c, r = i % 5, i // 5
        cell = sheet.crop((c * w // 5, r * h // 2, (c + 1) * w // 5, (r + 1) * h // 2))
        out[name] = square(keyed(cell), ICON, 2)
    for name, src in SINGLE.items():
        out[name] = square(keyed(raw(src)), ICON, 2)
    return out


def main():
    save(back(), "Classic2Back")
    save(frame(), "Classic2Frame")
    save(banner(), "Classic2Banner")
    save(corner(), "Classic2Corner")
    save(bar(), "Classic2Bar")
    save(corner_large(), "Classic2CornerLarge")
    for name, make in (("Classic2HeadingEnd", heading_end), ("Classic2BannerOrnament", banner_ornament)):
        im = make()
        print(name, im.size)
        save(im, name)
    save(watermark(), "Classic2Watermark")
    for name, im in icons().items():
        save(im, "Classic2Icon" + name)


if __name__ == "__main__":
    main()
