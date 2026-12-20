import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)


def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def blend_px(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i] = int(px[i] * (1 - a) + c[0] * a)
        px[i + 1] = int(px[i + 1] * (1 - a) + c[1] * a)
        px[i + 2] = int(px[i + 2] * (1 - a) + c[2] * a)


def rect(x0, y0, x1, y1, c):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            set_px(x, y, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if not 0 <= y < H:
            continue
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1 - t * t)
        for x in range(int(cx - half), int(cx + half) + 1):
            set_px(x, y, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        if not 0 <= y < H:
            continue
        xs = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            for x in range(int(xs[i]), int(xs[i + 1]) + 1):
                set_px(x, y, c)


def line(x1, y1, x2, y2, w, c):
    steps = max(int(abs(x2 - x1)), int(abs(y2 - y1)), 1)
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c)


def arc(cx, cy, r, a0, a1, w, c):
    steps = 60
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


# ---- sky ----
for y in range(H):
    t = y / H
    c = (int(14 + 26 * t), int(24 + 34 * t), int(58 + 52 * t))
    for x in range(W):
        set_px(x, y, c)

seed = 42
for _ in range(200):
    seed = (seed * 1103515245 + 12345) % (2 ** 31)
    sx = seed % W
    seed = (seed * 1103515245 + 12345) % (2 ** 31)
    sy = seed % 520
    circle(sx, sy, 1 + (seed % 3 == 0), (235, 240, 255))

# moon with soft halo
for r in range(104, 68, -9):
    ellipse(848, 132, r, r, (46, 62, 108))
circle(848, 132, 64, (246, 240, 205))
circle(824, 112, 11, (228, 218, 180))
circle(872, 156, 8, (228, 218, 180))
circle(858, 106, 6, (230, 220, 182))

# snow ground
for y in range(648, H):
    t = (y - 648) / (H - 648)
    c = (int(226 - 26 * t), int(234 - 24 * t), int(246 - 18 * t))
    for x in range(W):
        if y > 648 + 8 * math.sin(x / 140.0):
            set_px(x, y, c)
ellipse(190, 890, 240, 46, (238, 243, 252))
ellipse(800, 930, 270, 52, (238, 243, 252))

# cottage (left) with warm window
rect(0, 478, 148, 700, (92, 58, 40))
poly([(-10, 486), (74, 408), (162, 486)], (70, 40, 30))
poly([(-10, 486), (74, 408), (162, 486), (140, 486), (74, 430), (12, 486)], (238, 243, 252))
rect(30, 546, 104, 630, (255, 196, 92))
rect(63, 546, 70, 630, (120, 80, 40))
rect(30, 584, 104, 590, (120, 80, 40))
circle(120, 526, 15, (44, 120, 60))
circle(120, 526, 8, (92, 58, 40))
circle(120, 513, 4, (214, 48, 49))
circle(109, 537, 4, (214, 48, 49))
circle(131, 537, 4, (214, 48, 49))
for r in range(140, 40, -10):
    ellipse(160, 760, r, r // 3, (244, 224, 170))

# big Christmas tree (left-center) with lights and star
tree = (26, 96, 58)
tree_dark = (18, 72, 44)
rect(252, 640, 272, 692, (70, 46, 28))
poly([(262, 300), (340, 520), (184, 520)], tree_dark)
poly([(262, 380), (356, 610), (168, 610)], tree)
poly([(262, 470), (372, 690), (152, 690)], tree_dark)
bulb_cols = [(255, 90, 90), (255, 205, 80), (110, 220, 130), (120, 180, 255), (255, 140, 200)]
seed = 99
for _ in range(46):
    seed = (seed * 1103515245 + 12345) % (2 ** 31)
    ty = 330 + seed % 340
    half = (ty - 300) * 0.34
    seed = (seed * 1103515245 + 12345) % (2 ** 31)
    tx = int(262 + (seed % 200 - 100) / 100 * half)
    circle(tx, ty, 6, bulb_cols[seed % len(bulb_cols)])
    circle(tx - 2, ty - 2, 2, (255, 255, 255))
# star
poly([(262, 252), (272, 282), (304, 282), (278, 300), (288, 330), (262, 312),
      (236, 330), (246, 300), (220, 282), (252, 282)], (255, 214, 84))

# ---- sleigh (right, raised so it reads fully behind the reindeer) ----
sleigh_red = (172, 32, 38)
sleigh_dark = (120, 20, 26)
gold = (238, 186, 74)
line(618, 742, 948, 742, 10, gold)
line(948, 742, 978, 712, 10, gold)
line(656, 742, 666, 704, 9, gold)
line(906, 742, 894, 704, 9, gold)
poly([(640, 640), (922, 640), (896, 708), (666, 708)], sleigh_red)
poly([(640, 640), (922, 640), (914, 662), (648, 662)], sleigh_dark)
rect(632, 626, 930, 644, gold)
arc(922, 614, 28, -1.4, 1.6, 12, gold)
# gifts piled high
ellipse(706, 606, 50, 38, (66, 122, 74))
rect(748, 560, 820, 630, (52, 96, 160))
rect(780, 560, 788, 630, gold)
rect(748, 590, 820, 598, gold)
rect(828, 578, 890, 630, (150, 52, 120))
rect(855, 578, 863, 630, gold)
ellipse(782, 588, 28, 20, (196, 60, 60))
circle(690, 584, 14, (196, 60, 60))
for i in range(10):
    bx = 656 + i * 29
    by = 634 + (9 if i % 2 else 0)
    circle(bx, by, 7, bulb_cols[i % len(bulb_cols)])
    circle(bx - 2, by - 2, 2, (255, 255, 255))

# ---- reindeer sprawled asleep (center, big) ----
fur = (150, 102, 62)
fur_dark = (118, 78, 44)
fur_light = (196, 152, 104)
cream = (240, 222, 192)
hoof = (56, 40, 30)
ellipse(420, 852, 310, 44, (196, 210, 232))   # shadow
ellipse(190, 742, 28, 20, cream)             # tail
ellipse(410, 756, 225, 110, fur)             # body on its side
ellipse(422, 798, 190, 64, fur_light)        # belly
for sx, sy, sr in [(320, 716, 16), (384, 690, 12), (292, 758, 12), (466, 706, 10)]:
    ellipse(sx, sy, sr, sr * 2 // 3, fur_dark)
# legs kicked out
line(548, 806, 652, 856, 36, fur)
rect(646, 838, 684, 866, hoof)
line(506, 826, 592, 882, 34, fur_dark)
rect(586, 866, 622, 892, hoof)
line(296, 826, 246, 876, 36, fur)
rect(218, 860, 254, 886, hoof)
line(356, 840, 326, 894, 32, fur_dark)
rect(300, 880, 336, 904, hoof)
# neck + head resting low on the snow, clear of the sleigh
ellipse(606, 736, 80, 62, fur)
ellipse(688, 800, 92, 58, fur)
ellipse(736, 828, 48, 30, fur_light)          # muzzle
circle(778, 818, 16, (214, 48, 49))           # red nose
circle(772, 812, 5, (255, 150, 150))
ellipse(728, 856, 21, 10, (232, 120, 140))    # tongue out
arc(694, 786, 18, 0.15 * math.pi, 0.85 * math.pi, 6, (40, 26, 18))  # closed eye
line(680, 794, 672, 802, 4, (40, 26, 18))
line(708, 794, 716, 802, 4, (40, 26, 18))
ellipse(640, 724, 32, 15, fur_dark)           # flopped ear
ellipse(640, 724, 19, 8, (232, 160, 150))
# antlers, thick and drooping
antler = (96, 66, 40)
line(660, 716, 606, 624, 14, antler)
line(632, 660, 584, 632, 10, antler)
line(622, 640, 592, 596, 9, antler)
line(606, 624, 622, 582, 9, antler)
line(696, 714, 682, 616, 14, antler)
line(688, 656, 640, 636, 10, antler)
line(686, 636, 696, 590, 9, antler)
line(682, 616, 720, 590, 9, antler)
# Santa hat slipped over the far antler tip
poly([(600, 590), (540, 552), (566, 606)], (214, 48, 49))
rect(562, 584, 618, 602, (255, 255, 255))
circle(538, 550, 12, (255, 255, 255))

# harness half on: chest strap buckled with bells; loose strap trails to the sleigh
strap = (140, 34, 40)
line(548, 680, 576, 814, 21, strap)
rect(554, 730, 584, 758, gold)
rect(562, 738, 576, 750, strap)
for bx, by in [(544, 714), (562, 786), (580, 704)]:
    circle(bx, by, 11, gold)
    circle(bx - 3, by - 3, 3, (255, 240, 190))
arc(606, 722, 58, 0.5, 4.4, 15, strap)        # collar half-on, tilted
circle(558, 764, 10, gold)
line(584, 818, 676, 876, 16, strap)           # dangling strap on the snow, under the head
line(676, 876, 796, 864, 16, strap)
rect(790, 848, 820, 876, gold)                # open buckle
rect(798, 856, 812, 868, (226, 234, 246))
line(622, 812, 668, 756, 10, strap)           # slack trace toward sleigh runner

# snooze bubbles rising from the nose (shapes, no letters)
for bx, by, br in [(816, 776, 12), (848, 730, 17), (886, 676, 23), (928, 614, 30)]:
    for yy in range(by - br, by + br + 1):
        for xx in range(bx - br, bx + br + 1):
            if br - 3 <= math.hypot(xx - bx, yy - by) <= br:
                blend_px(xx, yy, (220, 236, 255), 0.85)

# Santa's impatient tapping boot at the right edge
rect(986, 600, 1024, 748, (214, 48, 49))
rect(982, 736, 1024, 764, (255, 255, 255))
poly([(984, 764), (1024, 764), (1024, 808), (944, 808), (944, 784), (984, 784)], (40, 28, 24))
rect(944, 800, 1024, 812, (20, 14, 12))
for i, yy in enumerate([776, 794, 812]):
    line(898 - i * 6, yy, 932 - i * 6, yy - 8, 5, (255, 255, 255))

# falling snow
seed = 7
for _ in range(240):
    seed = (seed * 1103515245 + 12345) % (2 ** 31)
    sx = seed % W
    seed = (seed * 1103515245 + 12345) % (2 ** 31)
    sy = seed % H
    circle(sx, sy, 2 + (seed % 3 == 0) * 2, (255, 255, 255))

# ---- write PNG ----
raw = b""
stride = W * 3
for y in range(H):
    raw += b"\x00" + bytes(px[y * stride:(y + 1) * stride])


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


png = b"\x89PNG\r\n\x1a\n"
png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
png += chunk(b"IDAT", zlib.compress(raw, 9))
png += chunk(b"IEND", b"")

os.makedirs("/output", exist_ok=True)
with open("/output/entry.png", "wb") as f:
    f.write(png)
