#!/usr/bin/env python3
"""One World, One Day - 27 November 2026.

Draws, with the Python standard library only, a single 1024x1024 image that
sums up Friday 27 November 2026 as one connected story: one big globe in a
north-polar view, one red thread that runs through six numbered story nodes
in order, short tags beside each node, and one flowing narrative block that
tells the six stories as a single sentence.

The six stories (verified against Reuters, AP, CNN, FT, Bloomberg, CBC and
the 10things.news briefing of 27 Nov 2026, published 06:01 UTC):
  1. WELLINGTON - New Zealand's ruling coalition wins 65 of 130 seats in the
     final count, one short of a majority; the centrist Opportunity Party
     (7 seats) becomes kingmaker.
  2. PYONGYANG - North Korea temporarily suspends military aid to Russia
     (ballistic missiles, artillery ammunition) after a diplomatic rift.
  3. KUWAIT - An Iran-blamed drone strike on a Kuwaiti military site kills
     two Italian technicians; Tehran denies responsibility.
  4. CONGO - Ebola passes 12,000 confirmed cases (12,021 cases, 5,904
     deaths), the fastest-growing outbreak on record; fighting disrupts aid.
  5. WASHINGTON - US trading partners reject Washington's justification for
     new tariffs on 14 economies; China faces a 20% duty that could double.
  6. FRANKFURT - EU leaders pick Spain's Pablo Hernandez de Cos as the next
     ECB president, succeeding Christine Lagarde on 7 February 2027.

The program writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).
It is fully deterministic: same bytes on every run, no network, no clock,
no files read.
"""

import binascii
import math
import os
import random
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
BG_TOP = (11, 23, 48)
BG_BOT = (8, 16, 34)
GOLD = (242, 193, 78)
WHITE = (245, 247, 250)
INK = (220, 230, 245)
TAG_DIM = (168, 192, 224)
OCEAN_C = (42, 108, 176)
OCEAN_R = (14, 42, 82)
LAND = (70, 168, 122)
GRID = (88, 130, 185)
RIM = (216, 230, 247)
THREAD_GLOW = (122, 31, 43)
THREAD = (255, 71, 87)
NODE_RED = (200, 30, 46)
LEADER = (126, 156, 196)

# ---------------------------------------------------------------- canvas
BUF = bytearray(W * H * 3)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        BUF[i] = c[0]
        BUF[i + 1] = c[1]
        BUF[i + 2] = c[2]


def lerp(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


def fill_rect(x0, y0, x1, y1, c):
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(W - 1, x1)
    y1 = min(H - 1, y1)
    for y in range(y0, y1 + 1):
        base = (y * W + x0) * 3
        for x in range(x0, x1 + 1):
            BUF[base] = c[0]
            BUF[base + 1] = c[1]
            BUF[base + 2] = c[2]
            base += 3


def hline(x0, x1, y, c):
    fill_rect(x0, y, x1, y, c)


def draw_line(x0, y0, x1, y1, c):
    """Bresenham line, 1px."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        px(x0, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def disc(cx, cy, r, c):
    """Filled circle."""
    r2 = r * r
    for y in range(cy - r, cy + r + 1):
        dy = y - cy
        span = int(math.sqrt(max(0, r2 - dy * dy)))
        for x in range(cx - span, cx + span + 1):
            px(x, y, c)


def ring(cx, cy, r, c, w=2):
    for k in range(w):
        rr = r - k
        steps = max(24, int(2 * math.pi * rr))
        for i in range(steps):
            a = 2 * math.pi * i / steps
            px(int(round(cx + rr * math.cos(a))),
               int(round(cy + rr * math.sin(a))), c)


def thick_line(x0, y0, x1, y1, w, c):
    """Line drawn as stamped discs along its path."""
    steps = max(abs(x1 - x0), abs(y1 - y0), 1) + 1
    r = max(1, w // 2)
    for i in range(steps + 1):
        t = i / steps
        disc(int(round(x0 + (x1 - x0) * t)),
             int(round(y0 + (y1 - y0) * t)), r, c)


def fill_polygon(pts, c, clip=None):
    """Scanline polygon fill. clip = (cx, cy, r) disc test, optional."""
    if len(pts) < 3:
        return
    ys = [p[1] for p in pts]
    y0, y1 = max(0, min(ys)), min(H - 1, max(ys))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x_a, y_a = pts[i]
            x_b, y_b = pts[(i + 1) % n]
            if (y_a <= y < y_b) or (y_b <= y < y_a):
                t = (y - y_a) / (y_b - y_a)
                xs.append(x_a + t * (x_b - x_a))
        if len(xs) < 2:
            continue
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            xa, xb = int(math.ceil(xs[k])), int(math.floor(xs[k + 1]))
            for x in range(max(0, xa), min(W - 1, xb) + 1):
                if clip is not None:
                    dx, dy = x - clip[0], y - clip[1]
                    if dx * dx + dy * dy > clip[2] * clip[2]:
                        continue
                px(x, y, c)


# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, top to bottom.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "\u2014": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "\u00b7": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "\u2022": ("00000", "00000", "01110", "01110", "01110", "00000", "00000"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(s, x, y, scale, color, align="left"):
    w = text_width(s, scale)
    if align == "center":
        x = x - w // 2
    elif align == "right":
        x = x - w
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(cx + col * scale, y + row * scale,
                              cx + col * scale + scale - 1,
                              y + row * scale + scale - 1, color)
        cx += 6 * scale

# ------------------------------------------------------- globe projection
# North-polar azimuthal view: the North Pole is the disc centre, longitude
# is the angle around it, latitude sets the radius. Every continent shows
# on one face, which is what lets one thread visit all six stories.
GX, GY, GR = 530, 455, 200


def project(lon, lat):
    r_deg = 90.0 - lat
    r = r_deg / 90.0 * 0.95 * GR
    if r > 0.98 * GR:
        r = 0.98 * GR
    a = math.radians(lon)
    return (GX + r * math.sin(a), GY - r * math.cos(a))


# Rough continent outlines as (lon, lat) points. Stylised, not survey data.
CONTINENTS = [
    # North America
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-85, 70), (-75, 62),
     (-60, 47), (-70, 42), (-75, 35), (-80, 26), (-85, 20), (-90, 15),
     (-95, 18), (-105, 20), (-115, 28), (-125, 40), (-125, 49), (-140, 60),
     (-155, 58), (-168, 66)],
    # Greenland
    [(-45, 60), (-30, 68), (-20, 70), (-30, 76), (-55, 76), (-60, 70),
     (-45, 60)],
    # South America
    [(-80, 8), (-75, 0), (-80, -5), (-75, -15), (-70, -20), (-60, -25),
     (-55, -35), (-65, -45), (-70, -52), (-65, -40), (-55, -30), (-45, -22),
     (-40, -10), (-35, -5), (-45, 0), (-55, 5), (-65, 8), (-75, 10),
     (-80, 8)],
    # Africa
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (30, 31), (35, 28),
     (40, 15), (43, 11), (48, 10), (51, 12), (45, 0), (40, -10), (35, -20),
     (32, -28), (26, -34), (20, -35), (15, -27), (12, -18), (10, -5),
     (12, 4), (8, 4), (-5, 5), (-13, 8), (-17, 15)],
    # Eurasia
    [(-10, 36), (-5, 43), (0, 48), (5, 55), (10, 58), (18, 56), (20, 60),
     (25, 65), (30, 70), (40, 68), (50, 69), (60, 70), (70, 72), (80, 73),
     (90, 75), (100, 76), (110, 74), (120, 72), (130, 71), (140, 72),
     (150, 70), (160, 66), (170, 66), (178, 65), (170, 60), (160, 55),
     (150, 59), (140, 55), (135, 45), (130, 42), (127, 40), (122, 38),
     (120, 32), (118, 25), (110, 20), (105, 10), (100, 8), (98, 15),
     (95, 16), (90, 22), (85, 20), (80, 15), (77, 8), (75, 15), (72, 20),
     (70, 22), (66, 25), (60, 25), (55, 26), (50, 29), (48, 30), (44, 29),
     (40, 31), (35, 36), (30, 36), (25, 38), (20, 40), (15, 44), (10, 44),
     (5, 43), (0, 40), (-5, 36), (-9, 38), (-10, 36)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (120, -34), (125, -33), (130, -32),
     (135, -35), (140, -38), (145, -38), (150, -37), (153, -27), (150, -22),
     (146, -19), (142, -11), (137, -12), (135, -15), (132, -12), (130, -13),
     (126, -14), (122, -17), (118, -20), (113, -22)],
    # New Zealand
    [(167, -45), (170, -42), (174, -39), (177, -38), (175, -41), (172, -43),
     (168, -46), (167, -45)],
    # United Kingdom
    [(-5, 50), (-2, 53), (-4, 58), (-6, 55), (-5, 50)],
    # Japan
    [(130, 31), (133, 34), (137, 35), (140, 38), (141, 41), (143, 43),
     (145, 44), (141, 45), (139, 40), (136, 36), (132, 33), (130, 31)],
]

# The six stories, in thread order: (lon, lat, place, tag line)
STORIES = [
    (174.8, -41.3, "WELLINGTON", "HUNG PARLIAMENT"),
    (125.8, 39.0, "PYONGYANG", "MISSILE AID HALTED"),
    (47.5, 29.4, "KUWAIT", "DRONE STRIKE KILLS 2"),
    (15.3, -2.9, "CONGO", "EBOLA PASSES 12,000"),
    (-77.0, 38.9, "WASHINGTON", "TARIFFS REJECTED"),
    (8.7, 50.1, "FRANKFURT", "DE COS TO LEAD ECB"),
]

# Tag anchors: (tag x, tag headline y) per story index. Right column for
# stories 1-4, left column for 5-6.
TAG_POS = [(748, 620), (748, 480), (748, 330), (748, 200),
           (24, 420), (24, 250)]


def draw_globe():
    # Ocean: radial shading, lighter in the middle, darker at the rim.
    hx, hy = GX - 70, GY - 85
    for y in range(GY - GR, GY + GR + 1):
        for x in range(GX - GR, GX + GR + 1):
            dx, dy = x - GX, y - GY
            d2 = dx * dx + dy * dy
            if d2 > GR * GR:
                continue
            d = math.sqrt(d2) / GR
            c = lerp(OCEAN_C, OCEAN_R, d ** 1.4)
            hd = math.sqrt((x - hx) ** 2 + (y - hy) ** 2)
            if hd < 120:
                lift = int((1 - hd / 120) * 16)
                c = (min(255, c[0] + lift), min(255, c[1] + lift),
                     min(255, c[2] + lift))
            px(x, y, c)
    # Continents, clipped to the disc.
    clip = (GX, GY, GR)
    for poly in CONTINENTS:
        pts = [(int(round(p[0])), int(round(p[1])))
               for p in (project(lon, lat) for lon, lat in poly)]
        fill_polygon(pts, LAND, clip=clip)
    # Graticule: latitude circles and longitude radials.
    for lat in (60, 30, 0, -30):
        r = (90 - lat) / 90.0 * 0.95 * GR
        steps = 220
        for i in range(steps):
            a = 2 * math.pi * i / steps
            px(int(round(GX + r * math.cos(a))),
               int(round(GY + r * math.sin(a))), GRID)
    for lon in range(0, 360, 30):
        a = math.radians(lon)
        x1 = GX + 0.95 * GR * math.sin(a)
        y1 = GY - 0.95 * GR * math.cos(a)
        draw_line(GX, GY, int(round(x1)), int(round(y1)), GRID)
    ring(GX, GY, GR, RIM, 3)


def catmull_rom(points, samples=24):
    """Smooth curve through points (Catmull-Rom), as a point list."""
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(len(pts) - 3):
        p0, p1, p2, p3 = pts[i], pts[i + 1], pts[i + 2], pts[i + 3]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(points[-1])
    return out


def draw_thread(nodes):
    curve = catmull_rom(nodes)
    for i in range(len(curve) - 1):
        x0, y0 = curve[i]
        x1, y1 = curve[i + 1]
        thick_line(int(round(x0)), int(round(y0)),
                   int(round(x1)), int(round(y1)), 9, THREAD_GLOW)
    for i in range(len(curve) - 1):
        x0, y0 = curve[i]
        x1, y1 = curve[i + 1]
        thick_line(int(round(x0)), int(round(y0)),
                   int(round(x1)), int(round(y1)), 5, THREAD)


def draw_node(x, y, n):
    x, y = int(round(x)), int(round(y))
    disc(x, y, 16, WHITE)
    ring(x, y, 16, NODE_RED, 3)
    draw_text(str(n), x, y - 7, 2, NODE_RED, align="center")


def draw_tag(i, node):
    tx, ty = TAG_POS[i]
    _lon, _lat, place, line = STORIES[i]
    head = "%d \u00b7 %s" % (i + 1, place)
    # Leader line from the node to the tag's inner edge.
    ax = tx - 8 if tx > GX else tx + text_width(head, 3) + 8
    draw_line(int(round(node[0])), int(round(node[1])),
              int(round(ax)), ty + 10, LEADER)
    draw_text(head, tx, ty, 3, WHITE)
    draw_text(line, tx, ty + 28, 2, TAG_DIM)

# ---------------------------------------------------------------- compose
NARRATIVE = [
    "ONE DAY, ONE WORLD. WELLINGTON HUNG AT 65 OF 130 SEATS, AND PYONGYANG",
    "FROZE ITS MISSILE AID TO MOSCOW. A DRONE STRIKE OVER KUWAIT KILLED TWO",
    "ITALIANS. EBOLA PASSED 12,000 CASES IN CONGO, AND THE WORLD PUSHED BACK",
    "ON WASHINGTON'S TARIFFS \u2014 WHILE EUROPE PICKED DE COS TO LEAD ITS BANK.",
]


def build():
    # Background: vertical gradient + fixed-seed stars.
    for y in range(H):
        c = lerp(BG_TOP, BG_BOT, y / (H - 1))
        hline(0, W - 1, y, c)
    rng = random.Random(20261127)
    for _ in range(130):
        x, y = rng.randrange(W), rng.randrange(H)
        b = rng.choice((120, 160, 200, 230))
        px(x, y, (b, b, min(255, b + 15)))

    # Headline and date.
    draw_text("ONE WORLD, ONE DAY", 512, 30, 5, GOLD, align="center")
    draw_text("FRIDAY \u00b7 27 NOVEMBER 2026", 512, 82, 3, WHITE,
              align="center")
    hline(212, 812, 122, GOLD)

    # Globe, thread, nodes, tags.
    draw_globe()
    nodes = [project(lon, lat) for lon, lat, _p, _l in STORIES]
    draw_thread(nodes)
    for i, node in enumerate(nodes):
        draw_node(node[0], node[1], i + 1)
    for i, node in enumerate(nodes):
        draw_tag(i, node)

    # One flowing narrative: the six stories as a single sentence.
    for k, line in enumerate(NARRATIVE):
        draw_text(line, 512, 715 + k * 27, 2, INK, align="center")
    hline(362, 662, 847, GOLD)
    draw_text("SIX STORIES \u00b7 ONE DAY \u00b7 27 NOVEMBER 2026",
              512, 871, 2, GOLD, align="center")


# ---------------------------------------------------------------- PNG out
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += BUF[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    build()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    n = write_png(path)
    print("wrote %s (%d bytes)" % (path, n))


if __name__ == "__main__":
    main()
