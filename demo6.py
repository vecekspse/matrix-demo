#!/usr/bin/env python3
"""Demo 6 pro Waveshare RGB-Matrix 64x64: zjednoduseny pribeh o Grinchovi.

Sceny (dokola):
  1. Titulek THE GRINCH
  2. Veselé Kdosice pod horou a Grinch v jeskyni
  3. Grinchovo srdce je o dve cisla mensi
  4. Zlomyslny napad (a santovska cepice)
  5. Pes Max s parohem tahne sane z hory
  6. Grinch krade darky i stromecek
  7. Probudi se mala Cindy Lou
  8. Rano: Kdosi si zpivaji i bez darku
  9. Srdce roste
 10. Grinch veze darky zpatky
 11. Spolecna hostina
 12. THE END

Pouziva pomocne funkce z demo5.py (musi lezet ve stejne slozce).

Spusteni na Raspberry Pi:
    sudo python3 demo6.py
    sudo python3 demo6.py --scene 9           # od sceny 9
    python3 demo6.py --gif grinch.gif         # nahled bez displeje
"""
import argparse
import math
import time

from PIL import Image, ImageDraw

from demo5 import (BLACK, BLUE, BROWN, DARK_BROWN, DARK_GREEN, DARK_RED, FADE, FONT, GOLD,
                   GREEN, LIGHT_BLUE, RED, SIZE, SKIN, SNOW, WHITE, YELLOW,
                   BRIGHTNESS, CHAIN, COLS, GPIO_MAPPING, NO_HARDWARE_PULSE, ROWS, SLOWDOWN_GPIO,
                   clamp, draw_gift, draw_pine, draw_snow, draw_sparkle, draw_stars, draw_text,
                   gradient, lerp)

FONT["G"] = ["01110", "10001", "10000", "10111", "10001", "10001", "01111"]
FONT["?"] = ["01110", "10001", "00001", "00010", "00100", "00000", "00100"]

FUR = (95, 185, 25)
FUR_D = (50, 115, 10)
EYE = (255, 235, 40)
PINK = (255, 110, 180)


# ---------------------------------------------------------------- postavy

def draw_grinch(d, x, feet, t, walking=False, face=1, santa=False, happy=False, reach=None):
    """Mala postava Grinche. x = stred, feet = spodek nohou, reach = (x, y) konec natazene ruky."""
    x, feet = int(x), int(feet)
    step = int(t * 7) % 2 if walking else 0
    body = RED if santa else FUR
    # nohy
    d.line([(x - 2, feet - 7), (x - 3, feet - 1 - step)], fill=body, width=2)
    d.line([(x + 2, feet - 7), (x + 3, feet - 1 - (1 - step if walking else 0))], fill=body, width=2)
    d.line([(x - 4 + face, feet - step), (x - 2 + face, feet - step)], fill=FUR)
    d.line([(x + 2 + face, feet), (x + 4 + face, feet)], fill=FUR)
    # hruskovite telo
    d.ellipse([x - 5, feet - 15, x + 5, feet - 5], fill=body)
    if santa:
        d.line([(x - 5, feet - 9), (x + 5, feet - 9)], fill=BLACK)
        d.line([(x, feet - 14), (x, feet - 10)], fill=WHITE)
    # ruce s dlouhymi prsty
    hand = reach if reach else (x + face * 8, feet - 8)
    hx, hy = int(hand[0]), int(hand[1])
    d.line([(x + face * 3, feet - 13), (hx, hy)], fill=body, width=2)
    d.point([(hx + face, hy - 1), (hx + face * 2, hy), (hx + face, hy + 1)], fill=FUR)
    d.line([(x - face * 3, feet - 13), (x - face * 7, feet - 8)], fill=body, width=2)
    d.point((x - face * 7, feet - 7), fill=FUR)
    # hlava
    d.ellipse([x - 5, feet - 24, x + 5, feet - 14], fill=FUR)
    d.point([(x - 6, feet - 18), (x + 6, feet - 18), (x - 5, feet - 16), (x + 5, feet - 16)], fill=FUR)
    for s in (0, 3):
        ex = x - 2 + s + face
        d.rectangle([ex, feet - 21, ex + 1, feet - 20], fill=EYE)
        d.point((ex + (1 if face > 0 else 0), feet - 20), fill=RED)
    if happy:
        d.line([(x - 2 + face, feet - 17), (x + 2 + face, feet - 17)], fill=BLACK)
        d.point([(x - 3 + face, feet - 18), (x + 3 + face, feet - 18)], fill=BLACK)
    else:
        d.line([(x - 2 + face, feet - 16), (x + 2 + face, feet - 16)], fill=BLACK)
        d.point([(x - 3 + face, feet - 15), (x + 3 + face, feet - 15)], fill=BLACK)
        d.line([(x - 3 + face, feet - 23), (x + face, feet - 22)], fill=FUR_D)
        d.line([(x + 4 + face, feet - 23), (x + 1 + face, feet - 22)], fill=FUR_D)
    if santa:
        d.polygon([(x - 5, feet - 24), (x + 5, feet - 24), (x - face * 6, feet - 30)], fill=RED)
        d.line([(x - 5, feet - 23), (x + 5, feet - 23)], fill=WHITE)
        d.rectangle([x - face * 7, feet - 31, x - face * 7 + 1, feet - 30], fill=WHITE)
    else:
        d.line([(x, feet - 24), (x - face * 2, feet - 28)], fill=FUR)
        d.line([(x + 1, feet - 24), (x + 2, feet - 27)], fill=FUR)


def draw_face(d, t, smile, hat=None):
    """Velky detail obliceje. smile 0 = mrzout, 1 = siroky skleb. hat = posun cepice (y)."""
    # srst
    for i in range(22):
        a = i * 2 * math.pi / 22
        d.polygon([(32 + math.cos(a - 0.2) * 20, 36 + math.sin(a - 0.2) * 22),
                   (32 + math.cos(a) * 27, 36 + math.sin(a) * 28),
                   (32 + math.cos(a + 0.2) * 20, 36 + math.sin(a + 0.2) * 22)], fill=FUR)
    d.ellipse([10, 13, 54, 60], fill=FUR)
    d.polygon([(26, 15), (28, 2), (31, 12), (36, 0), (36, 12), (42, 5), (39, 16)], fill=FUR)
    # oci
    blink = (t % 3.1) < 0.12
    look = int(round(math.sin(t * 1.7) * 2))
    for x0 in (17, 34):
        if blink:
            d.line([(x0, 31), (x0 + 12, 31)], fill=FUR_D, width=2)
            continue
        d.ellipse([x0, 25, x0 + 12, 37], fill=EYE)
        d.ellipse([x0 + 4 + look, 29, x0 + 8 + look, 33], fill=RED)
        d.point((x0 + 6 + look, 31), fill=BLACK)
    # vicka a oboci
    tilt = int(lerp(3, 6, smile))
    d.polygon([(15, 22), (31, 22), (31, 26 + tilt), (15, 26)], fill=FUR)
    d.polygon([(33, 22), (48, 22), (48, 26), (33, 26 + tilt)], fill=FUR)
    d.line([(15, 24), (30, 25 + tilt)], fill=FUR_D, width=3)
    d.line([(49, 24), (34, 25 + tilt)], fill=FUR_D, width=3)
    # nos
    d.ellipse([28, 37, 36, 42], fill=FUR_D)
    # pusa
    curve = lerp(-5, 9, smile)
    base = 49 + lerp(-2, 3, smile)
    xs = list(range(18, 47, 2))
    upper = [(x, base - curve * ((x - 32) / 14.0) ** 2) for x in xs]
    if smile > 0.4:
        depth = 7 * (smile - 0.4) / 0.6
        lower = [(x, y + depth * max(0.0, 1 - ((x - 32) / 14.0) ** 2)) for x, y in upper]
        d.polygon(upper + lower[::-1], fill=(255, 250, 200))
        for x, y in upper[1:-1:2]:
            d.line([(x, y), (x, y + 2)], fill=FUR_D)
        d.line(lower, fill=BLACK)
    d.line(upper, fill=BLACK, width=2)
    if hat is not None:
        hy = int(hat)
        d.polygon([(13, 18 + hy), (51, 18 + hy), (44, 3 + hy), (58, 8 + hy), (30, -2 + hy)], fill=RED)
        d.rectangle([11, 16 + hy, 53, 21 + hy], fill=WHITE)
        d.ellipse([55, 6 + hy, 62, 13 + hy], fill=WHITE)


def draw_max(d, x, feet, t, antler=True, running=False):
    """Pes Max (divá se doprava)."""
    x, feet = int(x), int(feet)
    s = int(t * 9) % 2 if running else 0
    fur, dark = (190, 130, 60), (110, 65, 25)
    d.line([(x - 4, feet - 4), (x - 4 - s * 2, feet)], fill=dark)
    d.line([(x + 3, feet - 4), (x + 3 + s * 2, feet)], fill=dark)
    d.ellipse([x - 5, feet - 8, x + 4, feet - 3], fill=fur)
    d.line([(x - 5, feet - 7), (x - 8, feet - 10 - int(t * 6) % 2)], fill=fur)
    d.rectangle([x + 2, feet - 12, x + 7, feet - 8], fill=fur)
    d.rectangle([x + 7, feet - 10, x + 9, feet - 8], fill=fur)
    d.point((x + 9, feet - 10), fill=BLACK)
    d.point((x + 5, feet - 11), fill=BLACK)
    d.line([(x + 2, feet - 12), (x + 1, feet - 7)], fill=dark, width=2)
    if antler:                                      # jeden velky paroh privazany na hlave
        tan = (235, 200, 130)
        d.line([(x + 5, feet - 13), (x + 5, feet - 20)], fill=tan, width=2)
        d.line([(x + 5, feet - 16), (x + 9, feet - 19)], fill=tan)
        d.line([(x + 5, feet - 18), (x + 2, feet - 21)], fill=tan)
        d.line([(x + 2, feet - 12), (x + 7, feet - 12)], fill=RED)


def draw_who(d, x, feet, t, color, i=0, sing=True, arms=False):
    """Maly obyvatel Kdosic."""
    x, feet = int(x), int(feet)
    d.line([(x - 1, feet - 2), (x - 1, feet)], fill=DARK_BROWN)
    d.line([(x + 1, feet - 2), (x + 1, feet)], fill=DARK_BROWN)
    d.polygon([(x, feet - 8), (x - 3, feet - 2), (x + 3, feet - 2)], fill=color)
    d.rectangle([x - 2, feet - 12, x + 2, feet - 8], fill=SKIN)
    d.line([(x - 2, feet - 13), (x + 2, feet - 13)], fill=(190, 100, 30))
    d.point((x, feet - 14 - i % 2), fill=(190, 100, 30))
    d.point([(x - 1, feet - 11), (x + 1, feet - 11)], fill=BLACK)
    if sing and (int(t * 4) + i) % 2:
        d.rectangle([x, feet - 10, x, feet - 9], fill=DARK_RED)
    else:
        d.point((x, feet - 9), fill=DARK_RED)
    if arms:
        d.line([(x - 2, feet - 7), (x - 4, feet - 5)], fill=color)
        d.line([(x + 2, feet - 7), (x + 4, feet - 5)], fill=color)


def draw_cindy(d, x, feet, t, cup=False):
    """Cindy Lou v ruzovem pyzamu."""
    x, feet = int(x), int(feet)
    hair = (255, 210, 60)
    d.polygon([(x, feet - 10), (x - 5, feet - 1), (x + 5, feet - 1)], fill=PINK)
    d.line([(x - 3, feet), (x - 2, feet)], fill=SKIN)
    d.line([(x + 2, feet), (x + 3, feet)], fill=SKIN)
    d.ellipse([x - 4, feet - 17, x + 4, feet - 9], fill=SKIN)
    d.chord([x - 5, feet - 19, x + 5, feet - 11], 180, 360, fill=hair)
    for s in (-1, 1):
        d.ellipse([x + s * 6 - 2, feet - 17, x + s * 6 + 2, feet - 13], fill=hair)
        d.point((x + s * 5, feet - 16), fill=RED)
    d.rectangle([x - 2, feet - 14, x - 1, feet - 13], fill=BLUE)
    d.rectangle([x + 1, feet - 14, x + 2, feet - 13], fill=BLUE)
    d.point((x, feet - 11), fill=DARK_RED)
    d.line([(x + 2, feet - 8), (x + 6, feet - 7)], fill=PINK, width=2)
    if cup:
        d.rectangle([x + 6, feet - 10, x + 8, feet - 7], fill=LIGHT_BLUE)


def draw_heart(d, cx, cy, scale, color):
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        x = 16 * math.sin(a) ** 3
        y = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        pts.append((cx + x * scale, cy - y * scale))
    d.polygon(pts, fill=color)


def draw_note(d, x, y, color):
    x, y = int(x), int(y)
    d.rectangle([x, y + 3, x + 1, y + 4], fill=color)
    d.line([(x + 2, y), (x + 2, y + 3)], fill=color)
    d.line([(x + 2, y), (x + 4, y + 1)], fill=color)


# ---------------------------------------------------------------- kulisy

def draw_house(d, x, base, w, h, wall, t, i):
    d.rectangle([x, base - h, x + w, base], fill=wall)
    d.pieslice([x - 2, base - h - 7, x + w + 2, base - h + 7], 180, 360, fill=SNOW)
    d.line([(x + w // 2, base - h - 7), (x + w // 2 + 3, base - h - 11)], fill=SNOW)
    on = (int(t * 2) + i) % 4 != 0
    d.rectangle([x + 2, base - h + 3, x + 4, base - h + 5], fill=YELLOW if on else GOLD)
    d.rectangle([x + w - 4, base - 5, x + w - 2, base], fill=DARK_BROWN)
    for k, lx in enumerate(range(x, x + w + 1, 3)):
        c = (RED, GREEN, LIGHT_BLUE, GOLD)[(k + int(t * 3)) % 4]
        d.point((lx, base - h + 1), fill=c)


def draw_mountain(d, cave=True):
    d.polygon([(-6, 46), (16, 8), (40, 46)], fill=(75, 85, 125))
    d.polygon([(16, 8), (9, 20), (13, 18), (17, 22), (21, 18), (24, 21)], fill=SNOW)
    if cave:
        d.pieslice([13, 24, 27, 38], 180, 360, fill=(15, 12, 22))
        d.line([(10, 31), (31, 31)], fill=SNOW)


def draw_tree(d, x, base):
    d.rectangle([x - 2, base - 4, x + 2, base], fill=DARK_BROWN)
    for top, bottom, half in ((34, 24, 6), (28, 15, 8), (21, 4, 10)):
        d.polygon([(x, base - top), (x - half, base - bottom), (x + half, base - bottom)], fill=GREEN)
        d.line([(x - half, base - bottom), (x + half, base - bottom)], fill=DARK_GREEN)
    for i, (dx, dy) in enumerate(((0, 28), (-3, 22), (3, 18), (-5, 11), (2, 9), (6, 6), (-7, 5))):
        c = (RED, YELLOW, LIGHT_BLUE, PINK)[i % 4]
        d.rectangle([x + dx, base - dy, x + dx + 1, base - dy + 1], fill=c)
    draw_sparkle(d, x, base - 35, 2)


def draw_night_room():
    img = Image.new("RGB", (SIZE, SIZE), (35, 30, 75))
    d = ImageDraw.Draw(img)
    for x in range(4, SIZE, 8):
        d.line([(x, 0), (x, 47)], fill=(45, 40, 92))
    d.rectangle([24, 7, 38, 22], fill=(190, 160, 120))          # okno
    d.rectangle([25, 8, 37, 21], fill=(8, 14, 55))
    d.line([(31, 8), (31, 21)], fill=(190, 160, 120))
    d.point([(27, 11), (35, 17), (29, 18), (34, 10)], fill=WHITE)
    d.rectangle([0, 18, 16, 48], fill=(130, 55, 45))            # krb
    d.rectangle([3, 29, 13, 48], fill=(12, 6, 5))
    d.rectangle([0, 22, 18, 24], fill=(200, 155, 100))
    d.rectangle([0, 48, 63, 63], fill=(95, 55, 28))
    for y in (53, 59):
        d.line([(0, y), (63, y)], fill=(65, 36, 16))
    return img, d


def draw_loaded_sleigh(d, x, y):
    """Sane s obrim pytlem darku; (x, y) = levy spodni roh."""
    x, y = int(x), int(y)
    d.ellipse([x, y - 20, x + 17, y - 4], fill=(150, 100, 50))
    d.rectangle([x + 6, y - 23, x + 10, y - 19], fill=(150, 100, 50))
    d.line([(x + 5, y - 19), (x + 11, y - 19)], fill=RED)
    draw_gift(d, x + 1, y - 18, 5, 4)
    draw_gift(d, x + 11, y - 15, 6, 5)
    d.polygon([(x + 13, y - 18), (x + 19, y - 24), (x + 20, y - 16)], fill=GREEN)
    d.rectangle([x - 1, y - 6, x + 19, y - 3], fill=DARK_RED)
    d.line([(x - 2, y), (x + 19, y), (x + 22, y - 3)], fill=GOLD)
    d.line([(x + 3, y - 3), (x + 3, y)], fill=GOLD)
    d.line([(x + 15, y - 3), (x + 15, y)], fill=GOLD)


# ---------------------------------------------------------------- sceny

def scene_title(t):
    img = gradient((3, 20, 12), (10, 60, 30))
    d = ImageDraw.Draw(img)
    draw_stars(d, t, 18, ymax=62)
    k = clamp(t / 1.4)
    draw_text(d, "THE", int(lerp(-10, 5, k)), [WHITE, RED], scale=2, wave=1.0, t=t)
    draw_text(d, "GRINCH", int(lerp(68, 24, k)), [(130, 230, 40)], scale=1, wave=2.0, t=t)
    # oci vykukuji zespodu
    up = clamp((t - 2.0) / 1.2)
    y = int(lerp(66, 45, up))
    d.ellipse([12, y - 6, 52, y + 30], fill=FUR)
    for x0 in (20, 34):
        d.ellipse([x0, y, x0 + 10, y + 9], fill=EYE)
        look = int(round(math.sin(t * 3) * 2))
        d.rectangle([x0 + 4 + look, y + 4, x0 + 6 + look, y + 6], fill=RED)
    d.line([(18, y - 2), (31, y + 3)], fill=FUR_D, width=2)
    d.line([(46, y - 2), (33, y + 3)], fill=FUR_D, width=2)
    draw_snow(d, t)
    return img


def scene_whoville(t):
    img = gradient((8, 10, 50), (80, 50, 120))
    d = ImageDraw.Draw(img)
    draw_stars(d, t)
    draw_mountain(d)
    draw_grinch(d, 20, 33 + (1 if (t % 1.2) < 0.15 else 0), t, face=1)
    d.rectangle([0, 59, 63, 63], fill=SNOW)
    d.ellipse([-10, 54, 40, 70], fill=SNOW)
    draw_house(d, 3, 60, 11, 9, (190, 60, 90), t, 0)
    draw_house(d, 31, 59, 10, 13, (50, 140, 160), t, 1)
    draw_house(d, 50, 60, 11, 10, (200, 130, 40), t, 2)
    draw_tree(d, 22, 62)
    for i, x in enumerate((45, 8)):
        draw_who(d, x, 63 - int(abs(math.sin(t * 5 + i * 2)) * 3), t, (RED, LIGHT_BLUE)[i], i)
    for i in range(4):                                           # noty stoupaji k jeskyni
        ph = (t * 0.3 + i / 4) % 1
        draw_note(d, 50 - ph * 18 + math.sin(ph * 9) * 3, 44 - ph * 34, (YELLOW, PINK)[i % 2])
    draw_snow(d, t, 20)
    return img


def scene_small_heart(t):
    img = gradient((20, 5, 25), (45, 15, 45))
    d = ImageDraw.Draw(img)
    draw_grinch(d, 14, 56, t)
    # lupa / rentgen se srdcem
    d.line([(21, 44), (31, 36)], fill=(160, 160, 180))
    d.ellipse([27, 8, 61, 42], fill=(15, 40, 75), outline=(200, 200, 220))
    beat = 1 + 0.18 * max(0.0, math.sin(t * 6))
    for r in (0.72, 0.62):                                       # obrys normalni velikosti
        draw_heart(d, 44, 24, r, (90, 120, 160) if r > 0.7 else (15, 40, 75))
    draw_heart(d, 44, 25, 0.24 * beat, (230, 20, 40))
    if t > 2.0:
        draw_text(d, "!", 47 + int(math.sin(t * 8)), [YELLOW], scale=2)
    draw_snow(d, t, 12)
    return img


def scene_idea(t):
    img = gradient((10, 0, 20), (60, 10, 20) if t > 3 else (20, 20, 50))
    d = ImageDraw.Draw(img)
    smile = clamp((t - 1.8) / 2.5)
    hat = None
    if t > 4.6:
        k = clamp((t - 4.6) / 0.8)
        hat = lerp(-30, 0, k) - abs(math.sin(clamp((t - 5.4) / 0.5) * math.pi)) * 3
    draw_face(d, t, smile, hat)
    if 1.2 < t < 4.4:                                            # zarovka
        d.ellipse([49, 2, 59, 12], fill=YELLOW)
        d.rectangle([52, 12, 56, 15], fill=(160, 160, 170))
        for i in range(6):
            a = i * math.pi / 3 + t * 2
            d.line([(54 + math.cos(a) * 7, 7 + math.sin(a) * 7),
                    (54 + math.cos(a) * 9, 7 + math.sin(a) * 9)], fill=YELLOW)
    return img


def scene_ride_down(t):
    img = gradient((3, 6, 35), (35, 55, 115))
    d = ImageDraw.Draw(img)
    draw_stars(d, t)
    d.ellipse([46, 3, 60, 17], fill=(250, 245, 200))
    d.polygon([(0, 18), (64, 56), (64, 64), (0, 64)], fill=SNOW)   # svah
    off = (t * 22) % 24
    for i in range(4):
        x = int(i * 24 - off)
        draw_pine(d, x, int(18 + x * 0.6) - 1, 11)
    k = t / 7.0
    x = lerp(-34, 62, k)
    y = 18 + (x + 10) * 0.59 + abs(math.sin(t * 9)) * -2
    d.line([(x - 2, y - 1), (x + 14, y + 8)], fill=GOLD)            # skluznice sani
    d.polygon([(x - 3, y - 7), (x + 11, y + 1), (x + 10, y + 5), (x - 4, y - 3)], fill=DARK_RED)
    draw_grinch(d, x + 3, y + 1, t, santa=True, reach=(x + 14, y - 5))
    d.line([(x + 14, y - 5), (x + 24, y + 7)], fill=BROWN)          # oprata
    draw_max(d, x + 27, y + 17, t, running=True)
    for i in range(8):                                              # zvireny snih
        d.point((int(x - 6 - i * 3), int(y - 6 - i * 1.5 + math.sin(t * 15 + i * 2) * 3)), fill=WHITE)
    draw_snow(d, t, 18)
    return img


def scene_stealing(t):
    """Darky mizi v pytli a stromecek nakonec kominem (11 s)."""
    img, d = draw_night_room()
    # stromecek: od 7. sekundy putuje ke krbu a nahoru
    if t < 7.0:
        draw_tree(d, 51, 52)
    elif t < 8.6:
        draw_tree(d, int(lerp(51, 9, (t - 7.0) / 1.6)), 52)
    elif t < 10.2:
        layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
        draw_tree(ImageDraw.Draw(layer), 9, int(lerp(52, 26, (t - 8.6) / 1.6)))
        mask = Image.new("L", (SIZE, SIZE), 0)
        ImageDraw.Draw(mask).rectangle([0, 30, 20, 56], fill=255)
        part = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
        part.paste(layer, (0, 0), mask)
        img.paste(part, (0, 0), part)
    # pytel roste s kazdym darkem
    taken = sum(1 for i in range(3) if t > 2.4 + i * 1.5)
    r = 4 + taken * 2
    d.ellipse([19, 56 - r * 2, 19 + r * 2, 57], fill=(150, 100, 50))
    d.line([(19 + r - 2, 56 - r * 2), (19 + r + 2, 56 - r * 2)], fill=RED)
    # darky leti do pytle
    for i, (gx, gy) in enumerate(((52, 52), (40, 55), (46, 47))):
        k = clamp((t - (1.6 + i * 1.5)) / 0.8)
        if k < 1:
            px = lerp(gx, 19 + r, k)
            py = lerp(gy, 50 - r, k) - math.sin(k * math.pi) * 14
            draw_gift(d, px, py, 8, 6)
    if t < 1.4:
        x = lerp(9, 34, t / 1.4)
        draw_grinch(d, x, 58, t, walking=True, santa=True)
    elif t < 7.0:
        reach = (43 + math.sin(t * 8) * 3, 47 + math.cos(t * 8) * 3)
        draw_grinch(d, 34, 58, t, santa=True, reach=reach)
    elif t < 8.6:
        x = lerp(34, 18, (t - 7.0) / 1.6)
        draw_grinch(d, x + 8, 59, t, walking=True, santa=True, face=-1)
    else:
        draw_grinch(d, 30, 59, t, santa=True, face=-1, happy=True)
    return img


def scene_cindy(t):
    """Cindy Lou se probudi, Grinch ji da vodu a posle spat (9 s)."""
    img, d = draw_night_room()
    draw_tree(d, 51, 52)
    if t < 1.0:
        draw_grinch(d, 38, 58, t, santa=True, reach=(46, 40))
    else:
        startled = t < 3.0
        draw_grinch(d, 38, 58 - (4 if 1.0 < t < 1.25 else 0), t, santa=True, face=-1,
                    happy=t >= 3.6, reach=(27, 49) if 4.0 < t < 5.4 else None)
        if startled:
            draw_text(d, "!", 14, [YELLOW], scale=2)
    if t < 6.2:
        x = lerp(-8, 21, (t - 0.4) / 1.8)
    else:
        x = lerp(21, -10, (t - 6.2) / 2.4)
    hop = int(t * 6) % 2 if (0.4 < t < 2.2 or t > 6.2) else 0
    draw_cindy(d, x, 59 - hop, t, cup=t > 5.0)
    if 2.4 < t < 4.0:                                            # otaznik nad Cindy
        for gy, row in enumerate(FONT["?"]):
            for gx, bit in enumerate(row):
                if bit == "1":
                    d.rectangle([14 + gx * 2, 24 + gy * 2, 15 + gx * 2, 25 + gy * 2], fill=WHITE)
    return img


def scene_singing(t):
    """Vychod slunce: Kdosi zpivaji v kruhu, Grinch na hore posloucha (11 s)."""
    sun = clamp(t / 7.0)
    top = tuple(int(lerp(a, b, sun)) for a, b in zip((8, 10, 45), (70, 130, 220)))
    bottom = tuple(int(lerp(a, b, sun)) for a, b in zip((50, 30, 80), (255, 170, 90)))
    img = gradient(top, bottom)
    d = ImageDraw.Draw(img)
    sy = lerp(52, 22, sun)
    d.ellipse([42, sy - 8, 58, sy + 8], fill=YELLOW)
    draw_mountain(d, cave=False)
    draw_loaded_sleigh(d, 1, 25)
    draw_grinch(d, 28, 32, t, face=1, santa=True, happy=t > 7.5)
    d.rectangle([0, 46, 63, 63], fill=SNOW)
    sway = math.sin(t * 2.5)
    for i in range(7):
        x = 5 + i * 9 + sway * 2
        draw_who(d, x, 61 - abs(i - 3) % 2 - int(abs(math.sin(t * 5 + i)) * 2), t,
                 (RED, GREEN, BLUE, PINK, GOLD, (150, 60, 200), (0, 170, 170))[i], i, arms=True)
    if t > 1.5:
        for i in range(6):
            ph = (t * 0.28 + i / 6) % 1
            nx = 8 + i * 10 + math.sin(ph * 10 + i) * 4 - ph * 14
            draw_note(d, nx, 44 - ph * 40, (WHITE, YELLOW, PINK)[i % 3])
    return img


def scene_heart_grows(t):
    """Srdce roste o tri cisla a rozbije ramecek (8 s)."""
    img = gradient((15, 20, 55), (55, 25, 75))
    d = ImageDraw.Draw(img)
    stage = min(3, int(max(0.0, t - 0.8) / 1.4))
    part = clamp(((t - 0.8) - stage * 1.4) / 0.4) if t > 0.8 else 0.0
    sizes = [0.35, 0.7, 1.1, 1.75]
    scale = sizes[0] if stage == 0 else lerp(sizes[stage - 1], sizes[stage], part)
    beat = 1 + 0.08 * max(0.0, math.sin(t * 9))
    broken = clamp((t - 5.0) / 1.5)
    if broken > 0:
        for i in range(14):
            a = i * 2 * math.pi / 14 + t * 0.4
            d.line([(32 + math.cos(a) * 10, 32 + math.sin(a) * 10),
                    (32 + math.cos(a) * 55, 32 + math.sin(a) * 55)], fill=(255, 200, 80), width=2)
    if broken < 1:                                               # merici ramecek se rozleti
        o = broken * 30
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx, cy = 32 + sx * (16 + o), 32 + sy * (15 + o)
                d.line([(cx, cy), (cx - sx * 8, cy)], fill=WHITE)
                d.line([(cx, cy), (cx, cy - sy * 8)], fill=WHITE)
    draw_heart(d, 32, 31, scale * beat * 1.04, (255, 120, 130))
    draw_heart(d, 32, 31, scale * beat * 0.9, (235, 15, 40))
    d.ellipse([32 - 9 * scale, 31 - 7 * scale, 32 - 5 * scale, 31 - 3 * scale], fill=(255, 190, 200))
    if t > 5.0:
        for i in range(10):
            r = int((t * 6 + i * 1.3) % 4)
            if r < 3:
                draw_sparkle(d, (i * 29 + 3) % 60 + 2, (i * 17 + 5) % 60 + 2, r)
    return img


def scene_return(t):
    """Grinch s usmevem veze darky zpatky dolu (8 s)."""
    img = gradient((70, 140, 230), (255, 200, 150))
    d = ImageDraw.Draw(img)
    d.ellipse([46, 4, 60, 18], fill=YELLOW)
    d.polygon([(0, 22), (64, 52), (64, 64), (0, 64)], fill=SNOW)
    off = (t * 18) % 22
    for i in range(4):
        x = int(i * 22 - off)
        draw_pine(d, x, int(22 + x * 0.47) - 1, 11)
    x = lerp(-30, 66, t / 8.0)
    y = 24 + (x + 8) * 0.47 + abs(math.sin(t * 8)) * -2
    draw_loaded_sleigh(d, x - 10, y)
    draw_grinch(d, x + 14, y - 3, t, santa=True, happy=True, reach=(x + 22, y - 22))
    draw_max(d, x + 29, y + 13, t, antler=False, running=True)
    for i in range(5):                                           # darky vyskakuji a leti do vesnice
        ph = (t * 0.7 + i / 5) % 1
        draw_gift(d, x - 6 - ph * 18, y - 24 - math.sin(ph * math.pi) * 14 + ph * 30, 4, 3)
    return img


def scene_feast(t):
    """Spolecna hostina (9 s)."""
    img = Image.new("RGB", (SIZE, SIZE), (125, 50, 40))
    d = ImageDraw.Draw(img)
    for x in range(3, SIZE, 7):
        d.line([(x, 0), (x, 63)], fill=(145, 62, 48))
    colors = (RED, GREEN, LIGHT_BLUE, GOLD)
    for i in range(11):                                          # svetylka
        x, y = 2 + i * 6, 2 + int(3 * abs(math.sin(i * 0.9)))
        d.rectangle([x, y, x + 1, y + 2], fill=colors[(i + int(t * 3)) % 4])
    cut = math.sin(t * 7) * 3
    draw_grinch(d, 32, 45, t, santa=True, happy=True, reach=(39 + cut, 40))
    draw_cindy(d, 11, 45 - int(abs(math.sin(t * 4)) * 2), t)
    draw_who(d, 55, 44 - int(abs(math.sin(t * 4 + 1.5)) * 2), t, BLUE, 1, arms=True)
    # stul
    d.rectangle([2, 44, 61, 49], fill=WHITE)
    d.rectangle([4, 49, 59, 55], fill=(200, 25, 40))
    d.rectangle([7, 56, 10, 63], fill=DARK_BROWN)
    d.rectangle([53, 56, 56, 63], fill=DARK_BROWN)
    d.ellipse([33, 38, 49, 46], fill=(185, 95, 30))              # pecene
    d.line([(33, 45), (49, 45)], fill=(200, 200, 210))
    d.line([(39 + cut, 40), (44 + cut, 38)], fill=WHITE)
    for x in (21, 26):
        d.rectangle([x, 39, x + 1, 43], fill=(240, 235, 210))
        d.point((x + int(t * 9 + x) % 2, 38), fill=YELLOW)
    draw_max(d, 24, 63, t, antler=False)
    for i in range(4):                                           # srdicka
        ph = (t * 0.35 + i / 4) % 1
        draw_heart(d, 10 + i * 15 + math.sin(ph * 8) * 3, 28 - ph * 22, 0.17, (255, 70, 120))
    return img


def scene_end(t):
    img = gradient((2, 2, 22), (25, 35, 90))
    d = ImageDraw.Draw(img)
    draw_stars(d, t, 26, ymax=48)
    d.ellipse([-18, 52, 48, 82], fill=SNOW)
    d.ellipse([22, 55, 86, 82], fill=(190, 210, 245))
    draw_grinch(d, 14, 58, t, santa=True, happy=True, reach=(22, 40 + math.sin(t * 8) * 3))
    draw_max(d, 46, 59, t, antler=False)
    draw_heart(d, 31, 46, 0.28 * (1 + 0.2 * max(0.0, math.sin(t * 7))), (240, 20, 50))
    if t > 0.5:
        draw_text(d, "THE", 2, [(130, 230, 40)], scale=2, wave=1.0, t=t)
    if t > 1.2:
        draw_text(d, "END", 19, [RED, WHITE], scale=1, wave=1.5, t=t)
    draw_snow(d, t, 26)
    return img


# (funkce sceny, delka v sekundach)
SCENES = [
    (scene_title, 7.0),
    (scene_whoville, 9.0),
    (scene_small_heart, 6.0),
    (scene_idea, 7.5),
    (scene_ride_down, 7.0),
    (scene_stealing, 11.0),
    (scene_cindy, 9.0),
    (scene_singing, 11.0),
    (scene_heart_grows, 8.0),
    (scene_return, 8.0),
    (scene_feast, 9.0),
    (scene_end, 7.0),
]


def make_frame(t, first=0):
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
                   help="od ktere sceny zacit (1-12)")
    p.add_argument("--gif", metavar="SOUBOR", help="ulozit cely pribeh jako GIF misto displeje")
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
