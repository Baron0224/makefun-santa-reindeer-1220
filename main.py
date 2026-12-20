# Santa pulls the sleigh himself: the reindeer is asleep in it, under a blanket.
# Role reversal is the whole joke — no alarm, no harness-half-on, no watch-checking.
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


class Lcg:
    def __init__(self, seed):
        self.s = seed

    def next(self, mod):
        self.s = (self.s * 1103515245 + 12345) % (2 ** 31)
        return self.s % mod


# palette
INK = (46, 30, 22)
SKY_TOP = (16, 28, 66)
SKY_MID = (30, 52, 104)
SKY_LOW = (64, 92, 142)
SNOW = (238, 244, 252)
SNOW_SH = (198, 214, 238)
RED = (196, 38, 42)
RED_D = (148, 26, 32)
WHITE = (255, 255, 255)
SKIN = (246, 196, 158)
BROWN = (146, 96, 58)
BROWN_D = (104, 64, 36)
TAN = (196, 148, 98)
GOLD = (238, 178, 56)
GOLD_D = (186, 130, 30)
GREEN = (44, 120, 72)
GREEN_D = (30, 88, 52)
CREAM = (252, 246, 226)
LEATHER = (110, 66, 34)

# ---------- sky ----------
for y in range(H):
    t = y / H
    if t < 0.5:
        c = tuple(int(SKY_TOP[i] + (SKY_MID[i] - SKY_TOP[i]) * (t * 2)) for i in range(3))
    else:
        c = tuple(int(SKY_MID[i] + (SKY_LOW[i] - SKY_MID[i]) * ((t - 0.5) * 2)) for i in range(3))
    rect(0, y, W, y, c)
rng = Lcg(41)
for _ in range(140):
    disc(rng.next(W), rng.next(560), 1.6 if rng.next(3) else 2.6, WHITE)
disc(150, 140, 52, CREAM, INK, 4)
disc(132, 128, 9, SNOW_SH)
disc(168, 156, 6, SNOW_SH)

# ---------- snowfield ----------
rect(0, 790, W, H, SNOW)
ellipse(240, 806, 340, 42, SNOW)
ellipse(820, 812, 380, 46, SNOW)
ellipse(520, 830, 300, 34, SNOW_SH)
# sleigh tracks and Santa's footprints, trailing left
curve([(60, 884), (300, 876), (560, 884), (820, 878), (1010, 886)], 5, SNOW_SH)
curve([(60, 906), (300, 898), (560, 906), (820, 900), (1010, 908)], 5, SNOW_SH)
for fx, fy in ((120, 862), (196, 850), (268, 864), (330, 852)):
    ellipse(fx, fy, 17, 7, SNOW_SH)

# ---------- the sleigh (right), gifts aboard ----------
# runners
curve([(540, 800), (700, 812), (920, 806), (972, 776)], 10, GOLD_D)
curve([(560, 776), (720, 786), (910, 780)], 7, GOLD)
stroke(610, 736, 604, 792, 10, GOLD_D)
stroke(860, 736, 866, 790, 10, GOLD_D)
# body
poly([(548, 640), (930, 624), (918, 716), (884, 748), (596, 752), (552, 712)], RED, INK, 5)
poly([(548, 640), (930, 624), (924, 664), (554, 680)], RED_D)
rect(560, 700, 912, 714, GOLD)
# curled front
arc(936, 664, 34, -1.4, 1.6, 12, GOLD)
disc(936, 630, 10, GOLD, INK, 3)
# gifts behind the passenger
rect(816, 540, 892, 624, GREEN, INK, 4)
stroke(854, 540, 854, 624, 8, GOLD)
stroke(816, 582, 892, 582, 8, GOLD)
rect(872, 566, 934, 628, (70, 110, 190), INK, 4)
stroke(903, 566, 903, 628, 7, WHITE)
# lantern on the front post, lit — hung low so the passenger's head clears it
stroke(560, 700, 556, 652, 8, INK)
rect(540, 614, 574, 654, GOLD, INK, 3)
disc(557, 634, 10, (255, 236, 160))
for r in (26, 40):
    arc(557, 634, r, -0.9, 0.9, 4, (255, 230, 160))

# ---------- the passenger: reindeer asleep in the sleigh ----------
# blanket over the body, rounded where the sleeper's back rises under it
ellipse(712, 624, 118, 30, GREEN)
poly([(596, 648), (700, 606), (812, 614), (824, 664), (640, 676), (600, 670)], GREEN, INK, 4)
poly([(596, 648), (700, 606), (812, 614), (814, 632), (612, 640)], GREEN_D)
for bx in (640, 700, 760):
    disc(bx, 646, 6, GOLD)
# neck and head resting on the sleigh's front edge — short neck, head low and heavy
curve([(652, 622), (624, 592), (602, 570)], 36, BROWN)
ellipse(578, 560, 46, 34, BROWN, INK, 4)
ellipse(544, 576, 26, 17, TAN)                       # muzzle
disc(522, 572, 10, RED, INK, 3)                      # the famous nose, off duty
arc(570, 552, 11, 0.25, 2.85, 5, INK)                # closed eye, curved down
ellipse(604, 532, 12, 20, BROWN_D, INK, 3)           # ear, flopped
# antlers, still up while everything else is down
curve([(588, 528), (580, 486), (564, 456)], 8, TAN)
curve([(580, 488), (552, 474)], 6, TAN)
curve([(608, 530), (614, 490), (632, 462)], 8, TAN)
curve([(614, 492), (640, 480)], 6, TAN)
# one hoof dangling over the edge, limp
curve([(636, 656), (618, 692), (612, 716)], 16, BROWN)
disc(612, 722, 11, INK)
# snooze bubbles rising from the muzzle, drifting up and away from Santa's hat
for bx, by, br in ((516, 528, 7), (500, 494, 10), (478, 456, 14), (452, 412, 19)):
    disc(bx, by, br, (210, 230, 255), (140, 175, 220), 3)

# ---------- Santa, in harness, doing the pulling ----------
# straps first, from his shoulders to the sleigh front
curve([(398, 560), (470, 600), (548, 642)], 9, LEATHER)
curve([(402, 596), (478, 632), (550, 668)], 9, LEATHER)
disc(474, 614, 7, GOLD, INK, 2)
# legs mid-stride
stroke(330, 690, 292, 762, 30, RED_D)
stroke(292, 762, 268, 826, 24, INK)
stroke(356, 692, 392, 756, 30, RED_D)
stroke(392, 756, 404, 822, 24, INK)
# body leaning into the pull
poly([(300, 560), (398, 528), (430, 610), (410, 706), (312, 706), (288, 618)], RED, INK, 5)
rect(296, 648, 420, 680, INK)
rect(344, 650, 378, 678, GOLD, INK, 3)
stroke(300, 706, 414, 706, 12, WHITE)
# arms hauling the straps
curve([(398, 566), (452, 592), (492, 620)], 24, RED)
disc(496, 622, 13, SKIN, INK, 3)
curve([(392, 600), (440, 628), (476, 652)], 22, RED_D)
disc(480, 654, 12, SKIN, INK, 3)
# head: beard streaming back with the effort
disc(352, 492, 42, SKIN, INK, 4)
poly([(318, 516), (386, 516), (374, 584), (352, 606), (330, 584)], WHITE, INK, 3)
disc(366, 486, 5, INK)                                # eye, squinting forward
arc(378, 504, 9, 0.4, 2.4, 4, INK)                    # mouth set in a grimace
disc(352, 500, 8, (238, 160, 140))                    # nose
# hat, pompom flying behind — brim sits above the eyes so the squint shows
poly([(314, 456), (392, 450), (404, 474), (310, 480)], RED, INK, 4)
rect(308, 472, 404, 488, WHITE)
curve([(386, 454), (420, 430), (446, 436)], 16, RED)
disc(452, 438, 13, WHITE, INK, 3)
# effort: sweat drops and breath puffs
for sx, sy in ((416, 470), (438, 492), (428, 518)):
    disc(sx, sy, 6, (170, 215, 255), (120, 170, 220), 2)
disc(404, 528, 9, (226, 238, 252))
disc(424, 540, 6, (226, 238, 252))

# ---------- snowfall ----------
rng2 = Lcg(97)
for _ in range(200):
    disc(rng2.next(W), rng2.next(H), 2 if rng2.next(3) else 3.2, WHITE)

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
