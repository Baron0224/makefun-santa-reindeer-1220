# Santa's reindeer, out cold while the alarm clock screams in its ear.
# Pure-stdlib procedural drawing, supersampled 2x, deterministic.
import math
import os
import struct
import zlib

S = 2                 # supersample factor
W = H = 1024
CW, CH = W * S, H * S
buf = bytearray(CW * CH * 3)


def put(x, y, c):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        buf[i:i + 3] = bytes(c)


def mix(x, y, c, a):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        buf[i] = int(buf[i] * (1 - a) + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def span(y, x0, x1, c):
    y = int(y)
    if not 0 <= y < CH:
        return
    x0 = max(0, int(x0))
    x1 = min(CW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    row = bytes(c) * (x1 - x0 + 1)
    buf[i:i + len(row)] = row


def rect(x0, y0, x1, y1, c, outline=None, ow=4):
    if outline is not None:
        rect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, outline)
    for y in range(int(y0 * S), int(y1 * S) + 1):
        span(y, x0 * S, x1 * S, c)


def ellipse(cx, cy, rx, ry, c, outline=None, ow=5):
    if outline is not None:
        ellipse(cx, cy, rx + ow, ry + ow, outline)
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1 - t * t)
        span(y, cx - half, cx + half, c)


def disc(cx, cy, r, c, outline=None, ow=5):
    ellipse(cx, cy, r, r, c, outline, ow)


def poly(points, c, outline=None, ow=5):
    if outline is not None:
        gx = sum(p[0] for p in points) / len(points)
        gy = sum(p[1] for p in points) / len(points)
        grown = []
        for px, py in points:
            dx, dy = px - gx, py - gy
            d = math.hypot(dx, dy) or 1
            grown.append((px + dx / d * ow, py + dy / d * ow))
        poly(grown, outline)
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], c)


def stroke(x1, y1, x2, y2, w, c):
    steps = max(int(math.hypot(x2 - x1, y2 - y1) * S), 1)
    for i in range(steps + 1):
        t = i / steps
        disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c)


def curve(points, w, c):
    for i in range(len(points) - 1):
        stroke(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1], w, c)


def arc(cx, cy, r, a0, a1, w, c):
    steps = 48
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev is not None:
            stroke(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


def ring(cx, cy, r, w, c, alpha=0.9):
    for y in range(int((cy - r) * S), int((cy + r) * S) + 1):
        for x in range(int((cx - r) * S), int((cx + r) * S) + 1):
            d = math.hypot(x / S - cx, y / S - cy)
            if r - w <= d <= r:
                mix(x, y, c, alpha)


class Lcg:
    def __init__(self, seed):
        self.s = seed

    def next(self, mod):
        self.s = (self.s * 1103515245 + 12345) % (2 ** 31)
        return self.s % mod


# palette
INK = (52, 34, 24)
FUR = (158, 106, 62)
FUR_D = (122, 80, 44)
FUR_L = (204, 158, 108)
CREAM = (244, 226, 196)
HOOF = (52, 36, 28)
RED = (190, 40, 44)
RED_D = (140, 26, 32)
GOLD = (240, 188, 76)
GOLD_D = (196, 146, 44)
WHITE = (252, 252, 250)
SKIN = (250, 206, 172)
ANTLER = (104, 72, 42)
SNOW_HI = (240, 245, 252)

# ---------- sky ----------
for y in range(CH):
    t = y / CH
    c = (int(10 + 30 * t), int(18 + 42 * t), int(50 + 58 * t))
    span(y, 0, CW - 1, c)

rng = Lcg(1234)
for _ in range(150):
    sx, sy = rng.next(W), rng.next(560)
    disc(sx, sy, 1.6 if rng.next(4) else 2.6, (232, 238, 255))

# moon with halo
for r in range(124, 70, -6):
    for y in range(int((150 - r) * S), int((150 + r) * S) + 1):
        for x in range(int((150 - r) * S), int((150 + r) * S) + 1):
            if math.hypot(x / S - 150, y / S - 150) <= r:
                mix(x, y, (240, 236, 200), 0.035)
disc(150, 150, 68, (248, 242, 210))
disc(128, 132, 11, (230, 222, 184))
disc(172, 168, 8, (230, 222, 184))
disc(160, 120, 6, (232, 224, 188))

# ---------- snow ground ----------
for x in range(CW):
    edge = 660 + 12 * math.sin(x / S / 130.0) + 5 * math.sin(x / S / 47.0)
    for y in range(int(edge * S), CH):
        t = (y / S - 660) / (H - 660)
        put(x, y, (int(234 - 24 * t), int(240 - 22 * t), int(250 - 16 * t)))
ellipse(180, 920, 260, 48, SNOW_HI)
ellipse(830, 950, 280, 54, SNOW_HI)

# warm glow pool under the lantern side
for r in range(360, 60, -30):
    for y in range(int((845 - r * 0.22) * S), int((845 + r * 0.22) * S) + 1):
        for x in range(int((600 - r) * S), int((600 + r) * S) + 1):
            dx = (x / S - 600) / r
            dy = (y / S - 845) / (r * 0.22)
            if dx * dx + dy * dy <= 1:
                mix(x, y, (252, 228, 172), 0.05)

# soft shadows
ellipse(420, 856, 300, 40, (198, 212, 234))
ellipse(840, 856, 200, 34, (198, 212, 234))

# ---------- sleigh (right, big and clear behind Santa) ----------
stroke(700, 700, 996, 700, 12, GOLD_D)
arc(996, 674, 26, -1.5, 1.2, 12, GOLD_D)
stroke(740, 700, 752, 648, 10, GOLD_D)
stroke(952, 700, 940, 648, 10, GOLD_D)
poly([(724, 578), (1000, 578), (968, 652), (752, 652)], RED_D, INK, 4)
poly([(724, 578), (1000, 578), (992, 604), (732, 604)], (110, 20, 26))
rect(716, 562, 1008, 580, GOLD)
arc(1000, 548, 28, -1.3, 1.5, 13, GOLD)
# gift pile, tall above the sleigh body
rect(812, 488, 886, 564, (54, 100, 164), INK, 3)
rect(844, 488, 853, 564, GOLD)
rect(812, 520, 886, 529, GOLD)
rect(892, 508, 954, 564, (152, 54, 122), INK, 3)
rect(919, 508, 927, 564, GOLD)
ellipse(772, 540, 42, 32, (68, 126, 76), INK, 3)
disc(772, 520, 12, RED)
ellipse(940, 522, 28, 22, (66, 122, 74), INK, 3)
rect(830, 452, 872, 490, (196, 60, 60), INK, 3)
rect(847, 452, 855, 490, GOLD)
# lantern on a post at the sleigh's back corner
stroke(992, 578, 992, 486, 7, GOLD_D)
stroke(992, 486, 968, 486, 7, GOLD_D)
rect(944, 486, 990, 544, GOLD_D)
rect(952, 496, 982, 534, (255, 214, 120))
disc(967, 515, 10, (255, 240, 190))
for r in (54, 42):
    for y in range(int((515 - r) * S), int((515 + r) * S) + 1):
        for x in range(int((967 - r) * S), int((967 + r) * S) + 1):
            if math.hypot(x / S - 967, y / S - 515) <= r:
                mix(x, y, (255, 216, 130), 0.10)

# ---------- reindeer (center-left, asleep standing) ----------
# far legs (darker, behind body)
stroke(300, 730, 282, 812, 34, FUR_D)
rect(264, 806, 300, 832, HOOF)
stroke(520, 736, 540, 814, 34, FUR_D)
rect(522, 808, 558, 834, HOOF)
# body
ellipse(412, 648, 232, 122, FUR, INK, 5)
ellipse(424, 692, 192, 66, FUR_L)
for sx, sy, sr in [(330, 612, 15), (398, 588, 11), (300, 656, 11), (472, 606, 9)]:
    ellipse(sx, sy, sr, sr * 2 // 3, FUR_D)
ellipse(196, 632, 26, 18, CREAM, INK, 3)  # tail
# near legs: front knee buckled
stroke(548, 724, 576, 780, 36, FUR)
stroke(576, 780, 560, 828, 32, FUR)
rect(542, 822, 580, 848, HOOF)
stroke(352, 740, 338, 828, 36, FUR)
rect(320, 822, 358, 848, HOOF)
# neck drooping down-forward
stroke(556, 606, 626, 540, 92, FUR)
# head, low and heavy
ellipse(656, 516, 84, 60, FUR, INK, 5)
ellipse(712, 544, 46, 30, FUR_L)
disc(752, 534, 16, (216, 48, 50), INK, 3)
disc(746, 528, 5, (255, 160, 160))
ellipse(706, 578, 20, 10, (234, 122, 142), INK, 2)  # tongue out
# closed eye + lashes, droopy brow
arc(652, 506, 17, 0.15 * math.pi, 0.85 * math.pi, 6, INK)
stroke(640, 514, 632, 522, 4, INK)
stroke(666, 514, 674, 522, 4, INK)
arc(652, 492, 20, 1.15 * math.pi, 1.85 * math.pi, 5, FUR_D)
# flopped ear (the one under the alarm clock)
ellipse(604, 494, 34, 15, FUR_D, INK, 3)
ellipse(604, 494, 20, 8, (234, 162, 152))
# antlers, drooping
stroke(632, 470, 584, 388, 14, ANTLER)
stroke(608, 424, 560, 398, 10, ANTLER)
stroke(598, 406, 572, 364, 9, ANTLER)
stroke(584, 388, 598, 348, 9, ANTLER)
stroke(672, 466, 664, 382, 14, ANTLER)
stroke(668, 420, 622, 400, 10, ANTLER)
stroke(666, 400, 678, 358, 9, ANTLER)
stroke(664, 382, 702, 354, 9, ANTLER)
# holly sprig on the far antler
disc(560, 394, 9, (44, 120, 60))
disc(548, 404, 8, (44, 120, 60))
disc(556, 398, 5, (216, 48, 50))

# ---------- harness, half on ----------
strap = RED_D
# collar band around the neck base, tilted
arc(566, 596, 66, 0.4, 4.6, 20, strap)
# chest strap buckled
stroke(536, 560, 556, 706, 22, strap)
rect(534, 624, 566, 654, GOLD)
rect(543, 633, 557, 645, strap)
for bx, by in [(528, 592), (544, 678), (556, 580)]:
    disc(bx, by, 11, GOLD, GOLD_D, 2)
    disc(bx - 3, by - 3, 3, (255, 242, 196))
# one trace connected, sagging slack to the sleigh front
curve([(556, 700), (632, 752), (712, 716), (748, 664)], 13, strap)
# the other strap dangling loose to the snow, buckle open
curve([(522, 646), (486, 736), (472, 812)], 15, strap)
rect(452, 806, 486, 834, GOLD)
rect(461, 814, 477, 826, (232, 240, 250))
disc(500, 700, 10, GOLD, GOLD_D, 2)

# snooze bubbles drifting up from the nose
ring(778, 462, 12, 3, (224, 238, 255))
ring(800, 408, 17, 3.5, (224, 238, 255))
ring(830, 346, 23, 4, (224, 238, 255))

# ---------- Santa (right, leaning in with the alarm clock) ----------
# tapping boot, clearly lifted off the snow
rect(880, 742, 912, 788, RED_D)
poly([(876, 788), (918, 788), (918, 812), (858, 812), (858, 800), (876, 800)], (38, 26, 22))
arc(884, 838, 22, 3.3, 5.9, 5, (150, 170, 205))
arc(884, 838, 34, 3.4, 5.8, 5, (150, 170, 205))
# standing leg + boot
rect(806, 742, 840, 822, RED_D)
poly([(802, 822), (846, 822), (846, 848), (782, 848), (782, 834), (802, 834)], (38, 26, 22))
# coat body
ellipse(836, 648, 92, 116, RED, INK, 5)
rect(828, 560, 846, 740, WHITE)
rect(762, 656, 912, 686, (38, 26, 22))
rect(822, 660, 854, 682, GOLD)
rect(830, 666, 846, 676, (38, 26, 22))
disc(837, 596, 7, GOLD)
disc(837, 620, 7, GOLD)
# hand-on-hip arm (right side)
stroke(902, 596, 946, 660, 30, RED)
stroke(946, 660, 900, 700, 28, RED)
disc(896, 702, 15, SKIN, INK, 3)
# head
disc(824, 486, 42, SKIN, INK, 4)
ellipse(824, 526, 40, 30, WHITE)          # beard
ellipse(824, 508, 34, 16, WHITE)          # moustache mass
disc(824, 500, 9, (240, 160, 140))        # nose
disc(806, 482, 5, INK)                    # eyes, unimpressed
disc(842, 482, 5, INK)
stroke(796, 470, 816, 476, 5, WHITE)      # flat brows
stroke(832, 476, 852, 470, 5, WHITE)
disc(796, 498, 8, (244, 170, 150))        # cheeks
disc(852, 498, 8, (244, 170, 150))
# hat
poly([(786, 462), (824, 402), (880, 448), (862, 466), (800, 470)], RED, INK, 4)
rect(784, 452, 866, 472, WHITE)
disc(884, 452, 13, WHITE, INK, 3)
# extended arm holding the clock to the reindeer's ear
stroke(776, 580, 668, 500, 30, RED)
stroke(668, 500, 606, 466, 26, RED)
disc(600, 462, 14, SKIN, INK, 3)

# ---------- the alarm clock, ringing at the ear ----------
cx, cy = 566, 438
# bells
disc(cx - 26, cy - 30, 13, GOLD, GOLD_D, 3)
disc(cx + 26, cy - 30, 13, GOLD, GOLD_D, 3)
stroke(cx, cy - 34, cx, cy - 44, 6, GOLD_D)
disc(cx, cy, 36, GOLD, GOLD_D, 4)
disc(cx, cy, 29, (252, 246, 226))
for k in range(12):
    a = k * math.pi / 6
    stroke(cx + 23 * math.cos(a), cy + 23 * math.sin(a),
           cx + 27 * math.cos(a), cy + 27 * math.sin(a), 3, INK)
stroke(cx, cy, cx, cy - 20, 5, INK)                    # minute hand up
stroke(cx, cy, cx + 13, cy + 10, 5, INK)               # hour hand
disc(cx, cy, 4, RED)
stroke(cx - 18, cy + 32, cx - 24, cy + 44, 6, GOLD_D)   # feet
stroke(cx + 18, cy + 32, cx + 24, cy + 44, 6, GOLD_D)
# ringing arcs both sides
for r in (52, 68, 84):
    arc(cx, cy, r, 2.5, 3.8, 6, (255, 230, 160))
    arc(cx, cy, r, -0.65, 0.65, 6, (255, 230, 160))

# ---------- snowfall ----------
rng2 = Lcg(77)
for _ in range(220):
    sx, sy = rng2.next(W), rng2.next(H)
    disc(sx, sy, 2 if rng2.next(3) else 3.2, WHITE)

# ---------- downsample 2x and write PNG ----------
out = bytearray(W * H * 3)
for y in range(H):
    for x in range(W):
        i0 = ((2 * y) * CW + 2 * x) * 3
        i1 = ((2 * y) * CW + 2 * x + 1) * 3
        i2 = (((2 * y + 1)) * CW + 2 * x) * 3
        i3 = (((2 * y + 1)) * CW + 2 * x + 1) * 3
        o = (y * W + x) * 3
        for k in range(3):
            out[o + k] = (buf[i0 + k] + buf[i1 + k] + buf[i2 + k] + buf[i3 + k]) // 4

raw = b""
stride = W * 3
for y in range(H):
    raw += b"\x00" + bytes(out[y * stride:(y + 1) * stride])


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


png = b"\x89PNG\r\n\x1a\n"
png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
png += chunk(b"IDAT", zlib.compress(raw, 9))
png += chunk(b"IEND", b"")

if os.path.isdir("/output"):
    target = "/output/entry.png"
else:
    target = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
with open(target, "wb") as f:
    f.write(png)
print("wrote", target, len(png), "bytes")
