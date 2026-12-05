#!/usr/bin/env python3
"""The Day's News - Saturday 5 December 2026.

A pure-standard-library program that draws one newspaper front page
summing up the day's world news and writes it to entry.png.

Layout (my own): light paper, centred nameplate with a red date rule,
lead story on the left with a drawn scene on the right, a numbered
2x2 grid of the day's other top stories, and a navy "ALSO IN THE NEWS"
footer band. Text is rendered with a hand-built 5x7 bitmap font, and
the PNG is encoded by hand with zlib, so the output is byte-identical
on every run and needs nothing beyond Python's standard library.
"""

import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (247, 243, 234)
INK = (22, 22, 22)
RED = (178, 34, 34)
NAVY = (18, 34, 58)
NAVY_DARK = (13, 24, 42)
GOLD = (201, 162, 39)
GREY = (90, 92, 96)

# ---------------------------------------------------------------- font
# Hand-built 5x7 bitmap font, one row per string, "1" = ink.
# Only the characters the copy uses: A-Z, 0-9 and . , : ; ' - $ % ( ) / ! ?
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
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "$": ("00100", "01111", "10101", "01110", "00101", "11110", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
}

# ---------------------------------------------------------------- canvas
class Sheet:
    """A plain RGB canvas held as one bytearray."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)
        for i in range(0, len(self.buf), 3):
            self.buf[i] = bg[0]
            self.buf[i + 1] = bg[1]
            self.buf[i + 2] = bg[2]

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i] = rgb[0]
            self.buf[i + 1] = rgb[1]
            self.buf[i + 2] = rgb[2]

    def rect(self, x, y, w, h, rgb):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i] = rgb[0]
                self.buf[i + 1] = rgb[1]
                self.buf[i + 2] = rgb[2]

    def hline(self, x, y, w, rgb):
        self.rect(x, y, w, 1, rgb)

    def vline(self, x, y, h, rgb):
        self.rect(x, y, 1, h, rgb)

    def line(self, x0, y0, x1, y1, rgb):
        """Bresenham line, one pixel wide."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, rgb)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def thick_line(self, x0, y0, x1, y1, width, rgb):
        """A line drawn by stamping discs along its path."""
        r = max(1, width // 2)
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.disc(x0, y0, r, rgb)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, rgb):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - dx, cy + dy, 2 * dx + 1, 1, rgb)

    def half_disc(self, cx, cy, r, rgb):
        """Upper half of a filled disc (a dome)."""
        for dy in range(-r, 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - dx, cy + dy, 2 * dx + 1, 1, rgb)

    def poly(self, points, rgb):
        """Scanline fill of a simple polygon."""
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    x = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                    xs.append(x)
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(int(xs[i]), y, max(1, int(xs[i + 1]) - int(xs[i])), 1, rgb)

    def star(self, cx, cy, r_out, r_in, points, rgb):
        import math
        pts = []
        for i in range(points * 2):
            r = r_out if i % 2 == 0 else r_in
            a = math.pi * i / points - math.pi / 2
            pts.append((int(cx + r * math.cos(a)), int(cy + r * math.sin(a))))
        self.poly(pts, rgb)

    # -- text ------------------------------------------------------
    def glyph(self, x, y, ch, s, rgb, bold=False):
        rows = FONT.get(ch)
        if rows is None:
            return
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == "1":
                    self.rect(x + c * s, y + r * s, s, s, rgb)
                    if bold:
                        self.rect(x + c * s + 1, y + r * s, s, s, rgb)

    def draw_text(self, x, y, txt, s, rgb, bold=False):
        step = 6 * s + (1 if bold else 0)
        cx = x
        for ch in txt:
            if ch != " ":
                self.glyph(cx, y, ch, s, rgb, bold)
            cx += step
        return cx - x - (step - 6 * s)

    def text_w(self, txt, s, bold=False):
        step = 6 * s + (1 if bold else 0)
        if not txt:
            return 0
        return len(txt) * step - (step - 6 * s)

    def wrap(self, txt, max_chars):
        """Greedy word wrap into lines of at most max_chars characters."""
        lines = []
        for word in txt.split(" "):
            if not lines:
                lines.append(word)
                continue
            if len(lines[-1]) + 1 + len(word) <= max_chars:
                lines[-1] += " " + word
            else:
                lines.append(word)
        return lines

    def para(self, x, y, txt, s, rgb, max_w, leading, bold=False):
        """Draw a wrapped paragraph; returns the y just below it."""
        max_chars = max(1, max_w // (6 * s + (1 if bold else 0)))
        cy = y
        for line in self.wrap(txt, max_chars):
            self.draw_text(x, cy, line, s, rgb, bold)
            cy += leading
        return cy


# ---------------------------------------------------------------- png
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def png_bytes(sheet):
    raw = bytearray()
    for y in range(sheet.h):
        raw.append(0)
        raw += sheet.buf[y * sheet.w * 3:(y + 1) * sheet.w * 3]
    ihdr = struct.pack(">IIBBBBB", sheet.w, sheet.h, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + _chunk(b"IEND", b"")
    )


# ---------------------------------------------------------------- stories
DATE_LINE = "SATURDAY, 5 DECEMBER 2026"
LEAD_KICKER = "MARKETS - CRYPTO"
LEAD_HEADLINE = "BITCOIN CRASHES BELOW $50,000"
LEAD_DECK = (
    "QUANTUM-COMPUTING FEARS TRIGGER A CRYPTO SELL-OFF; BITCOIN FALLS "
    "BELOW $50,000 FOR THE FIRST TIME SINCE AUGUST 2024, ITS LOWEST IN "
    "OVER TWO YEARS."
)
LEAD_CAPTION = "BITCOIN'S FALL BELOW $50,000"

GRID = [
    ("01", "CHIPS",
     "NVIDIA MISSES FILING DEADLINE",
     "NVIDIA MISSES ITS QUARTERLY FILING DEADLINE ON WEAK CONTROLS AS "
     "A PROBE DEEPENS."),
    ("02", "UKRAINE",
     "KYIV HIT OVERNIGHT",
     "MISSILES HIT KYIV OVERNIGHT, DAMAGING THE PUBLIC BROADCASTER'S "
     "HQ; TWO KILLED."),
    ("03", "WASHINGTON",
     "BOLTON SENTENCED TO SIX MONTHS",
     "EX-TRUMP ADVISER JOHN BOLTON GETS SIX MONTHS IN PRISON FOR "
     "MISHANDLING SECRETS."),
    ("04", "GERMANY",
     "GERMANY PASSES SERVICE LAW",
     "BUNDESTAG APPROVES A SERVICE LAW; 18-YEAR-OLDS FACE A "
     "QUESTIONNAIRE, DRAFT POSSIBLE."),
]

FOOTER = [
    ("SEOUL NUCLEAR SUBS", "US NOD SPEEDS SUB PUSH"),
    ("CONGO FIGHTING RESUMES", "REBELS ADVANCE ON UVIRA"),
    ("IRGC MISSILE DRILLS", "IRAN RUNS NATIONWIDE DRILLS"),
    ("HEZBOLLAH PROTESTS", "FOURTH DAY OF RAGE"),
    ("ITALY STRIKE", "TRAINS, FLIGHTS HALTED"),
    ("KIM RETURNS FROM CHINA", "KIM HOME AFTER STATE VISIT"),
]

MX = 28  # side margin


# ---------------------------------------------------------------- drawing
def draw_masthead(sh):
    sh.draw_text(
        (W - sh.text_w("ONE DAY - ONE IMAGE - THE WORLD IN BRIEF", 2)) // 2,
        22, "ONE DAY - ONE IMAGE - THE WORLD IN BRIEF", 2, GREY)
    name = "THE DAY'S NEWS"
    sh.draw_text((W - sh.text_w(name, 9, bold=True)) // 2, 44, name, 9, INK, bold=True)
    sh.draw_text(MX, 118, "WORLD EDITION", 2, GREY)
    right = "SINGLE-DAY EDITION"
    sh.draw_text(W - MX - sh.text_w(right, 2), 118, right, 2, GREY)
    sh.draw_text(
        (W - sh.text_w(DATE_LINE, 3, bold=True)) // 2,
        116, DATE_LINE, 3, RED, bold=True)
    sh.rect(MX, 146, W - 2 * MX, 3, RED)
    sh.rect(MX, 152, W - 2 * MX, 1, INK)


def draw_lead_scene(sh, ox, oy):
    """Bitcoin's fall: a gold coin over a red chart breaking $50,000."""
    w, h = 367, 264
    sh.rect(ox, oy, w, h, NAVY_DARK)
    for gx in range(23, w, 46):
        sh.vline(ox + gx, oy, h, (34, 48, 72))
    for gy in range(22, h, 44):
        sh.hline(ox, oy + gy, w, (34, 48, 72))
    # gold coin with a B, top right
    sh.disc(ox + 308, oy + 42, 32, (201, 162, 39))
    sh.disc(ox + 308, oy + 42, 26, (232, 190, 60))
    sh.glyph(ox + 308 - 15, oy + 42 - 21, "B", 6, (120, 90, 10), bold=True)
    sh.rect(ox + 300, oy + 42 - 26, 4, 52, (120, 90, 10))
    sh.rect(ox + 316, oy + 42 - 26, 4, 52, (120, 90, 10))
    # the $50,000 level, dashed gold
    sh.draw_text(ox + 16, oy + 172, "$50,000", 3, GOLD, bold=True)
    dx = ox + 16
    while dx < ox + 351:
        sh.hline(dx, oy + 200, min(10, ox + 351 - dx), GOLD)
        dx += 16
    # the falling chart, crossing the level near the end
    pts = [(20, 140), (66, 148), (112, 142), (158, 168),
           (204, 184), (250, 214), (296, 236), (340, 250)]
    for i in range(len(pts) - 1):
        sh.thick_line(ox + pts[i][0], oy + pts[i][1],
                      ox + pts[i + 1][0], oy + pts[i + 1][1], 5, (214, 69, 32))
    for px, py in pts:
        sh.disc(ox + px, oy + py, 5, (247, 243, 234))
    sh.poly([(ox + 330, oy + 232), (ox + 356, oy + 236), (ox + 344, oy + 262)],
            (214, 69, 32))
    # caption bar
    sh.rect(ox, oy + h, w, 34, INK)
    cap = LEAD_CAPTION
    sh.draw_text(ox + (w - sh.text_w(cap, 2)) // 2, oy + h + 10, cap, 2,
                 (247, 243, 234))


def draw_lead(sh):
    tx = MX
    tw = 589
    sh.draw_text(tx, 176, LEAD_KICKER, 2, RED, bold=True)
    y = sh.para(tx, 202, LEAD_HEADLINE, 5, INK, tw, 43, bold=True)
    sh.para(tx, y + 14, LEAD_DECK, 2, INK, tw, 18)
    draw_lead_scene(sh, 629, 176)
    sh.rect(MX, 500, W - 2 * MX, 1, INK)


def draw_icon_chip(sh, ox, oy):
    sh.rect(ox, oy, 128, 128, (217, 234, 211))
    for px in (44, 60, 76):
        sh.rect(ox + px, oy + 24, 8, 10, GOLD)
        sh.rect(ox + px, oy + 94, 8, 10, GOLD)
    for py in (44, 60, 76):
        sh.rect(ox + 24, oy + py, 10, 8, GOLD)
        sh.rect(ox + 94, oy + py, 10, 8, GOLD)
    sh.rect(ox + 34, oy + 34, 60, 60, (26, 26, 26))
    ai = "AI"
    sh.draw_text(ox + 64 - sh.text_w(ai, 3) // 2, oy + 64 - 10, ai, 3,
                 (247, 243, 234), bold=True)


def draw_icon_fire(sh, ox, oy):
    sh.rect(ox, oy, 128, 128, (223, 232, 242))
    sh.rect(ox + 14, oy + 60, 26, 68, (51, 65, 92))
    sh.rect(ox + 46, oy + 40, 30, 88, (51, 65, 92))
    sh.rect(ox + 82, oy + 70, 22, 58, (51, 65, 92))
    sh.poly([(ox + 88, oy + 58), (ox + 96, oy + 30), (ox + 102, oy + 44),
             (ox + 108, oy + 22), (ox + 114, oy + 42), (ox + 120, oy + 58)],
            (232, 120, 40))
    sh.poly([(ox + 96, oy + 58), (ox + 100, oy + 42), (ox + 106, oy + 50),
             (ox + 110, oy + 58)], (240, 180, 60))


def draw_icon_court(sh, ox, oy):
    sh.rect(ox, oy, 128, 128, (232, 226, 212))
    sh.poly([(ox + 24, oy + 52), (ox + 104, oy + 52), (ox + 64, oy + 28)],
            (107, 91, 62))
    for cx in (32, 59, 86):
        sh.rect(ox + cx, oy + 56, 10, 52, (247, 243, 234))
    sh.rect(ox + 24, oy + 108, 80, 8, (107, 91, 62))


def draw_icon_stripes(sh, ox, oy):
    sh.rect(ox, oy, 128, 128, PAPER)
    sh.rect(ox + 14, oy + 30, 100, 66, INK)
    sh.rect(ox + 15, oy + 31, 98, 20, (0, 0, 0))
    sh.rect(ox + 15, oy + 51, 98, 21, (206, 17, 38))
    sh.rect(ox + 15, oy + 72, 98, 20, (252, 209, 22))


ICONS = [draw_icon_chip, draw_icon_fire, draw_icon_court, draw_icon_stripes]


def draw_grid(sh):
    sh.draw_text(MX, 518, "THE DAY'S OTHER TOP STORIES", 3, INK, bold=True)
    sh.rect(MX, 544, W - 2 * MX, 1, INK)
    col_w = 476
    row_h = 154
    for i, (num, kicker, headline, deck) in enumerate(GRID):
        cx = MX + (i % 2) * (col_w + 16)
        cy = 556 + (i // 2) * (row_h + 4)
        ICONS[i](sh, cx, cy + 2)
        tx = cx + 140
        tw = 336
        sh.draw_text(tx, cy, num + " " + kicker, 2, RED, bold=True)
        y = sh.para(tx, cy + 20, headline, 3, INK, tw, 26, bold=True)
        sh.para(tx, y + 6, deck, 2, (60, 60, 60), tw, 18)


def draw_footer(sh):
    sh.rect(0, 876, W, 124, NAVY)
    sh.draw_text(MX, 890, "ALSO IN THE NEWS", 2, GOLD, bold=True)
    for i, (title, sub) in enumerate(FOOTER):
        col = i % 3
        row = i // 3
        x = MX + col * 322
        y = 918 + row * 44
        sh.draw_text(x, y, title, 2, (247, 243, 234), bold=True)
        sh.draw_text(x, y + 18, sub, 2, (185, 196, 214))


def build():
    sh = Sheet(W, H, PAPER)
    draw_masthead(sh)
    draw_lead(sh)
    draw_grid(sh)
    draw_footer(sh)
    return sh


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(outdir, exist_ok=True)
    data = png_bytes(build())
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
