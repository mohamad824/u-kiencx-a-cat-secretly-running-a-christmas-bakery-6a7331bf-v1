#!/usr/bin/env python3
"""Procedural entry for make.fun: A Cat Secretly Running a Christmas Bakery.

Draws one original 1024x1024 picture (cat in a chef hat behind a flour-dusted
counter, glowing oven with gingerbread, cookie tray, decorated cake, garland,
string lights, moonlit night window) using only the Python standard library,
encodes a real PNG with a stdlib zlib encoder, and writes it to
OUTPUT_DIR/entry.png (default /output/entry.png).

Deterministic: two runs are byte-identical. No network. Clean exit 0.
"""

import os
import zlib
import struct
import math
import random

WIDTH = 1024
HEIGHT = 1024
SEED = 20261213

rng = random.Random(SEED)


def pick(seq):
    return seq[rng.randrange(len(seq))]


# ---------------------------------------------------------------- palette

SKY_TOP = (11, 22, 52)
SKY_HORIZON = (34, 58, 96)
WALL = (144, 96, 50)
WALL_SHADE = (108, 72, 38)
WINDOW = (24, 38, 64)
WINDOW_FRAME = (12, 18, 30)
MOON = (248, 246, 230)
MOON_GLOW = (220, 216, 180)
STAR = (240, 240, 228)
COUNTER_TOP = (148, 102, 60)
COUNTER_FACE = (100, 66, 40)
COUNTER_EDGE = (50, 32, 20)
FLOUR = (244, 240, 232)
FLOUR_DIM = (208, 202, 188)
CAT = (126, 126, 122)
CAT_DARK = (72, 72, 68)
CAT_LIGHT = (176, 174, 166)
WHITE = (248, 244, 236)
HAT_BAND = (170, 40, 40)
OVEN = (64, 48, 34)
OVEN_DARK = (40, 28, 20)
OVEN_GLOW = (255, 132, 42)
OVEN_GLOW_DIM = (255, 190, 100)
GINGER = (150, 80, 24)
GINGER_DARK = (110, 56, 16)
ICING = (250, 246, 240)
CAKE = (200, 42, 42)
CAKE_DARK = (150, 30, 30)
FROSTING = (248, 244, 236)
COOKIE = (208, 158, 100)
COOKIE_DARK = (166, 120, 70)
GREEN = (48, 108, 44)
GREEN_DARK = (30, 70, 28)
RED = (196, 44, 44)
GOLD = (236, 192, 66)
GOLD_DARK = (190, 148, 40)
PINK = (232, 120, 128)
ROLL = (216, 182, 122)
ROLL_DARK = (176, 140, 80)
OUTLINE = (24, 24, 22)
PAPER = (90, 70, 50)


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.p = bytearray(w * h * 4)
        for i in range(0, len(self.p), 4):
            self.p[i + 3] = 0

    def index(self, x, y):
        return (y * self.w + x) * 4

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self.index(x, y)
            return (self.p[i], self.p[i + 1], self.p[i + 2], self.p[i + 3])
        return (0, 0, 0, 0)

    def set(self, x, y, r, g, b, a=255):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self.index(x, y)
            self.p[i] = r
            self.p[i + 1] = g
            self.p[i + 2] = b
            self.p[i + 3] = a

    def blend(self, x, y, r, g, b, a=255):
        if a <= 0:
            return
        if a >= 255:
            self.set(x, y, r, g, b, a)
            return
        cr, cg, cb, ca = self.get(x, y)
        ta = a / 255.0
        oa = ca / 255.0
        outa = ta + oa * (1.0 - ta)
        if outa <= 0.0:
            return
        self.set(
            x, y,
            int((r * ta + cr * oa * (1.0 - ta)) / outa),
            int((g * ta + cg * oa * (1.0 - ta)) / outa),
            int((b * ta + cb * oa * (1.0 - ta)) / outa),
            int(outa * 255),
        )

    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(x0, 0)
        x1 = min(x1, self.w - 1)
        if x0 > x1:
            return
        r, g, b, a = color if len(color) == 4 else (*color, 255)
        if a >= 255:
            row = bytes((r, g, b, a)) * (x1 - x0 + 1)
            i = self.index(x0, y)
            self.p[i:i + len(row)] = row
        else:
            for x in range(x0, x1 + 1):
                self.blend(x, y, r, g, b, a)

    def fill_rect(self, x0, y0, x1, y1, color):
        x0 = max(x0, 0); y0 = max(y0, 0)
        x1 = min(x1, self.w - 1); y1 = min(y1, self.h - 1)
        if x0 > x1 or y0 > y1:
            return
        for y in range(y0, y1 + 1):
            self.span(y, x0, x1, color)

    def gradient_rect(self, x0, y0, x1, y1, top, bottom):
        x0 = max(x0, 0); y0 = max(y0, 0)
        x1 = min(x1, self.w - 1); y1 = min(y1, self.h - 1)
        if x0 > x1 or y0 > y1:
            return
        span_w = x1 - x0 + 1
        rows = y1 - y0
        for y in range(y0, y1 + 1):
            t = (y - y0) / float(rows) if rows else 0.0
            r = int(top[0] + (bottom[0] - top[0]) * t)
            g = int(top[1] + (bottom[1] - top[1]) * t)
            b = int(top[2] + (bottom[2] - top[2]) * t)
            self.span(y, x0, x1, (r, g, b, 255))

    def circle(self, cx, cy, r, color, fill=True, stroke_width=0, stroke_color=None):
        r = max(r, 0)
        x0 = int(math.floor(cx - r)); x1 = int(math.ceil(cx + r))
        y0 = int(math.floor(cy - r)); y1 = int(math.ceil(cy + r))
        rr = r * r
        for y in range(y0, y1 + 1):
            dy = y - cy
            dy2 = dy * dy
            row = y
            for x in range(x0, x1 + 1):
                dx = x - cx
                d2 = dx * dx + dy2
                if d2 <= rr:
                    if fill:
                        self.blend(x, y, *color)
                    elif stroke_width and abs(math.sqrt(d2) - r) <= stroke_width / 2.0 + 0.5:
                        self.blend(x, y, *(stroke_color if stroke_color is not None else color))

    def ellipse(self, cx, cy, rx, ry, color, fill=True, stroke_width=0, stroke_color=None):
        rx = max(rx, 0); ry = max(ry, 0)
        x0 = int(math.floor(cx - rx)); x1 = int(math.ceil(cx + rx))
        y0 = int(math.floor(cy - ry)); y1 = int(math.ceil(cy + ry))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / float(ry) if ry else 0.0
            dy2 = dy * dy
            if dy2 > 1.0:
                continue
            h = math.sqrt(max(0.0, 1.0 - dy2))
            xc = rx * h
            xa = int(math.ceil(cx - xc))
            xb = int(math.floor(cx + xc))
            for x in range(xa, xb + 1):
                dx = (x - cx) / float(rx) if rx else 0.0
                d2 = dx * dx + dy2
                on_edge = abs(math.sqrt(d2) - 1.0) <= stroke_width / 2.0 / max(rx, ry, 1) + 0.5
                if fill or (stroke_width and on_edge):
                    col = color if fill else stroke_color
                    self.blend(x, y, *col)

    def polygon(self, pts, color, stroke_width=0):
        pts = [(float(x), float(y)) for x, y in pts]
        n = len(pts)
        if n < 3:
            return
        miny = min(p[1] for p in pts)
        maxy = max(p[1] for p in pts)
        for y in range(math.ceil(miny), math.floor(maxy) + 1):
            if y < 0 or y >= self.h:
                continue
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if y1 == y2:
                    continue
                if (y1 <= y < y2) or (y2 <= y < y1):
                    t = (y - y1) / (y2 - y1)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                x0 = int(math.ceil(xs[k]))
                x1 = int(math.floor(xs[k + 1]))
                x0 = max(x0, 0)
                x1 = min(x1, self.w - 1)
                if x0 <= x1:
                    self.span(int(y), x0, x1, color)

    def line(self, x0, y0, x1, y1, color, width=1):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        pts = []
        x, y = x0, y0
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            pts.append((x, y))
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy
        length = math.hypot(x1 - x0, y1 - y0)
        if length == 0:
            self.set(x0, y0, *color)
            return
        px = -(y1 - y0) / length
        py = (x1 - x0) / length
        for off in range(-width // 2, width // 2 + 1):
            ox = round(off * px)
            oy = round(off * py)
            for (xx, yy) in pts:
                self.blend(xx + ox, yy + oy, *color)


# ---------------------------------------------------------------- scene

def paw_print(c, x, y, scale=1.0, color=FLOUR):
    """Small flour paw print: pad plus four toes."""
    c.ellipse(x, y + 3 * scale, 7 * scale, 5 * scale, color)
    for dx in (-9, -3, 3, 9):
        c.ellipse(x + dx * scale, y - 4 * scale, 4.5 * scale, 3.5 * scale, color)
    # dim shadow underneath
    c.ellipse(x, y + 7 * scale, 9 * scale, 2 * scale, (150, 140, 120, 90))


def draw_sky(c):
    c.gradient_rect(0, 0, WIDTH - 1, 430, SKY_TOP, SKY_HORIZON)
    # moon outside the bakery window, upper right
    c.circle(800, 150, 52, MOON_GLOW, fill=True)
    c.circle(800, 150, 26, MOON, fill=True)
    c.circle(786, 138, 7, (190, 186, 150), fill=True)  # crater
    c.circle(808, 158, 5, (190, 186, 150), fill=True)  # crater
    c.circle(812, 142, 4, (190, 186, 150), fill=True)  # crater
    # stars
    for _ in range(70):
        sx = rng.randrange(0, WIDTH)
        sy = rng.randrange(0, 430)
        if math.hypot(sx - 800, sy - 150) < 70:
            continue
        c.circle(sx, sy, 1, STAR, fill=True)
        if rng.random() < 0.3:
            c.circle(sx, sy, 2, (200, 200, 180, 70), fill=True)
    # falling snow outside, caught in the moonlight
    for _ in range(40):
        sx = rng.randrange(0, WIDTH)
        sy = rng.randrange(0, 430)
        if math.hypot(sx - 800, sy - 150) < 90:
            continue
        c.circle(sx, sy, 2, (250, 250, 246, 170), fill=True)
        c.circle(sx + 1, sy + 4, 2, (210, 210, 200, 100), fill=True)


def draw_window(c):
    c.fill_rect(220, 60, 800, 410, WINDOW)
    c.fill_rect(220, 60, 800, 72, WINDOW_FRAME)
    c.fill_rect(220, 398, 800, 410, WINDOW_FRAME)
    c.fill_rect(220, 60, 232, 410, WINDOW_FRAME)
    c.fill_rect(788, 60, 800, 410, WINDOW_FRAME)
    # mullion
    c.fill_rect(508, 60, 520, 410, WINDOW_FRAME)
    c.fill_rect(220, 232, 800, 244, WINDOW_FRAME)
    # night outside with moon and stars seen through the glass
    c.circle(430, 170, 44, MOON_GLOW, fill=True)
    c.circle(430, 170, 22, MOON, fill=True)
    c.circle(416, 158, 6, (190, 186, 150), fill=True)
    c.circle(444, 182, 5, (190, 186, 150), fill=True)
    for _ in range(24):
        sx = rng.randrange(230, 790)
        sy = rng.randrange(72, 398)
        if math.hypot(sx - 430, sy - 170) < 50:
            continue
        c.circle(sx, sy, 1, STAR, fill=True)
    # sill light
    c.fill_rect(220, 410, 800, 430, (40, 60, 90))


def draw_walls(c):
    c.gradient_rect(0, 430, WIDTH - 1, 690, WALL, WALL_SHADE)
    # vignette sides
    c.fill_rect(0, 430, 90, 690, (90, 56, 30))
    c.fill_rect(934, 430, WIDTH - 1, 690, (90, 56, 30))
    # clock on the wall (midnight - the humans are away)
    cx, cy, cr = 890, 540, 40
    c.circle(cx, cy, cr, FROSTING, fill=True, stroke_width=4)
    c.circle(cx, cy, cr - 6, WALL, fill=True)
    c.circle(cx, cy, 3, OUTLINE, fill=True)
    c.line(cx, cy, cx, cy - 30, OUTLINE, width=3)
    c.line(cx, cy, cx + 2, cy - 2, OUTLINE, width=3)


def draw_counter(c):
    c.fill_rect(0, 700, WIDTH - 1, 745, COUNTER_TOP)
    c.fill_rect(0, 746, WIDTH - 1, 1023, COUNTER_FACE)
    c.fill_rect(0, 745, WIDTH - 1, 752, COUNTER_EDGE)
    # countertop highlight
    c.fill_rect(0, 700, WIDTH - 1, 708, (180, 130, 88))


def draw_oven(c):
    ox, oy = 80, 560
    c.fill_rect(ox, oy, ox + 250, oy + 260, OVEN)
    c.fill_rect(ox, oy, ox + 250, oy + 30, OVEN_DARK)
    # oven door
    c.fill_rect(ox + 30, oy + 50, ox + 220, oy + 230, OVEN_DARK)
    c.line(ox + 30, oy + 50, ox + 220, oy + 50, OUTLINE, width=4)
    c.line(ox + 30, oy + 230, ox + 220, oy + 230, OUTLINE, width=4)
    c.line(ox + 30, oy + 50, ox + 30, oy + 230, OUTLINE, width=4)
    c.line(ox + 220, oy + 50, ox + 220, oy + 230, OUTLINE, width=4)
    # door window: gingerbread visible through a glowing heat haze
    c.fill_rect(ox + 62, oy + 72, ox + 188, oy + 160, (28, 18, 10))
    glow_x = ox + 125
    glow_y = oy + 116
    for rad, a in ((56, 40), (42, 70), (28, 120), (16, 180)):
        c.ellipse(glow_x, glow_y, rad, rad * 0.75, (OVEN_GLOW[0], OVEN_GLOW[1], OVEN_GLOW[2], a), fill=True)
    # gingerbread man inside
    gx, gy = glow_x, glow_y + 4
    c.ellipse(gx, gy - 14, 13, 11, GINGER, fill=True, stroke_width=2, stroke_color=GINGER_DARK)
    c.ellipse(gx, gy + 6, 10, 14, GINGER, fill=True, stroke_width=2, stroke_color=GINGER_DARK)
    c.ellipse(gx - 10, gy + 4, 6, 8, GINGER, fill=True)
    c.ellipse(gx + 10, gy + 4, 6, 8, GINGER, fill=True)
    c.circle(gx - 5, gy - 16, 3, ICING, fill=True)
    c.circle(gx + 5, gy - 16, 3, ICING, fill=True)
    c.circle(gx, gy + 2, 2, ICING, fill=True)
    # oven handle
    c.circle(ox + 198, oy + 140, 7, (120, 95, 70), fill=True, stroke_width=2, stroke_color=OUTLINE)
    # oven legs
    c.fill_rect(ox + 20, oy + 260, ox + 40, oy + 300, OVEN_DARK)
    c.fill_rect(ox + 210, oy + 260, ox + 230, oy + 300, OVEN_DARK)


def draw_garland(c):
    base = 668
    for bx in range(80, 960, 44):
        h = 12 + rng.randrange(0, 7)
        c.ellipse(bx, base + h, 20 + rng.randrange(0, 8), 10 + rng.randrange(0, 6), GREEN, fill=True)
        c.ellipse(bx, base + h, 20, 10, GREEN_DARK, fill=True, stroke_width=2, stroke_color=GREEN_DARK)
    # berries
    for bx in range(100, 940, 30):
        if rng.random() < 0.8:
            c.circle(bx, base + 8 + rng.randrange(0, 6), 4, RED, fill=True)
    # bow at center
    c.ellipse(512, base + 14, 22, 16, RED, fill=True)
    c.ellipse(512, base + 14, 10, 10, GOLD, fill=True)


def draw_lights(c):
    # two sagging wires
    for wire_y in (125, 390):
        pts = []
        for x in range(40, 985, 28):
            sag = 18 * math.sin((x - 40) / 260.0)
            pts.append((x, wire_y + sag))
        for i in range(len(pts) - 1):
            c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], GOLD_DARK, width=2)
    # bulbs
    colors = [GOLD, RED, GREEN, (236, 100, 66), (120, 180, 240)]
    for wire_y in (125, 390):
        for x in range(56, 970, 48):
            sag = 18 * math.sin((x - 40) / 260.0)
            col = pick(colors)
            c.circle(x, wire_y + sag, 7, col, fill=True)
            c.circle(x, wire_y + sag, 12, (col[0], col[1], col[2], 45), fill=True)
            c.circle(x, wire_y + sag, 16, (col[0], col[1], col[2], 20), fill=True)
            c.circle(x, wire_y + sag - 4, 2, WHITE, fill=True)  # highlight


def draw_flour(c):
    # big dusted patches on the countertop
    for _ in range(14):
        fx = rng.randrange(0, WIDTH)
        fy = rng.randrange(698, 760)
        fr = rng.randrange(18, 44)
        c.ellipse(fx, fy, fr, fr * 0.5, (FLOUR[0], FLOUR[1], FLOUR[2], 70), fill=True)
    # flour paw prints leading toward the oven
    paw_print(c, 260, 712, 1.1)
    paw_print(c, 330, 708, 1.0)
    paw_print(c, 410, 716, 1.1)


def draw_cookies(c):
    tx, ty = 320, 790
    c.fill_rect(tx, ty, tx + 230, ty + 150, PAPER)
    c.line(tx, ty, tx + 230, ty, OUTLINE, width=4)
    c.line(tx, ty + 150, tx + 230, ty + 150, OUTLINE, width=4)
    c.line(tx, ty, tx, ty + 150, OUTLINE, width=4)
    c.line(tx + 230, ty, tx + 230, ty + 150, OUTLINE, width=4)
    # tray rim highlight
    c.fill_rect(tx + 2, ty + 2, tx + 228, ty + 10, (150, 116, 82))
    positions = [(tx + 40, ty + 40), (tx + 95, ty + 34), (tx + 150, ty + 44),
                 (tx + 62, ty + 92), (tx + 120, ty + 96), (tx + 180, ty + 88),
                 (tx + 100, ty + 132), (tx + 160, ty + 126)]
    for (kx, ky) in positions:
        c.ellipse(kx, ky, 15, 10, COOKIE, fill=True, stroke_width=2, stroke_color=COOKIE_DARK)
        c.ellipse(kx, ky, 7, 5, ICING, fill=True)
        c.line(kx - 4, ky - 2, kx + 4, ky + 2, (230, 200, 160), width=2)


def draw_cake(c):
    cx, cy = 835, 880
    # base tier
    c.ellipse(cx, cy, 95, 52, CAKE, fill=True, stroke_width=4, stroke_color=CAKE_DARK)
    # top tier
    c.ellipse(cx, cy - 40, 62, 34, CAKE, fill=True, stroke_width=4, stroke_color=CAKE_DARK)
    # frosting drips on top tier
    c.ellipse(cx, cy - 56, 70, 22, FROSTING, fill=True)
    c.line(cx - 55, cy - 56, cx + 55, cy - 56, OUTLINE, width=3)
    # holly on top
    c.ellipse(cx - 12, cy - 66, 11, 7, GREEN, fill=True)
    c.ellipse(cx + 12, cy - 66, 11, 7, GREEN, fill=True)
    c.circle(cx, cy - 72, 5, RED, fill=True)
    c.circle(cx - 8, cy - 62, 3, RED, fill=True)
    c.circle(cx + 8, cy - 62, 3, RED, fill=True)
    # side frosting piped dots
    for dx in (-70, -30, 10, 50):
        c.circle(cx + dx, cy + 10, 5, FROSTING, fill=True)
    for dx in (-85, -15, 25, 65):
        c.circle(cx + dx, cy - 10, 4, FROSTING, fill=True)


def draw_cat(c):
    cx, cy = 620, 810
    # tail curling up behind with stripes
    c.line(cx - 150, cy + 40, cx - 90, cy - 60, CAT_DARK, width=22)
    c.line(cx - 90, cy - 60, cx - 40, cy - 110, CAT_DARK, width=16)
    c.line(cx - 140, cy + 10, cx - 100, cy - 40, CAT, width=10)
    c.line(cx - 110, cy - 30, cx - 60, cy - 80, CAT, width=10)
    # body
    c.ellipse(cx, cy, 150, 118, CAT, fill=True, stroke_width=5, stroke_color=CAT_DARK)
    c.ellipse(cx - 40, cy - 10, 44, 40, CAT_LIGHT, fill=True)  # chest highlight
    # back stripe
    c.ellipse(cx + 55, cy - 8, 22, 50, CAT_DARK, fill=True)
    # front paws on the counter
    c.ellipse(cx - 55, cy + 105, 36, 22, CAT, fill=True, stroke_width=3, stroke_color=CAT_DARK)
    c.ellipse(cx + 10, cy + 102, 34, 24, CAT_DARK, fill=True, stroke_width=3, stroke_color=CAT_DARK)
    # head (large, round)
    c.circle(cx + 45, cy - 120, 92, CAT, fill=True, stroke_width=5, stroke_color=CAT_DARK)
    # ears (pointed, on top of head)
    c.polygon([(cx - 30, cy - 195), (cx + 0, cy - 140), (cx - 55, cy - 160)], CAT, stroke_width=3)
    c.polygon([(cx + 90, cy - 195), (cx + 120, cy - 140), (cx + 65, cy - 160)], CAT, stroke_width=3)
    c.polygon([(cx - 22, cy - 185), (cx - 6, cy - 150), (cx - 40, cy - 160)], PINK)
    c.polygon([(cx + 104, cy - 185), (cx + 120, cy - 150), (cx + 88, cy - 160)], PINK)
    # outline ears
    c.line(cx - 30, cy - 195, cx + 0, cy - 140, CAT_DARK, width=3)
    c.line(cx - 30, cy - 195, cx - 55, cy - 160, CAT_DARK, width=3)
    c.line(cx + 90, cy - 195, cx + 120, cy - 140, CAT_DARK, width=3)
    c.line(cx + 90, cy - 195, cx + 65, cy - 160, CAT_DARK, width=3)
    # eyes big, glancing sideways at viewer
    c.ellipse(cx + 18, cy - 130, 24, 18, WHITE, fill=True, stroke_width=3, stroke_color=CAT_DARK)
    c.ellipse(cx + 82, cy - 130, 24, 18, WHITE, fill=True, stroke_width=3, stroke_color=CAT_DARK)
    c.circle(cx + 26, cy - 130, 7, CAT_DARK, fill=True)
    c.circle(cx + 90, cy - 130, 7, CAT_DARK, fill=True)
    c.circle(cx + 22, cy - 134, 3, WHITE, fill=True)
    c.circle(cx + 86, cy - 134, 3, WHITE, fill=True)
    # muzzle and pink nose
    c.ellipse(cx + 50, cy - 95, 34, 24, CAT_LIGHT, fill=True)
    c.circle(cx + 50, cy - 90, 9, PINK, fill=True)
    c.line(cx + 50, cy - 86, cx + 50, cy - 76, CAT_DARK, width=2)
    # whiskers
    for wy in (cy - 98, cy - 90, cy - 82):
        c.line(cx + 10, wy, cx - 42, wy + 2, CAT_DARK, width=2)
        c.line(cx + 90, wy, cx + 142, wy + 2, CAT_DARK, width=2)
    # small chef hat ON TOP of head, between ears
    c.ellipse(cx + 50, cy - 210, 44, 20, WHITE, fill=True, stroke_width=3, stroke_color=CAT_DARK)
    c.ellipse(cx + 50, cy - 228, 34, 22, WHITE, fill=True, stroke_width=3, stroke_color=CAT_DARK)
    c.fill_rect(cx + 6, cy - 212, cx + 94, cy - 195, WHITE)
    c.line(cx + 6, cy - 195, cx + 94, cy - 195, HAT_BAND, width=5)
    c.ellipse(cx + 50, cy - 228, 22, 12, (226, 222, 212), fill=True)
    # rolling pin under the cat's paw on the counter
    c.line(cx - 60, cy + 100, cx + 130, cy + 108, ROLL, width=24)
    c.line(cx - 60, cy + 100, cx + 130, cy + 108, ROLL_DARK, width=4)
    c.circle(cx - 60, cy + 100, 14, ROLL_DARK, fill=True)
    c.circle(cx + 130, cy + 108, 14, ROLL_DARK, fill=True)
    # small flour puff above rolling pin
    c.ellipse(cx + 35, cy + 56, 22, 14, FLOUR, fill=True)
    c.ellipse(cx + 35, cy + 56, 14, 9, FLOUR_DIM, fill=True)
    # moonlight rim light on the cat's back
    c.ellipse(cx + 120, cy - 60, 36, 18, CAT_LIGHT, fill=True)


def draw_scene(c):
    draw_sky(c)
    draw_walls(c)
    draw_window(c)
    draw_counter(c)
    draw_oven(c)
    draw_garland(c)
    draw_lights(c)
    draw_flour(c)
    draw_cookies(c)
    draw_cake(c)
    draw_cat(c)


# ---------------------------------------------------------------- png

def encode_png(pixels, w, h):
    signature = b"\x89PNG\r\n\x1a\n"
    chunks = []
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    chunks.append((b"IHDR", ihdr))
    stride = w * 4
    raw = bytearray()
    for y in range(h):
        raw.append(0)  # filter type 0: none
        raw += pixels[y * stride:(y + 1) * stride]
    chunks.append((b"IDAT", zlib.compress(bytes(raw), 6)))
    chunks.append((b"IEND", b""))
    out = bytearray(signature)
    for name, data in chunks:
        out += struct.pack(">I", len(data))
        out += name
        out += data
        out += struct.pack(">I", zlib.crc32(name + data) & 0xFFFFFFFF)
    return bytes(out)


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    c = Canvas(WIDTH, HEIGHT)
    draw_scene(c)
    png = encode_png(bytes(c.p), WIDTH, HEIGHT)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
