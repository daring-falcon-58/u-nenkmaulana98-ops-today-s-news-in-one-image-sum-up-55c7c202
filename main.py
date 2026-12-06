#!/usr/bin/env python3
"""THE MONDAY GLOBE -- Monday 7 December 2026 in one image.

Methodology
-----------
A single self-contained Python program (standard library only: zlib,
struct, math, os, sys -- no Pillow, no network, no external files) that
draws a 1024x1024 newspaper front page and writes it to
/output/entry.png (or $OUTPUT_DIR/entry.png).

News research: every story on the page was verified against a live
source on 6-7 December 2026 and is dated Monday 7 December 2026 (UTC)
-- either first published in a 7-Dec-dated roundup/briefing or an event
occurring on 7 December itself. Each story names its source and its
date on the page. Two items whose underlying announcements predate the
day (the Pearl Harbor proclamation, signed 4 Dec) are labelled with
their true date. Nothing on the page is invented: headlines, facts and
numbers come from the sources listed in README.md and in the per-story
source lines. The full verification record is in README.md.

Layout (1024x1024, newsprint cream, ink black, one red accent):
masthead -> markets ticker -> one clear lead story with a large drawn
scene -> six story cards in two rows of three, each with its own drawn
scene, headline, sourced fact and source line -> six briefs in two
columns -> footer. Every headline and caption is set large enough to
read at full size without zooming (smallest type is the 5x7 bitmap
font at 2x scale, 14 px cap height).

Determinism: no randomness, no clock, no I/O besides the single PNG
write, so two runs are byte-identical. Runtime is a few seconds, far
inside the 60 s wall budget, using only the standard library.
"""

import math
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is 7 rows of 5 bits, top row first, MSB
# is the leftmost pixel. Written from the classic 5x7 public-domain
# patterns; lowercase uses rows 2-6 with descenders on row 7.
# ---------------------------------------------------------------------------
FONT = {
    ' ': [0, 0, 0, 0, 0, 0, 0],
    'A': [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    'B': [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E],
    'C': [0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E],
    'D': [0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E],
    'E': [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F],
    'F': [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10],
    'G': [0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F],
    'H': [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    'I': [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E],
    'J': [0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C],
    'K': [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11],
    'L': [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
    'M': [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11],
    'N': [0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11],
    'O': [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    'P': [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
    'Q': [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D],
    'R': [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11],
    'S': [0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E],
    'T': [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
    'U': [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    'V': [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04],
    'W': [0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11],
    'X': [0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11],
    'Y': [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04],
    'Z': [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F],
    'a': [0x00, 0x00, 0x0E, 0x01, 0x0F, 0x11, 0x0F],
    'b': [0x10, 0x10, 0x16, 0x19, 0x11, 0x11, 0x1E],
    'c': [0x00, 0x00, 0x0E, 0x10, 0x10, 0x11, 0x0E],
    'd': [0x01, 0x01, 0x0D, 0x13, 0x11, 0x11, 0x0F],
    'e': [0x00, 0x00, 0x0E, 0x11, 0x1F, 0x10, 0x0E],
    'f': [0x06, 0x09, 0x08, 0x1E, 0x08, 0x08, 0x08],
    'g': [0x00, 0x0F, 0x11, 0x11, 0x0F, 0x01, 0x0E],
    'h': [0x10, 0x10, 0x16, 0x19, 0x11, 0x11, 0x11],
    'i': [0x04, 0x00, 0x0C, 0x04, 0x04, 0x04, 0x0E],
    'j': [0x02, 0x00, 0x06, 0x02, 0x02, 0x12, 0x0C],
    'k': [0x10, 0x10, 0x12, 0x14, 0x18, 0x14, 0x12],
    'l': [0x0C, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E],
    'm': [0x00, 0x00, 0x1A, 0x15, 0x15, 0x15, 0x15],
    'n': [0x00, 0x00, 0x16, 0x19, 0x11, 0x11, 0x11],
    'o': [0x00, 0x00, 0x0E, 0x11, 0x11, 0x11, 0x0E],
    'p': [0x00, 0x00, 0x16, 0x19, 0x11, 0x1E, 0x10],
    'q': [0x00, 0x00, 0x0D, 0x13, 0x11, 0x0F, 0x01],
    'r': [0x00, 0x00, 0x16, 0x19, 0x10, 0x10, 0x10],
    's': [0x00, 0x00, 0x0F, 0x10, 0x0E, 0x01, 0x1E],
    't': [0x08, 0x08, 0x1C, 0x08, 0x08, 0x08, 0x06],
    'u': [0x00, 0x00, 0x11, 0x11, 0x11, 0x13, 0x0D],
    'v': [0x00, 0x00, 0x11, 0x11, 0x11, 0x0A, 0x04],
    'w': [0x00, 0x00, 0x11, 0x15, 0x15, 0x15, 0x0A],
    'x': [0x00, 0x00, 0x11, 0x0A, 0x04, 0x0A, 0x11],
    'y': [0x00, 0x00, 0x11, 0x11, 0x0F, 0x01, 0x0E],
    'z': [0x00, 0x00, 0x1F, 0x02, 0x04, 0x08, 0x1F],
    '0': [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E],
    '1': [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E],
    '2': [0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F],
    '3': [0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E],
    '4': [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02],
    '5': [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E],
    '6': [0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E],
    '7': [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08],
    '8': [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E],
    '9': [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C],
    '.': [0, 0, 0, 0, 0, 0x0C, 0x0C],
    ',': [0, 0, 0, 0, 0x0C, 0x04, 0x08],
    ';': [0, 0, 0x0C, 0, 0x0C, 0x04, 0x08],
    '!': [0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04],
    '?': [0x0E, 0x11, 0x01, 0x02, 0x04, 0x00, 0x04],
    "'": [0x04, 0x04, 0x08, 0, 0, 0, 0],
    '"': [0x0A, 0x0A, 0, 0, 0, 0, 0],
    '-': [0, 0, 0, 0x0E, 0, 0, 0],
    '\u2013': [0, 0, 0, 0x0E, 0, 0, 0],
    '\u2014': [0, 0, 0, 0x1F, 0, 0, 0],
    '(': [0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02],
    ')': [0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08],
    '/': [0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10],
    '%': [0x19, 0x1A, 0x02, 0x04, 0x08, 0x0B, 0x13],
    '$': [0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04],
    '&': [0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D],
    '@': [0x0E, 0x11, 0x17, 0x15, 0x16, 0x10, 0x0E],
    '#': [0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A],
    '*': [0, 0x15, 0x0E, 0x15, 0, 0, 0],
    '+': [0, 0x04, 0x04, 0x1F, 0x04, 0x04, 0],
    '=': [0, 0, 0x1F, 0, 0x1F, 0, 0],
    '_': [0, 0, 0, 0, 0, 0, 0x1F],
    '[': [0x0E, 0x08, 0x08, 0x08, 0x08, 0x08, 0x0E],
    ']': [0x0E, 0x02, 0x02, 0x02, 0x02, 0x02, 0x0E],
    '<': [0x02, 0x04, 0x08, 0x10, 0x08, 0x04, 0x02],
    '>': [0x08, 0x04, 0x02, 0x01, 0x02, 0x04, 0x08],
    '|': [0x04, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
    '~': [0, 0, 0x09, 0x16, 0, 0, 0],
    '^': [0x04, 0x0A, 0x11, 0, 0, 0, 0],
    '`': [0x08, 0x04, 0, 0, 0, 0, 0],
    '\u2022': [0, 0, 0x0C, 0x0C, 0, 0, 0],
    ':': [0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0],
}

# ---------------------------------------------------------------------------
# Canvas: an RGB framebuffer with filled rects, lines, circles, polygons,
# gradients and scaled bitmap text. All coordinates are integer pixels.
# ---------------------------------------------------------------------------

def _clip(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        self.fill(bg[0], bg[1], bg[2], 0, 0, w, h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c[0], c[1], c[2]

    def fill(self, r, g, b, x, y, w, h):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes([r, g, b]) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def rect(self, x, y, w, h, c, lw=1):
        self.fill(c[0], c[1], c[2], x, y, w, lw)
        self.fill(c[0], c[1], c[2], x, y + h - lw, w, lw)
        self.fill(c[0], c[1], c[2], x, y, lw, h)
        self.fill(c[0], c[1], c[2], x + w - lw, y, lw, h)

    def hline(self, x, y, w, c, t=1):
        self.fill(c[0], c[1], c[2], x, y, w, t)

    def vline(self, x, y, h, c, t=1):
        self.fill(c[0], c[1], c[2], x, y, t, h)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err, x, y = dx - dy, x0, y0
        half = t // 2
        while True:
            self.fill(c[0], c[1], c[2], x - half, y - half, t, t)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c, filled=True):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            if filled:
                self.fill(c[0], c[1], c[2], cx - dx, yy, 2 * dx + 1, 1)
            else:
                self.set(cx - dx, yy, c)
                self.set(cx + dx, yy, c)

    def poly(self, pts, c):
        # scanline fill of a simple polygon (convex or concave)
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.fill(c[0], c[1], c[2], int(xs[j]), y,
                          max(1, int(xs[j + 1]) - int(xs[j])), 1)

    def vgrad(self, x, y, w, h, top, bot):
        for yy in range(h):
            t = yy / max(1, h - 1)
            c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            self.fill(c[0], c[1], c[2], x, y + yy, w, 1)

    # -- text -------------------------------------------------------------
    def glyph(self, ch, x, y, s, c, bold=False):
        rows = FONT.get(ch)
        if rows is None:
            rows = FONT['?']
        for r, bits in enumerate(rows):
            for col in range(5):
                if bits & (0x10 >> col):
                    self.fill(c[0], c[1], c[2], x + col * s, y + r * s, s, s)
                    if bold:
                        self.fill(c[0], c[1], c[2], x + col * s + 1,
                                  y + r * s, s, s)

    def text(self, s, x, y, scale, c, bold=False):
        """Draw one line; returns the x position just past the text."""
        cx = x
        for ch in s:
            if ch == ' ':
                cx += 6 * scale
                continue
            self.glyph(ch, cx, y, scale, c, bold)
            cx += 6 * scale
        return cx

    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def wrap(self, s, scale, maxw):
        """Greedy word wrap; returns a list of lines fitting maxw."""
        lines, cur = [], ''
        for word in s.split(' '):
            trial = (cur + ' ' + word).strip()
            if self.text_w(trial, scale) <= maxw or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def para(self, s, x, y, scale, c, maxw, lh=None, bold=False):
        """Draw a wrapped paragraph; returns y just below the last line."""
        lh = lh or (7 * scale + 4)
        for line in self.wrap(s, scale, maxw):
            self.text(line, x, y, scale, c, bold)
            y += lh
        return y


def write_png(cv, path):
    """Write the canvas as an RGB PNG (filter 0 rows, zlib level 6)."""
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        out = struct.pack('>I', len(data)) + tag + data
        out += struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack('>IIBBBBB', cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
           + chunk(b'IDAT', zlib.compress(bytes(raw), 6))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
PAPER = (246, 241, 229)   # newsprint cream
INK = (22, 21, 19)       # near-black ink
INK_SOFT = (74, 70, 64)
RED = (166, 30, 30)      # masthead accent
RULE = (22, 21, 19)
CARD_BG = (255, 253, 247)
SKY_DAWN = (232, 178, 120)
SKY_DAWN_TOP = (250, 214, 150)
SEA = (58, 94, 122)
SEA_DARK = (38, 66, 88)
STEEL = (52, 58, 66)
GOLD = (214, 164, 60)

# ---------------------------------------------------------------------------
# Drawn scenes. Each fills (x, y, w, h) with a small flat illustration
# that supports its story -- no decoration for its own sake.
# ---------------------------------------------------------------------------

def scene_pearl(cv, x, y, w, h):
    """Sunrise over Pearl Harbor: dawn sky, sun, sea, battleship, flag."""
    cv.vgrad(x, y, w, h, SKY_DAWN_TOP, (236, 148, 92))
    sun_cx, sun_cy, sun_r = x + w // 2, y + int(h * 0.52), int(h * 0.17)
    cv.circle(sun_cx, sun_cy, sun_r + 6, (250, 226, 170))
    cv.circle(sun_cx, sun_cy, sun_r, (244, 196, 96))
    # light rays
    for dx in (-46, -23, 0, 23, 46):
        cv.line(sun_cx + dx // 3, sun_cy - sun_r - 8,
                sun_cx + dx, sun_cy - sun_r - 22, (250, 226, 170), 2)
    # clouds
    for cx, cy, cw in ((x + 26, y + 18, 74), (x + w - 110, y + 30, 88),
                       (x + w // 2 - 90, y + 8, 60)):
        cv.circle(cx, cy, 10, (252, 238, 220))
        cv.circle(cx + 18, cy - 4, 12, (252, 238, 220))
        cv.circle(cx + 38, cy, 10, (252, 238, 220))
    # sea
    sea_y = y + int(h * 0.62)
    cv.vgrad(x, sea_y, w, h - (sea_y - y), SEA, SEA_DARK)
    for wy in range(sea_y + 8, y + h - 4, 12):
        cv.hline(x + (wy * 7) % 40, wy, w // 3, (120, 160, 185), 1)
    # battleship silhouette
    bx, by = x + int(w * 0.16), sea_y - 6
    cv.fill(STEEL[0], STEEL[1], STEEL[2], bx, by, int(w * 0.62), 14)
    cv.poly([(bx + 8, by), (bx + 30, by - 22), (bx + 44, by - 22),
             (bx + 44, by), ], STEEL)
    cv.fill(STEEL[0], STEEL[1], STEEL[2], bx + int(w * 0.34), by - 30, 6, 30)
    cv.fill(STEEL[0], STEEL[1], STEEL[2], bx + int(w * 0.44), by - 18, 22, 4)
    cv.fill(STEEL[0], STEEL[1], STEEL[2], bx + int(w * 0.52), by - 30, 6, 30)
    # flag at half-staff on the right
    fx = x + w - 26
    cv.vline(fx, y + 14, int(h * 0.42), INK, 3)
    cv.fill(RED[0], RED[1], RED[2], fx + 3, y + 16, 26, 8)
    cv.fill(255, 255, 255, fx + 3, y + 24, 26, 8)
    cv.fill(RED[0], RED[1], RED[2], fx + 3, y + 32, 26, 8)


def scene_gaza(cv, x, y, w, h):
    """Dusk skyline with a smoke column and a flare."""
    cv.vgrad(x, y, w, h, (52, 52, 66), (188, 110, 66))
    cv.circle(x + int(w * 0.78), y + int(h * 0.26), 13, (250, 214, 140))
    # skyline
    base = y + h
    for bx, bw, bh in ((0, 34, 52), (36, 26, 74), (64, 40, 46),
                       (106, 24, 66), (132, 30, 40), (164, 34, 58),
                       (200, 26, 44), (228, 30, 62), (260, 34, 48)):
        cv.fill(38, 36, 44, x + bx, base - bh, bw, bh)
    for wx in (44, 76, 116, 144, 176, 212, 240, 272):
        cv.fill(250, 214, 140, x + wx, base - 34, 5, 6)
        cv.fill(250, 214, 140, x + wx, base - 18, 5, 6)
    # smoke column: three small puffs rising behind the skyline
    sx = x + int(w * 0.30)
    for i, (dx, dy, r) in enumerate(((0, 0, 9), (7, -14, 11), (-3, -28, 13))):
        cv.circle(sx + dx, y + int(h * 0.42) + dy, r, (122, 114, 108))
    # glow at the base of the column
    cv.circle(sx, y + int(h * 0.62), 6, (232, 140, 60))


def scene_redsea(cv, x, y, w, h):
    """A Red Sea port: cranes, containers, a missile arc over the water."""
    cv.vgrad(x, y, w, h, (196, 214, 226), (238, 224, 196))
    cv.circle(x + int(w * 0.82), y + 18, 14, (246, 206, 110))
    # port cranes: tower, jib, hook line
    for cx in (x + 26, x + 100):
        cv.vline(cx, y + int(h * 0.26), int(h * 0.46), STEEL, 4)
        cv.hline(cx - 14, y + int(h * 0.26), 62, STEEL, 3)
        cv.line(cx + 48, y + int(h * 0.26), cx + 48,
                y + int(h * 0.40), STEEL, 2)
        cv.fill(STEEL[0], STEEL[1], STEEL[2], cx + 44,
                y + int(h * 0.40), 8, 6)
    # quay strip, then containers on it
    cv.fill(168, 158, 140, x, y + h - 58, w, 6)
    for i, cc in enumerate(((196, 90, 60), (30, 110, 140), (170, 70, 90))):
        cv.fill(cc[0], cc[1], cc[2], x + 168 + i * 42, y + h - 52, 38, 20)
    # sea
    sea_y = y + int(h * 0.72)
    cv.vgrad(x, sea_y, w, h - (sea_y - y), (52, 106, 140), (30, 74, 106))
    for wy in range(sea_y + 6, y + h - 4, 10):
        cv.hline(x + (wy * 11) % 50, wy, w // 4, (140, 180, 205), 1)
    # ship
    cv.fill(STEEL[0], STEEL[1], STEEL[2], x + 170, sea_y + 8, 90, 12)
    cv.fill(220, 220, 214, x + 196, sea_y - 6, 34, 14)
    # missile arc + trail, orange-red so it reads at card size
    mx0, my0 = x + 30, y + 14
    mx1, my1 = x + w - 40, y + int(h * 0.52)
    for t in range(21):
        tt = t / 20.0
        px = int(mx0 + (mx1 - mx0) * tt)
        py = int(my0 + (my1 - my0) * tt - 46 * math.sin(math.pi * tt))
        cv.circle(px, py, 3, (206, 96, 44))
    cv.circle(mx1, my1, 6, (220, 60, 40))
    cv.poly([(mx1 - 16, my1 - 5), (mx1 - 4, my1), (mx1 - 16, my1 + 5)],
            (220, 60, 40))


def scene_mi6(cv, x, y, w, h):
    """A watchful eye over circuit traces: AI risk, seen and unseen."""
    cv.fill(30, 34, 44, x, y, w, h)
    # circuit traces
    for ty in (y + 16, y + h - 16):
        cv.hline(x + 8, ty, w - 16, (90, 130, 160), 2)
        for cx in range(x + 30, x + w - 20, 34):
            cv.vline(cx, ty - 6 if ty < y + h // 2 else ty, 12,
                     (90, 130, 160), 2)
            cv.circle(cx, ty - 6 if ty < y + h // 2 else ty + 12, 3,
                      (120, 170, 200))
    # eye
    ex, ey = x + w // 2, y + h // 2
    cv.poly([(ex - 66, ey), (ex - 30, ey - 26), (ex + 30, ey - 26),
             (ex + 66, ey), (ex + 30, ey + 26), (ex - 30, ey + 26)],
            (210, 214, 220))
    cv.circle(ex, ey, 22, (52, 90, 130))
    cv.circle(ex, ey, 11, (16, 20, 28))
    cv.circle(ex - 4, ey - 4, 4, (240, 244, 248))


def scene_nz(cv, x, y, w, h):
    """Ballot box in front of a parliament skyline, green hills."""
    cv.vgrad(x, y, w, h, (178, 214, 232), (232, 236, 220))
    cv.circle(x + int(w * 0.80), y + 16, 13, (246, 206, 110))
    # hills
    cv.poly([(x, y + h), (x, y + int(h * 0.72)),
             (x + int(w * 0.45), y + int(h * 0.58)),
             (x + w, y + int(h * 0.74)), (x + w, y + h)], (96, 148, 92))
    cv.poly([(x, y + h), (x, y + int(h * 0.84)),
             (x + int(w * 0.55), y + int(h * 0.66)),
             (x + w, y + int(h * 0.86)), (x + w, y + h)], (64, 118, 70))
    # parliament block
    cv.fill(232, 228, 214, x + int(w * 0.52), y + int(h * 0.34),
            int(w * 0.40), int(h * 0.42))
    cv.fill(70, 74, 80, x + int(w * 0.52), y + int(h * 0.34),
            int(w * 0.40), 8)
    for i in range(5):
        cv.fill(52, 58, 66, x + int(w * 0.55) + i * 22,
                y + int(h * 0.44), 10, int(h * 0.26))
    # ballot box
    bx, by = x + int(w * 0.10), y + int(h * 0.52)
    cv.fill(166, 30, 30, bx, by, 64, 44)
    cv.fill(120, 20, 20, bx, by, 64, 8)
    cv.text('VOTE', bx + 8, by + 18, 2, (255, 255, 255), bold=True)
    # ballot slip going in
    cv.poly([(bx + 40, by - 22), (bx + 58, by - 26), (bx + 56, by - 4),
             (bx + 38, by)], (255, 253, 247))
    cv.line(bx + 44, by - 18, bx + 52, by - 8, INK_SOFT, 1)


def scene_boj(cv, x, y, w, h):
    """A rising rate chart with a yen mark: Japan's central bank."""
    cv.fill(238, 236, 228, x, y, w, h)
    # grid
    for gy in range(y + 14, y + h - 14, 18):
        cv.hline(x + 10, gy, w - 20, (206, 200, 186), 1)
    # bars rising to 1.5
    base = y + h - 16
    vals = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5)
    bw = (w - 40) // len(vals)
    for i, v in enumerate(vals):
        bh = int((v / 1.6) * (h - 40))
        col = RED if i == len(vals) - 1 else (52, 90, 130)
        cv.fill(col[0], col[1], col[2], x + 20 + i * bw, base - bh,
                bw - 6, bh)
    cv.text('1.5%', x + 20, y + 8, 2, RED, bold=True)
    cv.text('BOJ', x + w - 52, y + 8, 2, INK, bold=True)


def scene_mnf(cv, x, y, w, h):
    """Monday night under the lights: stadium, field, football."""
    cv.vgrad(x, y, w, h, (24, 34, 58), (52, 66, 96))
    # floodlights
    for lx in (x + 24, x + w - 24):
        cv.line(lx, y + 8, lx, y + 26, (200, 204, 210), 3)
        cv.circle(lx, y + 12, 7, (255, 244, 190))
        cv.circle(lx, y + 12, 3, (255, 255, 240))
    # stands
    cv.fill(70, 76, 92, x, y + int(h * 0.34), w, int(h * 0.20))
    for i in range(14):
        cv.circle(x + 12 + i * 22, y + int(h * 0.42), 3,
                  (214, 164, 60) if i % 3 else (240, 240, 236))
    # field
    cv.fill(52, 128, 72, x, y + int(h * 0.54), w, h - int(h * 0.54))
    for i in range(5):
        cv.hline(x, y + int(h * 0.54) + 8 + i * 14, w, (120, 190, 130), 2)
    # football: a brown ellipse with a white lace
    fx, fy = x + w // 2, y + int(h * 0.76)
    pts = []
    for k in range(25):
        a = 2 * math.pi * k / 24
        pts.append((fx + int(24 * math.cos(a)),
                    fy + int(9 * math.sin(a))))
    cv.poly(pts, (122, 74, 38))
    cv.hline(fx - 10, fy - 1, 20, (240, 236, 224), 2)
    for lx in range(fx - 8, fx + 10, 5):
        cv.vline(lx, fy - 4, 7, (240, 236, 224), 1)

# ---------------------------------------------------------------------------
# Stories. Verified 6-7 Dec 2026 against live sources (see README.md for
# the full verification record). Every story is dated Monday 7 December
# 2026: either published in a 7-Dec-dated roundup/briefing or an event
# occurring on 7 December itself. The lead's proclamation was signed
# 4 Dec and is labelled with its true date.
# ---------------------------------------------------------------------------

LEAD = {
    'kicker': 'LEAD STORY',
    'headline': ['PEARL HARBOR,', '85 YEARS ON'],
    'deck': ('President Trump proclaims a day of remembrance as America '
             'marks 85 years since the 1941 attack.'),
    'fact': ('More than 2,400 souls were lost on 7 December 1941; '
             'flags fly at half-staff.'),
    'source': 'White House proclamation, 4 Dec; observed 7 Dec 2026',
    'scene': scene_pearl,
}

CARDS = [
    {'headline': 'ISRAEL HITS TOP HAMAS FIGURE',
     'fact': 'Israel says it targeted a top Hamas militant in a Gaza strike.',
     'source': 'Daily Jagran, 7 Dec 2026',
     'scene': scene_gaza},
    {'headline': 'HOUTHI MISSILE HITS PORT',
     'fact': 'Saudi Arabia reports a Houthi missile targeted a Red Sea port.',
     'source': 'Studmentor, 7 Dec 2026',
     'scene': scene_redsea},
    {'headline': 'MI6 CHIEF WARNS OF AI PERIL',
     'fact': "MI6 chief warns of AI cyber risks; Russia war 'not inexorable'.",
     'source': 'Daily Jagran, 7 Dec 2026',
     'scene': scene_mi6},
    {'headline': 'NZ RECOUNT: LABOUR WINS',
     'fact': 'Labour wins a second recount; Luxon takes finance from 9 Dec.',
     'source': 'Jagran Josh, 7 Dec 2026',
     'scene': scene_nz},
    {'headline': 'BANK OF JAPAN EYES 1.5% RATE',
     'fact': 'Bank of Japan reportedly plans a rise to 1.5% at its 17-18 Dec meeting.',
     'source': 'Jagran Josh, 7 Dec 2026',
     'scene': scene_boj},
    {'headline': 'COWBOYS VISIT SEAHAWKS',
     'fact': 'Dallas, 5-7, visits the defending champions, 8:15 p.m. ET on ESPN.',
     'source': 'USA Today, 7 Dec 2026',
     'scene': scene_mnf},
]

BRIEFS = [
    'RBI LIFTS REPO RATE TO 6% - 50bp rise to fight inflation. Jagran Josh',
    'INDIA U-19 WOMEN WIN 5-0 - T20 whitewash sealed in Surat. Jagran Josh',
    'SRI LANKA ARRESTS 120 IN SCAM SWOOP - Chinese-backed network hit. Jagran',
    'BERLIN: KLINGBEIL HOSTS EU MINISTERS - 13:30 GMT talks. Reuters',
    'MINANG EVACUEES FLY HOME - First 71 leave Papua today. Lensa Hukum',
    'CANADA WINS CONCACAF TITLE - Third crown sealed 3-1 over Jamaica. Jagran',
]

TICKER = 'RBI 6% (+50bp) | BOJ eyes 1.5% | FPI Rs 12,733 cr | NYSE Arca 23-hour'
FOOTER = 'Every story is dated Monday 7 December 2026 (UTC). Sources named on each story.'

M = 24            # outer margin
CW = W - 2 * M    # content width = 976


def draw_masthead(cv):
    name = 'THE MONDAY GLOBE'
    nw = cv.text_w(name, 7)
    cv.text(name, (W - nw) // 2, 16, 7, INK, bold=True)
    cv.text('MONDAY, 7 DECEMBER 2026', M, 72, 3, RED, bold=True)
    tag = 'ONE PAGE - ONE DAY'
    cv.text(tag, W - M - cv.text_w(tag, 2), 76, 2, INK_SOFT)
    cv.hline(M, 100, CW, RULE, 3)
    cv.text('MARKETS', M, 108, 2, RED, bold=True)
    cv.text(TICKER, M + cv.text_w('MARKETS ', 2) + 8, 108, 2, INK)
    cv.hline(M, 130, CW, RULE, 1)


def draw_lead(cv):
    y0 = 138
    tx, tw = M, 640
    cv.text(LEAD['kicker'], tx, y0 + 4, 2, RED, bold=True)
    hy = y0 + 26
    for line in LEAD['headline']:
        cv.text(line, tx, hy, 5, INK, bold=True)
        hy += 39
    dy = hy + 6
    dy = cv.para(LEAD['deck'], tx, dy, 2, INK, tw, lh=18)
    dy = cv.para(LEAD['fact'], tx, dy + 4, 2, INK_SOFT, tw, lh=18)
    cv.text(LEAD['source'], tx, dy + 6, 2, INK_SOFT)
    # illustration, right of the text
    ix, iy, iw, ih = 676, y0 + 4, 324, 208
    cv.rect(ix - 2, iy - 2, iw + 4, ih + 4, INK, 1)
    LEAD['scene'](cv, ix, iy, iw, ih)
    cv.hline(M, 352, CW, RULE, 1)


def draw_cards(cv):
    col_w, gap = 314, 12
    rows = [(360, CARDS[0:3]), (604, CARDS[3:6])]
    for y0, trio in rows:
        for i, card in enumerate(trio):
            x = M + i * (col_w + gap)
            cv.fill(CARD_BG[0], CARD_BG[1], CARD_BG[2], x, y0, col_w, 236)
            cv.rect(x, y0, col_w, 236, INK, 1)
            sx, sy, sw, sh = x + 6, y0 + 6, col_w - 12, 76
            cv.rect(sx - 1, sy - 1, sw + 2, sh + 2, INK, 1)
            card['scene'](cv, sx, sy, sw, sh)
            hy = y0 + 90
            for line in cv.wrap(card['headline'], 3, col_w - 12)[:2]:
                cv.text(line, x + 6, hy, 3, INK, bold=True)
                hy += 25
            fy = hy + 2
            for line in cv.wrap(card['fact'], 2, col_w - 12)[:3]:
                cv.text(line, x + 6, fy, 2, INK)
                fy += 18
            cv.text(card['source'], x + 6, y0 + 210, 2, INK_SOFT)


def draw_briefs(cv):
    y0 = 848
    cv.text('ALSO TODAY', M, y0, 2, RED, bold=True)
    cv.hline(M, y0 + 20, CW, RULE, 1)
    by = y0 + 28
    col_w = (CW - 24) // 2
    for i, brief in enumerate(BRIEFS):
        col = i % 2
        row = i // 2
        bx = M + col * (col_w + 24)
        yy = by + row * 33
        lines = cv.wrap(brief, 2, col_w - 14)
        cv.text('\u2022', bx, yy, 2, RED, bold=True)
        ly = yy
        for line in lines[:2]:
            cv.text(line, bx + 12, ly, 2, INK)
            ly += 16


def draw_footer(cv):
    cv.hline(M, 980, CW, RULE, 1)
    cv.text(FOOTER, M, 986, 2, INK_SOFT)


def build():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    draw_lead(cv)
    draw_cards(cv)
    draw_briefs(cv)
    draw_footer(cv)
    return cv


def main():
    out_dir = os.environ.get('OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, 'entry.png')
    size = write_png(build(), path)
    print('wrote %s (%d bytes, 1024x1024)' % (path, size))
    return 0


if __name__ == '__main__':
    sys.exit(main())
