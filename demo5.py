#!/usr/bin/env python3
"""Demo 5 pro Waveshare RGB-Matrix 64x64: vanocni pribeh.

Sceny (dokola):
  1. MERRY CHRISTMAS
  2. Santa na sanich leti nad zasnezenou vesnici
  3. Santa vylezi z krbu
  4. Santa pokladá darek pod stromecek a odchazi
  5. Rano prichazi chlapec a objevi darek
  6. Rozbalovani darku
  7. V krabici je auticko!
  8. Chlapec si s autickem hraje
  9. THE END

Spusteni na Raspberry Pi:
    sudo python3 demo5.py
    sudo python3 demo5.py --scene 6      # jen od sceny 6 (pro ladeni)
"""
import argparse
import math
import random
import time

from PIL import Image, ImageDraw

SIZE = 64

# --- NASTAVENI (da se prepsat parametrem z prikazove radky) ---
GPIO_MAPPING = "regular"
SLOWDOWN_GPIO = 2
BRIGHTNESS = 60
ROWS = 64
COLS = 64
CHAIN = 1
NO_HARDWARE_PULSE = True

FADE = 0.6                # delka prolnuti mezi scenami (s)

# --- Barvy ---
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
SNOW = (220, 235, 255)
RED = (220, 20, 30)
DARK_RED = (130, 10, 20)
GREEN = (20, 160, 50)
DARK_GREEN = (8, 95, 35)
GOLD = (255, 200, 30)
YELLOW = (255, 240, 90)
SKIN = (240, 180, 140)
BROWN = (140, 80, 30)
DARK_BROWN = (80, 42, 15)
BLUE = (40, 100, 230)
LIGHT_BLUE = (120, 190, 255)

# --- Pismo 5x7 ---
FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "11001", "10101", "10011", "10011", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    " ": ["00000"] * 7,
}


def draw_text(d, text, y, colors, scale=1, wave=0.0, t=0.0):
    """Vycentrovany text; kazde pismeno muze mit jinou barvu a vlnit se."""
    adv = 6 * scale
    x = (SIZE - (len(text) * adv - scale)) // 2
    for i, ch in enumerate(text):
        dy = int(round(math.sin(t * 5 + i * 0.8) * wave))
        color = colors[i % len(colors)]
        for gy, row in enumerate(FONT[ch]):
            for gx, bit in enumerate(row):
                if bit == "1":
                    px, py = x + i * adv + gx * scale, y + dy + gy * scale
                    d.rectangle([px + 1, py + 1, px + scale, py + scale], fill=BLACK)
                    d.rectangle([px, py, px + scale - 1, py + scale - 1], fill=color)


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def lerp(a, b, k):
    return a + (b - a) * clamp(k)


def gradient(top, bottom):
    img = Image.new("RGB", (SIZE, SIZE))
    d = ImageDraw.Draw(img)
    for y in range(SIZE):
        k = y / (SIZE - 1)
        d.line([(0, y), (SIZE, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * k) for i in range(3)))
    return img


def draw_snow(d, t, count=30, ymax=SIZE):
    for i in range(count):
        speed = 5 + (i * 7) % 9
        x = int((i * 37 + math.sin(t * 1.3 + i) * 3) % SIZE)
        y = int((i * 23 + t * speed) % ymax)
        d.point((x, y), fill=SNOW if i % 3 else (150, 175, 220))


def draw_stars(d, t, count=22, ymax=34):
    for i in range(count):
        x, y = (i * 29 + 5) % SIZE, (i * 17 + 3) % ymax
        b = int(110 + 140 * abs(math.sin(t * 2 + i * 1.7)))
        d.point((x, y), fill=(b, b, int(b * 0.8)))


def draw_sparkle(d, x, y, r, color=YELLOW):
    d.line([(x - r, y), (x + r, y)], fill=color)
    d.line([(x, y - r), (x, y + r)], fill=color)
    d.point((x, y), fill=WHITE)


def draw_pine(d, x, base, h):
    """Maly zasnezeny smrk."""
    d.rectangle([x - 1, base - 2, x, base], fill=DARK_BROWN)
    for i in range(3):
        top = base - h + i * (h // 4)
        w = 2 + i * 2
        d.polygon([(x, top), (x - w, top + h // 2), (x + w, top + h // 2)], fill=DARK_GREEN)
        d.point([(x, top), (x - 1, top + 1)], fill=SNOW)


# ---------------------------------------------------------------- postavy

def draw_santa(d, x, feet, t, walking=False, face=1, bend=0, wave=False):
    """Santa; x = stred, feet = spodek bot, face = 1 doprava / -1 doleva."""
    x, feet = int(x), int(feet)
    step = int(t * 7) % 2 if walking else 0
    # boty a nohy
    for side, up in ((-3, step), (3, 1 - step if walking else 0)):
        d.rectangle([x + side - 1, feet - 5 - up, x + side + 1, feet - 2 - up], fill=DARK_RED)
        d.rectangle([x + side - 2 + face, feet - 1 - up, x + side + 1 + face, feet - up], fill=(30, 30, 35))
    top = feet + bend
    # telo
    d.ellipse([x - 6, top - 15, x + 6, feet - 4], fill=RED)
    d.rectangle([x - 6, top - 8, x + 6, top - 7], fill=BLACK)
    d.rectangle([x - 1, top - 8, x + 1, top - 7], fill=GOLD)
    d.line([(x, top - 13), (x, top - 9)], fill=WHITE)
    hx = x + face * (bend // 2)
    # hlava, vousy, cepice
    d.rectangle([hx - 3, top - 19, hx + 3, top - 15], fill=SKIN)
    d.ellipse([hx - 4, top - 16, hx + 4, top - 10], fill=WHITE)
    d.point([(hx - 1 + face, top - 18), (hx + 1 + face, top - 18)], fill=BLACK)
    d.point((hx + face, top - 17), fill=(255, 110, 100))
    d.polygon([(hx - 4, top - 20), (hx + 4, top - 20), (hx - face * 5, top - 26)], fill=RED)
    d.rectangle([hx - 4, top - 21, hx + 4, top - 20], fill=WHITE)
    d.rectangle([hx - face * 6, top - 26, hx - face * 6 + 1, top - 25], fill=WHITE)
    # ruce
    if wave:
        wx = x + face * 9 + int(math.sin(t * 8) * 2)
        d.line([(x + face * 4, top - 12), (wx, top - 19)], fill=RED, width=2)
        d.rectangle([wx - 1, top - 21, wx + 1, top - 19], fill=WHITE)
    else:
        d.line([(x + face * 3, top - 12), (x + face * 8, top - 9 + bend)], fill=RED, width=2)
        d.rectangle([x + face * 8 - 1, top - 9 + bend, x + face * 8 + 1, top - 7 + bend], fill=WHITE)


def draw_boy(d, x, feet, t, walking=False, face=1, arms_up=False, happy=False):
    x, feet = int(x), int(feet)
    step = int(t * 8) % 2 if walking else 0
    pj, stripe = (50, 120, 240), (190, 225, 255)
    # nohy
    d.rectangle([x - 3, feet - 5, x - 1, feet - 1 - step], fill=pj)
    d.rectangle([x + 1, feet - 5, x + 3, feet - 1 - (1 - step if walking else 0)], fill=pj)
    d.line([(x - 4, feet - step), (x - 1, feet - step)], fill=RED)
    d.line([(x + 1, feet), (x + 4, feet)], fill=RED)
    # trup s pruhy
    d.rectangle([x - 3, feet - 11, x + 3, feet - 5], fill=pj)
    d.line([(x - 3, feet - 9), (x + 3, feet - 9)], fill=stripe)
    d.line([(x - 3, feet - 7), (x + 3, feet - 7)], fill=stripe)
    # ruce
    for s in (-1, 1):
        end = (x + s * 7, feet - 16) if arms_up else (x + s * 5, feet - 6)
        d.line([(x + s * 3, feet - 10), end], fill=pj, width=2)
        d.point(end, fill=SKIN)
    # hlava
    d.ellipse([x - 4, feet - 19, x + 4, feet - 11], fill=SKIN)
    d.chord([x - 5, feet - 21, x + 5, feet - 13], 180, 360, fill=(200, 120, 30))
    d.point((x + face * 4, feet - 16), fill=(200, 120, 30))
    d.point([(x - 2 + face, feet - 16), (x + 1 + face, feet - 16)], fill=BLACK)
    if happy:
        d.line([(x - 1 + face, feet - 13), (x + 1 + face, feet - 13)], fill=DARK_RED)
        d.point([(x - 2 + face, feet - 14), (x + 2 + face, feet - 14)], fill=DARK_RED)
    else:
        d.point((x + face, feet - 13), fill=DARK_RED)


def draw_gift(d, x, y, w=10, h=8):
    """Darek; (x, y) = levy horni roh krabice."""
    x, y = int(x), int(y)
    d.rectangle([x, y, x + w, y + h], fill=GREEN)
    d.rectangle([x, y, x + w, y + 2], fill=(50, 210, 80))
    d.rectangle([x + w // 2 - 1, y, x + w // 2, y + h], fill=RED)
    d.line([(x, y + h // 2 + 1), (x + w, y + h // 2 + 1)], fill=RED)
    d.polygon([(x + w // 2, y), (x + 1, y - 3), (x + 2, y)], fill=GOLD)
    d.polygon([(x + w // 2, y), (x + w - 1, y - 3), (x + w - 2, y)], fill=GOLD)


def draw_car(d, x, y, t, s=1):
    """Auticko; (x, y) = levy spodni roh, s = meritko. Delka 18*s."""
    def r(x0, y0, x1, y1, color):
        d.rectangle([x + x0 * s, y - y1 * s, x + x1 * s + s - 1, y - y0 * s + s - 1], fill=color)

    x, y = int(x), int(y)
    r(0, 2, 17, 5, RED)
    r(4, 6, 12, 9, RED)
    r(5, 6, 7, 8, LIGHT_BLUE)
    r(9, 6, 11, 8, LIGHT_BLUE)
    r(1, 4, 16, 4, WHITE)
    r(17, 4, 17, 5, YELLOW)
    r(0, 4, 0, 5, (255, 120, 0))
    spin = int(t * 10) % 4
    for wx in (4, 13):
        cx, cy = x + wx * s + s // 2, y - 2 * s + s // 2
        d.ellipse([cx - 2 * s - 1, cy - 2 * s - 1, cx + 2 * s + 1, cy + 2 * s + 1], fill=(35, 35, 40))
        d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=(190, 190, 200))
        ox, oy = ((1, 0), (0, 1), (-1, 0), (0, -1))[spin]
        d.point((cx + ox * s, cy + oy * s), fill=BLACK)


def draw_reindeer(d, x, y, t, lead=False):
    x, y = int(x), int(y)
    gallop = int(t * 8 + (1 if lead else 0)) % 2
    d.rectangle([x, y, x + 6, y + 3], fill=BROWN)
    d.point((x - 1, y), fill=WHITE)
    d.line([(x + 6, y), (x + 8, y - 3)], fill=BROWN, width=2)
    d.rectangle([x + 7, y - 4, x + 10, y - 2], fill=BROWN)
    d.line([(x + 7, y - 5), (x + 5, y - 8)], fill=(220, 180, 110))
    d.line([(x + 8, y - 5), (x + 9, y - 8)], fill=(220, 180, 110))
    d.point((x + 9, y - 4), fill=BLACK)
    if lead:
        d.rectangle([x + 11, y - 3, x + 12, y - 2], fill=(255, 20, 20))
    spread = 2 if gallop else 0
    d.line([(x + 1, y + 3), (x + 1 - spread, y + 6)], fill=DARK_BROWN)
    d.line([(x + 5, y + 3), (x + 5 + spread, y + 6)], fill=DARK_BROWN)


def draw_sleigh(d, x, y, t):
    """Sane se Santou a dvema soby, leti doprava. Sirka asi 44 px."""
    x, y = int(x), int(y)
    # pytel s darky
    d.ellipse([x, y - 5, x + 7, y + 3], fill=(150, 105, 55))
    d.rectangle([x + 2, y - 7, x + 4, y - 5], fill=GREEN)
    # santa
    d.rectangle([x + 7, y - 4, x + 11, y + 1], fill=RED)
    d.rectangle([x + 8, y - 7, x + 10, y - 5], fill=SKIN)
    d.rectangle([x + 8, y - 5, x + 11, y - 4], fill=WHITE)
    d.polygon([(x + 7, y - 8), (x + 11, y - 8), (x + 6, y - 11)], fill=RED)
    d.point((x + 5, y - 11), fill=WHITE)
    # korba a sanice
    d.polygon([(x - 1, y), (x + 5, y + 2), (x + 11, y + 1), (x + 14, y - 3),
               (x + 13, y + 5), (x + 1, y + 5)], fill=DARK_RED)
    d.line([(x + 1, y + 3), (x + 12, y + 3)], fill=GOLD)
    d.line([(x, y + 8), (x + 13, y + 8), (x + 16, y + 5)], fill=GOLD)
    d.line([(x + 3, y + 5), (x + 3, y + 8)], fill=GOLD)
    d.line([(x + 10, y + 5), (x + 10, y + 8)], fill=GOLD)
    # soby a opraty
    d.line([(x + 12, y - 2), (x + 40, y - 2)], fill=GOLD)
    draw_reindeer(d, x + 19, y - 1 + math.sin(t * 6) * 1, t)
    draw_reindeer(d, x + 32, y - 2 + math.sin(t * 6 + 1.5) * 1, t, lead=True)


# ---------------------------------------------------------------- pokoj

def draw_room(t, fire=1.0, day=False):
    """Obyvak: tapeta, okno, krb s puncochami, stromecek, podlaha."""
    img = Image.new("RGB", (SIZE, SIZE), (105, 55, 45) if day else (55, 18, 30))
    d = ImageDraw.Draw(img)
    for x in range(3, SIZE, 7):
        d.line([(x, 0), (x, 47)], fill=(125, 68, 52) if day else (70, 24, 38))
    # okno
    d.rectangle([27, 8, 39, 23], fill=(225, 190, 130))
    d.rectangle([28, 9, 38, 22], fill=(120, 195, 255) if day else (8, 14, 55))
    if day:
        d.ellipse([33, 10, 37, 14], fill=YELLOW)
    else:
        d.ellipse([33, 10, 37, 14], fill=(240, 240, 200))
        d.ellipse([35, 9, 39, 13], fill=(8, 14, 55))
    d.rectangle([28, 20, 38, 22], fill=SNOW)
    for i in range(7):
        d.point((29 + (i * 4) % 9, 9 + int((i * 5 + t * 6) % 12)), fill=WHITE)
    d.line([(33, 9), (33, 22)], fill=(225, 190, 130))
    d.line([(28, 16), (38, 16)], fill=(225, 190, 130))
    # podlaha a koberec
    d.rectangle([0, 48, 63, 63], fill=(120, 70, 30))
    for y in (52, 57, 62):
        d.line([(0, y), (63, y)], fill=(85, 48, 20))
    d.ellipse([14, 52, 52, 63], fill=(150, 25, 40), outline=GOLD)
    # krb
    d.rectangle([0, 0, 17, 22], fill=(110, 45, 35))              # komin
    d.rectangle([0, 24, 24, 48], fill=(165, 65, 45))
    for row, y in enumerate(range(3, 48, 4)):
        right = 24 if y > 24 else 17
        d.line([(0, y), (right, y)], fill=(90, 35, 28))
        for x in range((row % 2) * 3 + 2, right, 6):
            d.line([(x, y), (x, min(y + 3, 47))], fill=(90, 35, 28))
    d.rectangle([4, 30, 20, 48], fill=(12, 6, 5))                # otvor
    d.pieslice([4, 27, 20, 35], 180, 360, fill=(12, 6, 5))
    d.rectangle([0, 23, 26, 25], fill=(215, 170, 110))           # rimsa
    # puncochy
    for x, c in ((2, RED), (20, GREEN)):
        d.rectangle([x, 26, x + 2, 31], fill=c)
        d.rectangle([x, 31, x + 3, 32], fill=c)
        d.line([(x, 26), (x + 2, 26)], fill=WHITE)
    # svicky na rimse
    for x in (5, 11):
        d.rectangle([x, 19, x + 1, 22], fill=(240, 235, 210))
        d.point((x + int(t * 9 + x) % 2, 18), fill=YELLOW)
    # ohen
    d.line([(7, 47), (17, 47)], fill=DARK_BROWN, width=2)
    if fire > 0.02:
        for i in range(6):
            fx = 6 + i * 2 + (1 if i > 2 else 0)
            h = (5 + 4 * abs(math.sin(t * 7 + i * 2.1)) + (3 if i in (2, 3) else 0)) * fire
            d.polygon([(fx - 2, 46), (fx + 2, 46), (fx + math.sin(t * 11 + i), 46 - h)], fill=(255, 85, 0))
            d.line([(fx, 46), (fx, 46 - h * 0.5)], fill=YELLOW)
    # stromecek
    d.rectangle([50, 43, 54, 49], fill=DARK_BROWN)
    for top, bottom, half in ((7, 20, 7), (14, 29, 9), (22, 37, 11), (29, 45, 13)):
        d.polygon([(52, top), (52 - half, bottom), (52 + half, bottom)], fill=GREEN)
        d.line([(52 - half, bottom), (52 + half, bottom)], fill=DARK_GREEN)
    for i in range(10):                                           # girlanda
        d.point((44 + i * 2, 31 + i // 2), fill=GOLD)
        if i < 7:
            d.point((47 + i * 2, 19 + i // 2), fill=GOLD)
    baubles = [(52, 13), (49, 18), (55, 19), (47, 25), (53, 24), (58, 28), (45, 35),
               (51, 34), (57, 36), (42, 43), (49, 41), (55, 42), (61, 43)]
    colors = [RED, YELLOW, LIGHT_BLUE, (255, 60, 220)]
    for i, (bx, by) in enumerate(baubles):
        on = (int(t * 3) + i) % 3
        c = colors[i % 4] if on else tuple(v // 2 for v in colors[i % 4])
        d.rectangle([bx, by, bx + 1, by + 1], fill=c)
    draw_sparkle(d, 52, 6, 2 + int(t * 3) % 2)
    return img, d


# ---------------------------------------------------------------- sceny

def scene_title(t):
    img = gradient((4, 8, 45), (15, 40, 100))
    d = ImageDraw.Draw(img)
    draw_stars(d, t, ymax=50)
    # zaveje a stromky
    d.ellipse([-20, 52, 38, 80], fill=SNOW)
    d.ellipse([22, 55, 85, 80], fill=(190, 210, 245))
    draw_pine(d, 8, 54, 12)
    draw_pine(d, 55, 57, 14)
    draw_pine(d, 32, 58, 9)
    # vanocni svetylka
    colors = [RED, GREEN, GOLD, LIGHT_BLUE]
    for i in range(11):
        x = 2 + i * 6
        y = 3 + int(2 * abs(math.sin(i * 1.05)))
        d.line([(x, y - 1), (x + 6, y - 1)], fill=(30, 90, 40))
        on = (int(t * 4) + i) % 4 != 0
        c = colors[i % 4] if on else tuple(v // 4 for v in colors[i % 4])
        d.rectangle([x, y, x + 1, y + 2], fill=c)
    # nadpis prijizdi shora a zdola
    k = clamp(t / 1.5)
    draw_text(d, "MERRY", int(lerp(-10, 14, k)), [RED, WHITE], wave=1.4, t=t)
    draw_text(d, "CHRISTMAS", int(lerp(66, 28, k)), [GOLD, (60, 230, 90)], wave=1.4, t=t + 1)
    if t > 1.5:
        for i, (x, y) in enumerate(((8, 17), (55, 15), (32, 42), (13, 41), (50, 40))):
            r = int((t * 4 + i * 1.3) % 4)
            if r < 3:
                draw_sparkle(d, x, y, r)
    draw_snow(d, t)
    return img


def scene_flight(t):
    img = gradient((2, 4, 28), (30, 45, 110))
    d = ImageDraw.Draw(img)
    draw_stars(d, t)
    # mesic
    d.ellipse([40, 3, 58, 21], fill=(250, 245, 200))
    for cx, cy in ((46, 8), (52, 14), (45, 15)):
        d.ellipse([cx, cy, cx + 2, cy + 2], fill=(215, 210, 170))
    # vzdalene kopce
    d.ellipse([-15, 40, 35, 75], fill=(70, 90, 150))
    d.ellipse([25, 37, 85, 75], fill=(85, 105, 165))
    # vesnice posouvajici se doleva
    off = t * 6
    for i in range(6):
        x = int((i * 19 - off) % 114) - 20
        h = 8 + (i * 5) % 7
        base = 60
        wall = [(150, 60, 45), (60, 95, 120), (130, 100, 55)][i % 3]
        d.rectangle([x, base - h, x + 12, base], fill=wall)
        d.polygon([(x - 2, base - h), (x + 6, base - h - 7), (x + 14, base - h)], fill=SNOW)
        d.rectangle([x + 9, base - h - 7, x + 11, base - h - 3], fill=DARK_RED)
        for p in range(3):                                         # kour
            ph = (t * 0.7 + p / 3 + i * 0.2) % 1
            sx, sy = x + 10 + int(ph * 4), base - h - 8 - int(ph * 8)
            d.point([(sx, sy), (sx + 1, sy)], fill=(130, 135, 160))
        lit = (int(t * 1.5) + i) % 5 != 0
        d.rectangle([x + 2, base - h + 3, x + 4, base - h + 5], fill=YELLOW if lit else (60, 55, 30))
        d.rectangle([x + 8, base - h + 3, x + 10, base - h + 5], fill=YELLOW)
        draw_pine(d, x + 16, 60, 10)
    d.rectangle([0, 60, 63, 63], fill=SNOW)
    # sane + stopa z hvezdicek
    k = t / 9.0
    x = -46 + k * 115
    y = 20 + math.sin(t * 1.8) * 6 - 4 * k
    for i in range(14):
        tx = x - 2 - i * 3
        ty = 20 + math.sin((t - i * 0.07) * 1.8) * 6 - 4 * k + 7 + math.sin(i * 2.3 + t * 9) * 2
        c = (255, max(60, 230 - i * 13), 40) if i % 2 else (255, 255, 200)
        d.point((int(tx), int(ty)), fill=c)
    draw_sleigh(d, x, y, t)
    draw_snow(d, t, 22)
    return img


def scene_chimney(t):
    """Ohen zhasne, Santa spadne kominem a vyleze z krbu (8 s)."""
    fire = 1.0 - clamp((t - 0.8) / 1.2)
    img, d = draw_room(t, fire=fire)
    if 2.0 < t <= 5.2:
        # Santa viditelny jen v otvoru krbu
        layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
        feet = lerp(28, 48, (t - 2.2) / 2.2)
        if t > 4.4:
            feet = 48 - abs(math.sin((t - 4.4) * 8)) * 2
        draw_santa(ImageDraw.Draw(layer), 12, feet, t)
        mask = Image.new("L", (SIZE, SIZE), 0)
        ImageDraw.Draw(mask).rectangle([4, 28, 20, 49], fill=255)
        clipped = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
        clipped.paste(layer, (0, 0), mask)
        img.paste(clipped, (0, 0), clipped)
    elif t > 5.2:
        k = (t - 5.2) / 1.6
        x = lerp(12, 30, k)
        draw_santa(d, x, lerp(48, 55, k), t, walking=k < 1, wave=k >= 1)
    if 2.0 < t < 5.8:                                              # saze
        rnd = random.Random(7)
        for _ in range(26):
            ang, sp = rnd.uniform(math.pi, 2 * math.pi), rnd.uniform(4, 14)
            age = (t - 4.2)
            if 0 < age < 1.4:
                px = 12 + math.cos(ang) * sp * age
                py = 47 + math.sin(ang) * sp * age + 6 * age * age
                d.point((int(px), int(py)), fill=(150, 140, 135))
            elif t < 4.2:
                px = rnd.uniform(6, 18)
                py = 30 + (rnd.uniform(0, 16) + t * 20) % 16
                d.point((int(px), int(py)), fill=(110, 100, 95))
    return img


def scene_delivery(t):
    """Santa donese darek pod stromecek, zamava a zmizi v krbu (10 s)."""
    back = clamp((t - 7.4) / 2.0)
    img, d = draw_room(t, fire=0.0)
    gx, gy = 34, 47
    if t < 3.0:                                    # jde s darkem
        x = lerp(20, 27, t / 3.0)
        draw_santa(d, x, 55, t, walking=True)
        draw_gift(d, x + 6, 41)
    elif t < 5.0:                                  # poklada
        k = (t - 3.0) / 1.4
        bend = int(math.sin(clamp(k / 1.4) * math.pi) * 4)
        draw_santa(d, 27, 55, t, bend=bend)
        draw_gift(d, lerp(33, gx, k), lerp(41, gy, k))
    else:
        draw_gift(d, gx, gy)
        if t < 7.4:                                # mava
            draw_santa(d, 24, 55, t, wave=True, face=1)
        elif back < 1:                             # vraci se do krbu
            draw_santa(d, lerp(24, 12, back), lerp(55, 48, back), t, walking=True, face=-1)
        elif t < 9.9:                              # kouzelne zmizi
            rnd = random.Random(int(t * 14))
            for _ in range(14):
                draw_sparkle(d, rnd.randint(6, 18), rnd.randint(24, 46), rnd.randint(0, 1))
    if t > 4.6:
        for i, (sx, sy) in enumerate(((33, 41), (47, 45), (40, 38))):
            r = int((t * 4 + i * 1.4) % 4)
            if r < 3:
                draw_sparkle(d, sx, sy, r)
    return img


def scene_boy(t):
    """Rano: chlapec prichazi, uvidi darek a raduje se (8 s)."""
    img, d = draw_room(t, fire=0.7, day=True)
    draw_gift(d, 34, 47)
    if t < 3.5:
        draw_boy(d, lerp(-6, 22, t / 3.5), 56, t, walking=True)
    elif t < 5.0:
        draw_boy(d, 22, 56, t)
        draw_text_bang(d, 21, 20 + int(math.sin(t * 10)))
    else:
        jump = abs(math.sin((t - 5.0) * 6)) * 6
        draw_boy(d, 24, 56 - jump, t, arms_up=True, happy=True)
    for i, (sx, sy) in enumerate(((33, 42), (46, 46))):
        r = int((t * 4 + i * 2) % 4)
        if r < 3:
            draw_sparkle(d, sx, sy, r)
    return img


def draw_text_bang(d, x, y):
    d.rectangle([x, y, x + 2, y + 7], fill=YELLOW)
    d.rectangle([x, y + 10, x + 2, y + 12], fill=YELLOW)


def scene_unwrap(t):
    """Detail: darek se trese, masle povoli, papir se trha, viko odleti (9 s)."""
    img = gradient((70, 20, 50), (160, 80, 30))
    d = ImageDraw.Draw(img)
    for i in range(14):                                            # bokeh
        x, y = (i * 31 + 4) % SIZE, (i * 19 + 5) % 40
        b = abs(math.sin(t * 1.5 + i))
        d.ellipse([x, y, x + 2, y + 2], fill=(int(120 + 100 * b), int(70 + 80 * b), 40))
    d.rectangle([0, 55, 63, 63], fill=(110, 62, 28))

    shake = int(round(math.sin(t * 30) * 2)) if 0.6 < t < 2.0 else 0
    x0, x1, y0, y1 = 14 + shake, 49 + shake, 31, 57
    torn = clamp((t - 3.4) / 2.6)
    opened = clamp((t - 6.4) / 1.6)

    if opened > 0:                                                 # zare z krabice
        for i in range(11):
            a = math.pi * (1.05 + i * 0.09) + math.sin(t * 2) * 0.05
            r = 60 * opened
            d.polygon([(31, 33), (31 + math.cos(a - 0.03) * r, 33 + math.sin(a - 0.03) * r),
                       (31 + math.cos(a + 0.03) * r, 33 + math.sin(a + 0.03) * r)], fill=(255, 235, 120))

    # kartonova krabice a na ni zbytky papiru
    d.rectangle([x0, y0, x1, y1], fill=(185, 135, 75), outline=(120, 80, 40))
    rnd = random.Random(3)
    tiles = [(i, j) for j in range(4) for i in range(6)]
    rnd.shuffle(tiles)
    gone = int(torn * len(tiles))
    for n, (i, j) in enumerate(tiles):
        tx, ty = x0 + i * 6, y0 + j * 7
        color = GREEN if (i + j) % 2 else (35, 190, 70)
        w, h = min(5, x1 - tx), min(6, y1 - ty)
        if n >= gone:
            d.rectangle([tx, ty, tx + w, ty + h], fill=color)
            d.point((tx + 2, ty + 3), fill=WHITE)
        else:                                                      # utrzeny kus leti
            age = t - (3.4 + 2.6 * n / len(tiles))
            vx = (i - 2.5) * 11 + rnd.uniform(-6, 6)
            vy = -22 + j * 4
            px, py = tx + vx * age, ty + vy * age + 30 * age * age
            if py < SIZE:
                d.polygon([(px, py), (px + 4, py + 1 + math.sin(age * 12) * 3), (px + 1, py + 4)], fill=color)

    # stuha a masle (rozvazuje se)
    untie = clamp((t - 2.0) / 1.4)
    if untie < 1:
        d.rectangle([29 + shake, y0, 34 + shake, int(lerp(y1, y0 + 1, untie))], fill=RED)
    for s in (-1, 1):
        bx = 31 + shake + s * untie * 30
        by = 29 + untie * untie * 30
        if by < 62:
            d.polygon([(bx, by), (bx + s * 11, by - 8), (bx + s * 9, by + 1)], fill=GOLD)
            d.line([(bx, by), (bx + s * 6, by + 5 + untie * 4)], fill=GOLD, width=2)
    if untie < 0.3:
        d.rectangle([29 + shake, 26, 34 + shake, 30], fill=(255, 150, 0))

    # viko
    lx = opened * 26
    ly = -opened * 42
    d.polygon([(x0 - 2 + lx, y0 - 4 + ly), (x1 + 2 + lx, y0 - 4 + ly + opened * 12),
               (x1 + 2 + lx, y0 + ly + opened * 12), (x0 - 2 + lx, y0 + ly)], fill=(215, 165, 100))
    # ruce chlapce
    if t < 6.4:
        reach = clamp(t / 0.8)
        pull = math.sin(t * 9) * 3 if t > 2.0 else 0
        for s, bx in ((-1, 12), (1, 51)):
            hx = bx + s * (1 - reach) * 20 + s * pull + shake
            hy = 41 + s * pull
            d.line([(hx + s * 16, 66), (hx, hy)], fill=BLUE, width=6)
            d.ellipse([hx - 3, hy - 3, hx + 3, hy + 3], fill=SKIN)
    if opened > 0.5:
        for i in range(9):
            r = int((t * 6 + i) % 4)
            if r < 3:
                draw_sparkle(d, (i * 23 + 7) % 60 + 2, (i * 11 + 4) % 30 + 2, r, WHITE)
    return img


def scene_reveal(t):
    """Auticko vyjede z krabice na zarivem pozadi (7 s)."""
    img = Image.new("RGB", (SIZE, SIZE), (35, 15, 85))
    d = ImageDraw.Draw(img)
    for i in range(12):                                            # rotujici paprsky
        a = i * math.pi / 6 + t * 0.6
        d.polygon([(32, 32), (32 + math.cos(a) * 60, 32 + math.sin(a) * 60),
                   (32 + math.cos(a + 0.25) * 60, 32 + math.sin(a + 0.25) * 60)], fill=(95, 45, 150))
    k = clamp(t / 2.2)
    ease = 1 - (1 - k) ** 3
    bounce = math.sin(t * 4) * 1.5 if k >= 1 else 0
    car_y = lerp(66, 49, ease) + bounce
    draw_car(d, 5, car_y, t if t > 2.2 else 0, s=3)
    if t < 2.6:                                                    # predek krabice
        drop = clamp((t - 1.6) / 1.0) * 30
        d.rectangle([4, 45 + drop, 59, 66 + drop], fill=(185, 135, 75), outline=(120, 80, 40))
        d.rectangle([29, 45 + drop, 34, 66 + drop], fill=GREEN)
    for i in range(10):
        r = int((t * 5 + i * 1.7) % 5)
        if r < 3:
            draw_sparkle(d, (i * 27 + 3) % 62 + 1, (i * 13 + 2) % 60 + 2, r)
    if t > 2.4:
        draw_text(d, "WOW!", 3, [YELLOW, (255, 90, 90), (90, 255, 120), LIGHT_BLUE], scale=2, wave=1.5, t=t)
    return img


def scene_play(t):
    """Chlapec si hraje, auticko jezdi po pokoji, nad nimi srdicka (9 s)."""
    img, d = draw_room(t, fire=1.0, day=True)
    draw_gift_open(d, 37, 47)
    jump = abs(math.sin(t * 5)) * 4
    # auticko jezdi tam a zpet
    phase = (t / 4.0) % 1
    forward = phase < 0.5
    cx = lerp(-2, 46, phase * 2) if forward else lerp(46, -2, (phase - 0.5) * 2)
    face = 1 if cx + 9 > 28 else -1
    draw_boy(d, 29, 54 - jump, t, arms_up=True, happy=True, face=face)
    car = Image.new("RGBA", (20, 14), (0, 0, 0, 0))
    draw_car(ImageDraw.Draw(car), 1, 11, t)
    if not forward:
        car = car.transpose(Image.FLIP_LEFT_RIGHT)
    img.paste(car, (int(cx) - 1, 49), car)
    for i in range(3):                                             # prach za autem
        px = cx - 3 - i * 3 if forward else cx + 20 + i * 3
        d.point((int(px), 60 - (int(t * 12) + i) % 3), fill=(220, 200, 170))
    for i in range(3):                                             # srdicka
        ph = (t * 0.45 + i / 3) % 1
        hx = int(22 + i * 7 + math.sin(ph * 8) * 2)
        hy = int(34 - ph * 30)
        d.point([(hx - 1, hy), (hx + 1, hy)], fill=(255, 60, 110))
        d.line([(hx - 2, hy + 1), (hx + 2, hy + 1)], fill=(255, 60, 110))
        d.line([(hx - 1, hy + 2), (hx + 1, hy + 2)], fill=(255, 60, 110))
        d.point((hx, hy + 3), fill=(255, 60, 110))
    return img


def draw_gift_open(d, x, y):
    d.rectangle([x, y + 2, x + 10, y + 8], fill=(185, 135, 75), outline=(120, 80, 40))
    d.polygon([(x, y + 2), (x - 3, y - 1), (x + 3, y + 1)], fill=(215, 165, 100))
    d.polygon([(x + 10, y + 2), (x + 13, y - 1), (x + 7, y + 1)], fill=(215, 165, 100))
    d.point([(x - 4, y + 9), (x - 3, y + 10), (x + 13, y + 9)], fill=GREEN)


def scene_end(t):
    img = gradient((2, 2, 20), (20, 30, 80))
    d = ImageDraw.Draw(img)
    draw_stars(d, t, 30, ymax=48)
    # Santa na sanich v dalce preleti pres oblohu
    sx = -46 + (t / 6.0) * 115
    draw_sleigh(d, sx, 49 - t * 0.6, t)
    d.ellipse([-20, 58, 40, 82], fill=SNOW)
    d.ellipse([24, 59, 88, 82], fill=(190, 210, 245))
    draw_pine(d, 5, 59, 12)
    draw_pine(d, 59, 60, 13)
    if t > 0.6:
        draw_text(d, "THE", 4, [GOLD], scale=2, wave=1.0, t=t)
    if t > 1.4:
        draw_text(d, "END", 22, [RED, WHITE, (60, 230, 90)], scale=2, wave=1.0, t=t + 1)
    draw_snow(d, t, 26)
    return img


# (funkce sceny, delka v sekundach)
SCENES = [
    (scene_title, 7.0),
    (scene_flight, 9.0),
    (scene_chimney, 8.0),
    (scene_delivery, 10.0),
    (scene_boy, 8.0),
    (scene_unwrap, 9.0),
    (scene_reveal, 7.0),
    (scene_play, 9.0),
    (scene_end, 7.0),
]


def make_frame(t, first=0):
    """Snimek pribehu v case t (s); pribeh se opakuje dokola."""
    total = sum(length for _, length in SCENES)
    t = (t + sum(length for _, length in SCENES[:first])) % total
    for scene, length in SCENES:
        if t < length:
            break
        t -= length
    img = scene(t)
    k = clamp(min(t, length - t) / FADE)
    if k < 1:
        img = Image.blend(Image.new("RGB", img.size, BLACK), img, k)
    return img


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--gpio-mapping", default=GPIO_MAPPING)
    p.add_argument("--slowdown-gpio", type=int, default=SLOWDOWN_GPIO)
    p.add_argument("--brightness", type=int, default=BRIGHTNESS)
    p.add_argument("--rows", type=int, default=ROWS)
    p.add_argument("--cols", type=int, default=COLS)
    p.add_argument("--chain", type=int, default=CHAIN)
    p.add_argument("--led-no-hardware-pulse", dest="no_hw_pulse", action="store_true",
                   default=NO_HARDWARE_PULSE)
    p.add_argument("--scene", type=int, default=1, choices=range(1, len(SCENES) + 1),
                   help="od ktere sceny zacit (1-9)")
    p.add_argument("--gif", metavar="SOUBOR",
                   help="misto displeje ulozit cely pribeh jako GIF (nahled, nepotrebuje rgbmatrix)")
    return p.parse_args()


def save_gif(path, fps=12, zoom=6):
    total = sum(length for _, length in SCENES)
    frames = [make_frame(i / fps).resize((SIZE * zoom, SIZE * zoom), Image.NEAREST)
              for i in range(int(total * fps))]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=int(1000 / fps), loop=0)
    print("Ulozeno:", path)


def main():
    args = parse_args()
    if args.gif:
        save_gif(args.gif)
        return

    from rgbmatrix import RGBMatrix, RGBMatrixOptions

    opts = RGBMatrixOptions()
    opts.rows = args.rows
    opts.cols = args.cols
    opts.chain_length = args.chain
    opts.hardware_mapping = args.gpio_mapping
    opts.gpio_slowdown = args.slowdown_gpio
    opts.brightness = args.brightness
    opts.disable_hardware_pulsing = args.no_hw_pulse
    matrix = RGBMatrix(options=opts)
    canvas = matrix.CreateFrameCanvas()

    start = time.time()
    try:
        while True:
            canvas.SetImage(make_frame(time.time() - start, args.scene - 1))
            canvas = matrix.SwapOnVSync(canvas)
            time.sleep(0.02)
    except KeyboardInterrupt:
        matrix.Clear()


if __name__ == "__main__":
    main()
