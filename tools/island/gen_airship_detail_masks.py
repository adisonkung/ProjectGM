"""Build the paint-region masks for the existing 960x740 airship envelopes."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ASSETS = Path(__file__).resolve().parents[2] / "public/island/airships"


def strength(signal, start, end):
    return np.clip((signal - start) / (end - start), 0, 1)


def ellipse(x, y, cx, cy, rx, ry):
    return strength(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2, 1, .8)


def detail_regions(pixels):
    r, g, b, _ = np.moveaxis(pixels, -1, 0)
    y, x = np.indices(r.shape) / 2
    blue = strength(b - r, 11, 34)
    green = strength(g - r, 9, 32)
    violet = strength(b - g, 9, 28) * strength(r - g, 3, 17)
    gold = strength(g - b, 13, 42) * strength(g / np.maximum(r, 1), .64, .80)
    red = strength(r - np.maximum(g, b), 21, 68)

    return {
        "abyssal-whale": green * strength(g, 97, 160),
        "aether-cathedra": blue * (x > 192),
        "astral-surveyor": violet,
        "blossom-caravan": np.maximum(green * (y > 151), gold * ellipse(x, y, 240, 112, 45, 31)),
        "cloud-citadel": blue * strength(b, 68, 118),
        "copperwind": gold * strength(g, 68, 125),
        "ember-phoenix": red * strength(g / np.maximum(r, 1), .28, .52),
        "emerald-rapier": green,
        "garnet-regent": red,
        "jade-dragon": np.maximum(ellipse(x, y, 247, 122, 15, 21), green * (y > 172)),
        "moon-court": np.maximum(ellipse(x, y, 287, 124, 35, 25), violet * (y > 143) * (x > 197) * (x < 355)),
        "skyfarer": gold * strength(r - b, 14, 44),
    }


def main():
    for path in sorted(ASSETS.glob("*-envelope.webp")):
        name = path.stem.removesuffix("-envelope")
        pixels = np.asarray(Image.open(path).convert("RGBA"), dtype=np.float32)
        detail = detail_regions(pixels)[name]
        # Feather the paint boundary and leave the source image's silhouette untouched.
        detail *= strength(pixels[..., 3], 210, 250)
        mask = Image.fromarray(np.rint(detail * 255).astype(np.uint8))
        mask.filter(ImageFilter.GaussianBlur(.65)).save(
            ASSETS / f"{name}-envelope-detail.webp", lossless=True, method=6
        )


if __name__ == "__main__":
    main()
