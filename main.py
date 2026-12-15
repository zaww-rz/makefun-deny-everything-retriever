"""Deny Everything: draws one editorial cartoon to /output/entry.png.

Pure standard library: a tiny rasterizer (ellipses, polygons, capsules,
a 5x7 caption font) renders at 2x and box-downsamples to 1024x1024,
then writes a PNG with zlib. No third-party packages, so it runs in
the pinned grader image exactly as it runs here.
"""

import math
import os
import random
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
px = bytearray(W * H * 3)

INK = (43, 32, 24)
WALL = (243, 229, 207)
WALL_SHADE = (232, 214, 186)
FLOOR = (196, 138, 90)
FLOOR_LINE = (170, 116, 72)
RUG = (176, 72, 62)
RUG_IN = (196, 96, 82)
SOFA = (31, 122, 114)
SOFA_DARK = (22, 94, 88)
SOFA_LIGHT = (52, 148, 138)
CUSHION = (38, 134, 124)
FLUFF = (255, 252, 244)
FLUFF_SHADE = (233, 224, 205)
GOLD = (232, 163, 61)
GOLD_DARK = (198, 128, 38)
CREAM = (250, 226, 178)
NOSE = (52, 36, 30)
PINK = (226, 130, 130)


def put(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(color)


def rect(x0, y0, x1, y1, color):
    x0, y0 = max(0, int(x0 * S)), max(0, int(y0 * S))
    x1, y1 = min(W, int(x1 * S)), min(H, int(y1 * S))
    row = bytes(color) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        px[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        x0, x1 = max(0, int(cx - dx)), min(W, int(cx + dx) + 1)
        i = (y * W + x0) * 3
        row = bytes(color) * (x1 - x0)
        px[i:i + len(row)] = row


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            x0, x1 = max(0, int(a)), min(W, int(b) + 1)
            i = (y * W + x0) * 3
            row = bytes(color) * (x1 - x0)
            px[i:i + len(row)] = row


def capsule(x1, y1, x2, y2, r, color):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color)


def outline_poly(points, r, color=INK):
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        capsule(x1, y1, x2, y2, r, color)


def blob(cx, cy, r, rng, color=FLUFF, shade=True):
    """One cloud of cushion stuffing: overlapping circles, ink rim."""
    bumps = [(cx + rng.uniform(-0.55, 0.55) * r,
              cy + rng.uniform(-0.4, 0.4) * r,
              r * rng.uniform(0.45, 0.75)) for _ in range(7)]
    for bx, by, br in bumps:
        circle(bx, by, br + 3, INK)
    for bx, by, br in bumps:
        circle(bx, by, br, color)
    if shade:
        ellipse(cx, cy + r * 0.42, r * 0.62, r * 0.2, FLUFF_SHADE)
        for bx, by, br in bumps[:3]:
            circle(bx - br * 0.25, by - br * 0.3, br * 0.45, color)


# 5x7 caption glyphs, only the letters the caption needs.
GLYPHS = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000"] * 7,
}


def caption(text, cy, scale, color=INK):
    width = len(text) * 6 * scale - scale
    x = (1024 - width) / 2
    for ch in text:
        glyph = GLYPHS[ch]
        for row, line in enumerate(glyph):
            for col, bit in enumerate(line):
                if bit == "1":
                    rect(x + col * scale, cy + row * scale,
                         x + (col + 1) * scale, cy + (row + 1) * scale, color)
        x += 6 * scale


def draw():
    rng = random.Random(20261215)
    # Room
    rect(0, 0, 1024, 716, WALL)
    rect(0, 700, 1024, 716, WALL_SHADE)
    rect(0, 716, 1024, 880, FLOOR)
    for y in range(748, 880, 34):
        rect(0, y, 1024, y + 3, FLOOR_LINE)
    ellipse(512, 838, 430, 52, RUG)
    ellipse(512, 838, 380, 40, RUG_IN)
    # A picture frame, knocked crooked by the blast
    frame = [(120, 92), (300, 70), (322, 240), (142, 262)]
    polygon(frame, INK)
    polygon([(140, 110), (288, 92), (304, 224), (156, 242)], (250, 244, 228))
    circle(222, 158, 34, (240, 190, 90))
    polygon([(156, 242), (220, 180), (262, 242)], (120, 160, 110))
    polygon([(220, 242), (272, 196), (304, 224)], (96, 140, 96))

    # Sofa: back, arms, seat base, legs
    for lx in (196, 796):
        rect(lx, 756, lx + 26, 812, INK)
    back = [(150, 330), (874, 330), (874, 620), (150, 620)]
    polygon(back, SOFA_DARK)
    rect(150, 330, 874, 356, SOFA_LIGHT)
    for cx in (318, 512, 706):                      # back cushions
        ellipse(cx, 452, 96, 104, SOFA)
        ellipse(cx, 438, 88, 92, SOFA_LIGHT)
        ellipse(cx, 452, 88, 92, SOFA)
    for ax in (96, 828):                            # arms
        polygon([(ax, 470), (ax + 100, 470), (ax + 100, 770), (ax, 770)], SOFA_DARK)
        ellipse(ax + 50, 470, 58, 40, SOFA)
        ellipse(ax + 50, 462, 50, 32, SOFA_LIGHT)
    polygon([(150, 620), (874, 620), (874, 772), (150, 772)], SOFA_DARK)
    rect(150, 736, 874, 772, SOFA)

    # The exploded cushion: two torn halves flung apart, jagged seams
    left = [(196, 612), (392, 560), (356, 596), (404, 612), (352, 640),
            (398, 668), (330, 690), (210, 690)]
    right = [(828, 612), (632, 560), (668, 596), (620, 612), (672, 640),
             (626, 668), (694, 690), (814, 690)]
    for half in (left, right):
        polygon(half, INK)
        shrunk = [(512 + (x - 512) * 0.96, 628 + (y - 628) * 0.88) for x, y in half]
        polygon(shrunk, (74, 168, 156))
    capsule(210, 640, 330, 628, 5, SOFA_DARK)       # piping
    capsule(814, 640, 694, 628, 5, SOFA_DARK)

    # Stuffing explosion behind and around the dog
    for cx, cy, r in [(512, 470, 150), (356, 540, 104), (668, 540, 104),
                      (262, 452, 72), (762, 452, 72), (512, 356, 92),
                      (402, 392, 76), (622, 392, 76)]:
        blob(cx, cy, r, rng)
    # Fluff drifts: arms, floor, rug, mid-air
    for cx, cy, r in [(146, 452, 40), (878, 452, 40), (240, 800, 46),
                      (790, 806, 52), (512, 826, 58), (128, 742, 36),
                      (906, 736, 38), (330, 846, 34), (700, 850, 36),
                      (196, 300, 26), (838, 268, 30), (712, 190, 22),
                      (300, 196, 20), (512, 150, 24)]:
        blob(cx, cy, r, rng)

    # ---- The dog, sitting proudly in the middle of it ----
    # Tail sweeping out to the right, fluff stuck to it
    capsule(618, 700, 736, 742, 30, INK)
    capsule(618, 700, 736, 742, 23, GOLD)
    capsule(700, 730, 752, 752, 20, CREAM)
    blob(724, 726, 26, rng)
    # Haunches and body
    ellipse(512, 640, 168, 148, INK)
    ellipse(512, 640, 158, 138, GOLD)
    ellipse(404, 706, 74, 62, INK)
    ellipse(620, 706, 74, 62, INK)
    ellipse(404, 706, 64, 52, GOLD_DARK)
    ellipse(620, 706, 64, 52, GOLD_DARK)
    # Chest, puffed out
    ellipse(512, 616, 96, 122, CREAM)
    ellipse(512, 596, 78, 100, (253, 238, 204))
    # Front legs, planted straight and proper
    for lx in (444, 532):
        polygon([(lx, 640), (lx + 48, 640), (lx + 50, 772), (lx - 2, 772)], INK)
        polygon([(lx + 6, 644), (lx + 42, 644), (lx + 44, 766), (lx + 4, 766)], GOLD)
        ellipse(lx + 24, 776, 38, 17, INK)
        ellipse(lx + 24, 774, 33, 13, CREAM)
        capsule(lx + 12, 766, lx + 12, 782, 2.5, INK)   # toes
        capsule(lx + 36, 766, lx + 36, 782, 2.5, INK)
    # Head, chin up
    for ex, flip in ((404, 1), (620, -1)):          # floppy ears
        ear = [(ex, 292), (ex + 30 * flip, 318), (ex + 6 * flip, 486),
               (ex - 52 * flip, 502), (ex - 78 * flip, 408),
               (ex - 58 * flip, 316)]
        polygon(ear, INK)
        inner = [(ex - 4 * flip, 314), (ex + 16 * flip, 334),
                 (ex - 4 * flip, 466), (ex - 44 * flip, 480),
                 (ex - 62 * flip, 404), (ex - 46 * flip, 330)]
        polygon(inner, GOLD_DARK)
        capsule(ex - 30 * flip, 348, ex - 34 * flip, 448, 5, (222, 152, 58))
    ellipse(512, 384, 132, 122, INK)
    ellipse(512, 384, 122, 112, GOLD)
    ellipse(512, 330, 96, 66, (240, 182, 92))       # forehead light
    # Muzzle
    ellipse(512, 452, 74, 54, INK)
    ellipse(512, 450, 67, 48, CREAM)
    ellipse(512, 424, 30, 21, NOSE)
    ellipse(501, 416, 10, 6, (140, 110, 100))       # nose shine
    capsule(512, 444, 512, 462, 3.5, INK)
    # The smirk: one corner lifted, the other flat
    capsule(512, 462, 470, 474, 4, INK)
    capsule(512, 462, 548, 458, 4, INK)
    capsule(548, 458, 560, 446, 4, INK)
    # A strand of stuffing hanging from the mouth corner: Exhibit A
    blob(566, 486, 20, rng)
    capsule(556, 452, 564, 472, 3, FLUFF)
    # Eyes glancing hard to the left, brows raised in innocence
    for ex in (452, 572):
        ellipse(ex, 368, 27, 30, INK)
        ellipse(ex, 368, 22, 25, (255, 255, 255))
        circle(ex - 14, 366, 12, INK)               # pupil, looking away
        circle(ex - 18, 360, 4, (255, 255, 255))
        # Half-lowered lid: unshakeable calm
        ellipse(ex, 344, 26, 14, GOLD)
        capsule(ex - 24, 356, ex + 24, 352, 4, INK)
        capsule(ex - 30, 318, ex + 28, 314, 7, GOLD_DARK)   # raised brow
    # Blush of pure innocence
    ellipse(416, 440, 24, 13, PINK)
    ellipse(608, 440, 24, 13, PINK)
    # One tuft of fluff on top of the head. He has no idea how it got there.
    blob(540, 262, 34, rng)
    blob(478, 278, 22, rng)
    # Foreground fluff at his feet, like a throne
    for cx, cy, r in [(356, 772, 44), (668, 772, 44), (512, 800, 40)]:
        blob(cx, cy, r, rng)

    # Caption band
    rect(0, 880, 1024, 1024, (250, 244, 228))
    rect(0, 880, 1024, 886, INK)
    caption("I HAVE NEVER SEEN", 902, 6)
    caption("THIS SOFA BEFORE.", 958, 6)


def write_png(path):
    # Box-downsample 2x -> 1024x1024
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        base = y * 1024 * 3
        for x in range(1024):
            i0, i1 = r0 + 6 * x, r1 + 6 * x
            j = base + 3 * x
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) // 4
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) // 4
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) // 4
    raw = b"".join(b"\x00" + bytes(out[y * 3072:(y + 1) * 3072])
                   for y in range(1024))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main() -> None:
    os.makedirs("/output", exist_ok=True)
    draw()
    write_png("/output/entry.png")


if __name__ == "__main__":
    main()
