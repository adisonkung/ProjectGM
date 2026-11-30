"""Bake the seven approved Bai Long ImageGen sheets into battle FX strips."""

from math import pi, sin
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "assets/generated/bailong-ult"
SPRITES = ROOT / "public/sprites"
LANCZOS = Image.Resampling.LANCZOS


def clean_tile(tile, margin, threshold, feather):
    alpha = np.asarray(tile.getchannel("A"), dtype=np.float32)
    height, width = alpha.shape
    y, x = np.indices(alpha.shape)
    edge = np.minimum.reduce((x, y, width - 1 - x, height - 1 - y))
    alpha *= np.clip(edge / margin, 0, 1) * np.clip((alpha - threshold) / feather, 0, 1)
    tile.putalpha(Image.fromarray(alpha.astype(np.uint8)))
    return tile


def source_tiles(name, columns, row_bounds, cleanup):
    with Image.open(SOURCE / f"{name}.png") as source:
        art = source.convert("RGBA")
    for top, bottom in row_bounds:
        for col in range(columns):
            left = round(col * art.width / columns)
            right = round((col + 1) * art.width / columns)
            yield clean_tile(art.crop((left, top, right, bottom)), *cleanup), left, top


def place(tile, size, offset):
    frame = Image.new("RGBA", size)
    frame.alpha_composite(tile, offset)
    return frame


def ground_frames(name, columns, rows, size, ground, cleanup):
    tiles = source_tiles(name, columns, [(top, bottom) for top, bottom, _ in rows], cleanup)
    for index, (tile, _, top) in enumerate(tiles):
        pivot = rows[index // columns][2]
        yield place(tile, size, ((size[0] - tile.width) // 2, ground - (pivot - top)))


def thrust_frames():
    rows = [(143, 276, 214), (452, 619, 540), (783, 985, 903)]
    reach = [126, 211, 258, 307, 371, 416, 432, 444, 453]
    tiles = source_tiles("thrust", 3, [(top, bottom) for top, bottom, _ in rows], (11, 4, 13))
    for index, (tile, _, top) in enumerate(tiles):
        xs = np.where(np.asarray(tile.getchannel("A")) > 110)[1]
        start, end = xs.min(), xs.max()
        stretch = (reach[index] - 44) / (end - start)
        axis = rows[index // 3][2]
        tile = tile.resize((round(tile.width * stretch), tile.height), LANCZOS)
        yield place(tile, (480, 220), (round(44 - start * stretch), 110 - (axis - top)))


def sweep_frames():
    roots = [(65, 246), (458, 249), (851, 255), (1244, 253), (1640, 253),
             (51, 637), (457, 635), (846, 637), (1241, 634), (1642, 628)]
    tiles = source_tiles("sweep", 5, [(65, 347), (426, 755)], (8, 4, 13))
    for (tile, left, top), (x, y) in zip(tiles, roots, strict=True):
        yield place(tile, (440, 340), (70 - (x - left), 230 - (y - top)))


def coil_layers():
    tiles = source_tiles("coil", 4, [(0, 260), (264, 535), (541, 805), (809, 1086)], (9, 5, 14))
    y, x = np.indices((310, 380))
    weight = np.clip((y - (310 * .61 + .11 * (x - 190))) / (24 / .72), 0, 1)
    for tile, _, _ in tiles:
        frame = place(tile, (380, 310), ((380 - tile.width) // 2, (310 - tile.height) // 2))
        alpha = np.asarray(frame.getchannel("A"), dtype=np.float32)
        front_alpha = alpha * weight
        # Together the two layers restore the original alpha where no unit crosses the coil.
        rear_alpha = np.divide(alpha - front_alpha, 1 - front_alpha / 255,
                               out=np.zeros_like(alpha), where=front_alpha < 255)
        rear, front = frame.copy(), frame
        rear.putalpha(Image.fromarray(np.clip(rear_alpha, 0, 255).astype(np.uint8)))
        front.putalpha(Image.fromarray(front_alpha.astype(np.uint8)))
        yield rear, front


def dive_frames():
    noses = [(339, 126), (686, 200), (1000, 244), (1416, 298),
             (336, 659), (695, 680), (1055, 686), (1418, 691),
             (332, 1050), (698, 1054), (1057, 1060), (1376, 1050)]
    tiles = source_tiles("dive", 4, [(0, 362), (362, 724), (724, 1086)], (7, 6, 15))
    for index, ((tile, left, top), (nose_x, nose_y)) in enumerate(zip(tiles, noses, strict=True)):
        progress = index / (len(noses) - 1)
        dx = -43 * (1 - progress) - 13 * sin(progress * pi)
        dy = -141 * (1 - progress ** 1.48)
        scale = .62
        x = round(320 + dx - (nose_x - left) * scale)
        y = round(330 + dy - (nose_y - top) * scale)
        tile = tile.resize((round(tile.width * scale), round(tile.height * scale)), LANCZOS)
        bounds = tile.getbbox()
        if not bounds or not (0 <= x + bounds[0] < x + bounds[2] <= 520
                              and 0 <= y + bounds[1] < y + bounds[3] <= 500):
            raise ValueError(f"Dive frame {index + 1} exceeds its canvas")
        yield place(tile, (520, 500), (x, y))


def save_strip(name, frames, expected):
    frames = list(frames)
    if len(frames) != expected or len({frame.tobytes() for frame in frames}) != expected:
        raise ValueError(f"{name} must contain {expected} distinct frames")
    width, height = frames[0].size
    strip = Image.new("RGBA", (width * len(frames), height))
    for index, frame in enumerate(frames):
        strip.paste(frame, (width * index, 0))
    strip.save(SPRITES / f"fx-bailong-ult-{name}.png")


def main():
    save_strip("charge-dragon", ground_frames("charge", 4, [
        (185, 351, 303), (373, 691, 650), (697, 1060, 1011),
    ], (362, 362), 311, (12, 4, 14)), 12)
    save_strip("thrust", thrust_frames(), 9)
    save_strip("sweep", sweep_frames(), 10)
    save_strip("ascent", ground_frames("ascent", 4, [
        (36, 323, 284), (325, 682, 648), (685, 1071, 1022),
    ], (392, 428), 363, (9, 5, 14)), 12)
    rear, front = zip(*coil_layers())
    save_strip("coil-rear", rear, 16)
    save_strip("coil-front", front, 16)
    save_strip("dive", dive_frames(), 12)
    save_strip("impact", ground_frames("impact", 4, [
        (0, 259, 240), (259, 551, 516), (552, 822, 788), (823, 1086, 1056),
    ], (392, 320), 274, (8, 6, 15)), 16)


if __name__ == "__main__":
    main()
