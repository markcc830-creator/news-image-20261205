#!/usr/bin/env python3
"""Draw the 5 December 2026 world-news front page (1024x1024 PNG).

Fresh code written for the news-image-20261205 bounty. Every headline
below was verified against real reporting first published on 5 December
2026 (WSJ/Reuters/CNN, Times Now, Manila Times, AP/AFP wires).
Note: built early on 5 Dec (02:30 UTC), so it covers the day's news as
reported by then; the entry can be re-submitted before the deadline if
the day produces a bigger story.
Run: python3 draw_news_image.py  -> writes entry.png next to this script.
Deterministic: no network, no clock, no randomness; same bytes every run.
"""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
PAPER = (246, 241, 231)
INK = (22, 22, 22)
NAVY = (20, 48, 74)
NAVY2 = (31, 78, 121)
DARK = (12, 24, 38)
RED = (180, 35, 24)
GOLD = (201, 162, 39)
GREY = (90, 90, 90)
WHITE = (255, 255, 255)
GREEN = (46, 160, 90)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


F_TITLE = font("DejaVuSans-Bold.ttf", 58)
F_DATE = font("DejaVuSans-Bold.ttf", 36)
F_KICK = font("DejaVuSans-Bold.ttf", 24)
F_HEAD = font("DejaVuSans-Bold.ttf", 40)
F_HEAD_SM = font("DejaVuSans-Bold.ttf", 33)
F_DECK = font("DejaVuSans.ttf", 26)
F_DECK_SM = font("DejaVuSans.ttf", 24)
F_CAP = font("DejaVuSans-Bold.ttf", 22)
F_FOOT = font("DejaVuSans.ttf", 21)

img = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(img)


def wrap(text, fnt, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_block(x, y, max_w, lines, fnt, fill=INK, leading=None):
    if leading is None:
        leading = int(fnt.size * 1.22)
    for ln in lines:
        d.text((x, y), ln, font=fnt, fill=fill)
        y += leading
    return y


# ---------- masthead ----------
d.rectangle([0, 0, W, 140], fill=NAVY)
d.text((32, 18), "THE DAY IN ONE IMAGE", font=F_TITLE, fill=WHITE)
d.text((32, 84), "Saturday, 5 December 2026", font=F_DATE, fill=GOLD)
d.rectangle([0, 140, W, 146], fill=GOLD)

# ---------- lead visual: bitcoin crashes through $50,000 ----------
VX, VY, VW, VH = 32, 160, 960, 240
d.rectangle([VX, VY, VX + VW, VY + VH], fill=DARK)
# chart grid
for gy in range(VY + 30, VY + VH - 34, 42):
    d.line([VX + 20, gy, VX + VW - 20, gy], fill=(40, 60, 84), width=1)
for gx in range(VX + 60, VX + VW - 20, 120):
    d.line([gx, VY + 20, gx, VY + VH - 40], fill=(40, 60, 84), width=1)
# $50,000 level line (dashed) with label
ly = VY + 120
for dx in range(VX + 20, VX + VW - 20, 18):
    d.line([dx, ly, dx + 10, ly], fill=GOLD, width=3)
d.text((VX + 24, ly - 30), "$50,000", font=F_CAP, fill=GOLD)
# plunging price line: high top-left, breaks the level, ends low right
pts = [(VX + 40, VY + 42), (VX + 180, VY + 55), (VX + 320, VY + 48),
       (VX + 450, VY + 78), (VX + 560, VY + 96), (VX + 640, VY + 128),
       (VX + 760, VY + 158), (VX + 880, VY + 185), (VX + 930, VY + 192)]
d.line(pts, fill=RED, width=6, joint="curve")
for px, py in pts:
    d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=WHITE)
# big down arrow at the end
d.polygon([(VX + 905, VY + 150), (VX + 955, VY + 150), (VX + 930, VY + 196)],
          fill=RED)
# caption bar
d.rectangle([VX, VY + VH - 34, VX + VW, VY + VH], fill=(0, 0, 0))
d.text((VX + 14, VY + VH - 29),
       "BITCOIN  —  BELOW $50,000 FOR THE FIRST TIME IN THREE YEARS",
       font=F_CAP, fill=WHITE)

# ---------- lead headline ----------
y = 416
d.text((32, y), "CRYPTO", font=F_KICK, fill=RED)
y = text_block(32, y + 32, 960,
               wrap("Bitcoin crashes below $50,000",
                    F_HEAD, 960), F_HEAD)
y = text_block(32, y + 6, 960,
               wrap("Quantum-computing fears trigger a crypto sell-off; "
                    "bitcoin falls below $50,000 for the first time in "
                    "three years.",
                    F_DECK, 960), F_DECK)
d.line([32, y + 12, W - 32, y + 12], fill=GREY, width=2)

# ---------- 2x2 story grid ----------
stories = [
    ("NVIDIA", "Nvidia can\u2019t file",
     "Nvidia tells the SEC it cannot file its quarterly report."),
    ("UKRAINE", "Kyiv hit overnight",
     "Russian missiles and drones hit Kyiv overnight; one killed."),
    ("UNITED STATES", "Bolton gets 6 months",
     "Ex-Trump adviser John Bolton gets six months in prison."),
    ("GERMANY", "Germany votes for service",
     "Bundestag passes a military service law; conscription possible."),
]
gx0, gy0 = 32, y + 30
col_w, row_h = 472, 148
for i, (kick, head, deck) in enumerate(stories):
    x = gx0 + (i % 2) * (col_w + 16)
    yy = gy0 + (i // 2) * row_h
    d.text((x, yy), kick, font=F_KICK, fill=RED)
    d.text((x, yy + 30), head, font=F_HEAD_SM, fill=INK)
    text_block(x, yy + 72, col_w, wrap(deck, F_DECK_SM, col_w), F_DECK_SM,
               leading=29)

# ---------- footer strip ----------
fy = 954
d.rectangle([0, fy, W, H], fill=NAVY)
foot = ("ALSO  \u2022  Seoul to get nuclear subs  \u2022  Congo fighting "
        "resumes after peace treaty  \u2022  IRGC missile drills  \u2022  "
        "Hezbollah protests in Lebanon  \u2022  Italy strike  \u2022  Kim "
        "returns from China")
text_block(32, fy + 9, 960, wrap(foot, F_FOOT, 960), F_FOOT, fill=WHITE,
           leading=26)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
img.save(out, "PNG", optimize=True)
print(f"wrote {out} ({os.path.getsize(out)} bytes, {img.size})")
