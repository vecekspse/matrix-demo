#!/usr/bin/env python3
"""Demo 8 pro Waveshare RGB-Matrix 64x64: SAFE HOME - kluk sam doma o Vanocich.

Vlastni pribeh a postavy:
   1. Titulek SAFE HOME pred vanocne osvetlenym domem
   2. Rodina rano spechá do dodavky, odjede, letadlo odleta
   3. Kluk se probudi, dum je prazdny - YES!
   4. Zmrzlinovy pohar a televize
   5. Jizda na sankach ze schodu ven do snehu
   6. Vecer: dodavka se dvema zlodeji obhlizi dum, kluk je vidi z okna
   7. PLAN: autícka, plechovka na provaze, led, peri
   8. Past 1: zledovatele schody pred dvermi
   9. Past 2: autícka na zemi a houpajici se plechovka
  10. Past 3: lepidlo a pernaty polstar
  11. Utek po lane do domku na strome
  12. Prijede policie a zlodeje odveze
  13. Rano se vrati rodina, objeti
  14. THE END
Pouziva pomocne funkce z demo5.py (musi lezet ve stejne slozce).

Spusteni na Raspberry Pi:
    sudo python3 demo8.py
    sudo python3 demo8.py --scene 8          # od sceny 8
    python3 demo8.py --gif safehome.gif      # nahled bez displeje
"""
import argparse
import math
import random
import time

from PIL import Image, ImageDraw

from demo5 import (BLACK, DARK_GREEN, GOLD, GREEN, LIGHT_BLUE, RED, SKIN, SNOW, WHITE, YELLOW,
                   FADE, FONT, SIZE,
                   BRIGHTNESS, CHAIN, COLS, GPIO_MAPPING, NO_HARDWARE_PULSE, ROWS, SLOWDOWN_GPIO,
                   clamp, draw_gift, draw_room, draw_snow, draw_sparkle, draw_stars, draw_text,
                   gradient, lerp)

FONT["F"] = ["11111", "10000", "10000", "11110", "10000", "10000", "10000"]
FONT["P"] = ["11110", "10001", "10001", "11110", "10000", "10000", "10000"]
FONT["L"] = ["10000", "10000", "10000", "10000", "10000", "10000", "11111"]
FONT["Z"] = ["11111", "00001", "00010", "00100", "01000", "10000", "11111"]
FONT["?"] = ["01110", "10001", "00001", "00010", "00100", "00000", "00100"]

HAIR = (150, 85, 35)
SNOW_NIGHT = (200, 215, 240)
# zlodeji (vlastni postavy)
TALL = dict(coat=(60, 90, 140), hat=(60, 150, 70), tall=True)
SHORT = dict(coat=(125, 80, 45), hat=(45, 45, 50), mustache=True)
COP = dict(coat=(30, 40, 100), hat=(25, 30, 70))
MOM = dict(coat=(180, 50, 100), hair=(110, 50, 30))
DAD = dict(coat=(60, 60, 140), hair=(70, 45, 25), tall=True)


def mix(c, o, k):
    k = clamp(k)
    return tuple(int(c[i] + (o[i] - c[i]) * k) for i in range(3))


def dim(c, k):
    return tuple(int(v * k) for v in c)


def draw_glyph(d, ch, x, y, color, s=1):
    for gy, row in enumerate(FONT[ch]):
        for gx, bit in enumerate(row):
            if bit == "1":
                d.rectangle([x + gx * s, y + gy * s, x + gx * s + s - 1, y + gy * s + s - 1], fill=color)


def draw_heart(d, cx, cy, scale, color):
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        x = 16 * math.sin(a) ** 3
        y = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        pts.append((cx + x * scale, cy - y * scale))
    d.polygon(pts, fill=color)


def dizzy(d, cx, cy, t):
    for i in range(3):
        a = t * 6 + i * 2.094
        draw_sparkle(d, int(cx + math.cos(a) * 5), int(cy + math.sin(a) * 2), 1, YELLOW)


# ---------------------------------------------------------------- postavy

def draw_kid(d, x, feet, t, face=1, walking=False, arms_up=False, jump=0, sweater=(220, 30, 40),
             hair=HAIR, shout=False):
    x, feet = int(x), int(feet - jump)
    step = int(t * 8) % 2 if walking else 0
    jeans = (50, 80, 160)
    d.line([(x - 1, feet - 4), (x - 1 - step, feet)], fill=jeans)
    d.line([(x + 1, feet - 4), (x + 1 + (1 - step if walking else 0), feet)], fill=jeans)
    d.rectangle([x - 2, feet - 9, x + 2, feet - 4], fill=sweater)
    if arms_up:
        for s in (-1, 1):
            d.line([(x + s * 2, feet - 8), (x + s * 4, feet - 13)], fill=sweater)
            d.point((x + s * 4, feet - 14), fill=SKIN)
    else:
        d.line([(x + face * 2, feet - 8), (x + face * 4, feet - 5)], fill=sweater)
        d.point((x + face * 4, feet - 5), fill=SKIN)
    d.rectangle([x - 2, feet - 14, x + 2, feet - 10], fill=SKIN)
    d.rectangle([x - 2, feet - 15, x + 2, feet - 14], fill=hair)
    d.point((x - face * 2, feet - 13), fill=hair)
    d.point((x + face, feet - 12), fill=BLACK)
    if shout:
        d.point((x + face, feet - 11), fill=(140, 20, 30))


def draw_adult(d, x, feet, t, coat, hat=None, face=1, walking=False, tall=False, mustache=False,
               arms_up=False, arms_behind=False, hair=(90, 60, 30), pants=(50, 50, 60),
               feathers=0.0, jump=0, suitcase=None):
    x, feet = int(x), int(feet - jump)
    e = 3 if tall else 0
    step = int(t * 7) % 2 if walking else 0
    d.line([(x - 1, feet - 6), (x - 1 - step, feet)], fill=pants)
    d.line([(x + 1, feet - 6), (x + 1 + (1 - step if walking else 0), feet)], fill=pants)
    d.rectangle([x - 3, feet - 15 - e, x + 3, feet - 6], fill=coat)
    d.line([(x, feet - 14 - e), (x, feet - 7)], fill=dim(coat, 0.6))
    if arms_up:
        for s in (-1, 1):
            d.line([(x + s * 3, feet - 14 - e), (x + s * 5, feet - 20 - e)], fill=dim(coat, 0.8))
            d.point((x + s * 5, feet - 21 - e), fill=SKIN)
    elif not arms_behind:
        hand = (x + face * 5, feet - 8)
        d.line([(x + face * 3, feet - 14 - e), hand], fill=dim(coat, 0.8))
        d.point(hand, fill=SKIN)
        if suitcase:
            d.rectangle([hand[0] - 2, hand[1] + 1, hand[0] + 2, hand[1] + 4], fill=suitcase)
    d.rectangle([x - 2, feet - 20 - e, x + 2, feet - 16 - e], fill=SKIN)
    d.point((x + face, feet - 18 - e), fill=BLACK)
    if mustache:
        d.line([(x - 1 + face, feet - 17 - e), (x + 1 + face, feet - 17 - e)], fill=(60, 35, 20))
    if hat:
        d.rectangle([x - 3, feet - 22 - e, x + 3, feet - 20 - e], fill=hat)
        d.point((x, feet - 23 - e), fill=mix(hat, WHITE, 0.4))
    else:
        d.rectangle([x - 2, feet - 21 - e, x + 2, feet - 20 - e], fill=hair)
        d.line([(x - face * 2, feet - 19 - e), (x - face * 2, feet - 17 - e)], fill=hair)
    if feathers > 0:                                              # obaleny perim
        rnd = random.Random(7)
        for _ in range(int(30 * feathers)):
            d.point((x + rnd.randint(-4, 4), feet - rnd.randint(2, 22 + e)), fill=WHITE)


def paste_fallen(img, draw_fn, x, ground, angle):
    """Nakresli postavu (draw_fn(d, 24, 44)) a otoci ji kolem chodidel - padani."""
    layer = Image.new("RGBA", (48, 48), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer), 24, 44)
    rot = layer.rotate(angle, resample=Image.NEAREST, center=(24, 44))
    img.paste(rot, (int(x) - 24, int(ground) - 44), rot)


# ---------------------------------------------------------------- vozidla

def draw_van(d, x, y, color=(200, 200, 205), face=1, t=0.0, moving=False, burglars=False):
    x, y = int(x), int(y)
    d.rectangle([x, y - 13, x + 25, y - 3], fill=color)
    d.line([(x, y - 6), (x + 25, y - 6)], fill=dim(color, 0.6))
    cab = (x + 19, y - 12, x + 24, y - 8) if face == 1 else (x + 1, y - 12, x + 6, y - 8)
    d.rectangle(cab, fill=(120, 170, 210))
    side = (x + 4, y - 12, x + 17, y - 8) if face == 1 else (x + 8, y - 12, x + 21, y - 8)
    d.rectangle(side, fill=(25, 25, 35))
    if burglars:
        for hx, hat in ((side[0] + 4, TALL["hat"]), (side[0] + 10, SHORT["hat"])):
            d.rectangle([hx - 1, y - 10, hx + 1, y - 8], fill=SKIN)
            d.line([(hx - 1, y - 11), (hx + 1, y - 11)], fill=hat)
    front = x + 25 if face == 1 else x
    back = x if face == 1 else x + 25
    d.point((front, y - 5), fill=YELLOW)
    d.point((back, y - 5), fill=RED)
    for wx in (x + 5, x + 20):
        d.ellipse([wx - 3, y - 6, wx + 3, y], fill=(30, 30, 30))
        d.point((wx, y - 3), fill=(150, 150, 150))
    if moving:
        for i in range(3):
            ph = (t * 3 + i / 3) % 1
            d.point((int(back - face * (2 + ph * 8)), int(y - 3 - ph * 4)), fill=(150, 150, 160))


def draw_police(d, x, y, t):
    x, y = int(x), int(y)
    d.polygon([(x + 5, y - 8), (x + 8, y - 13), (x + 16, y - 13), (x + 19, y - 8)], fill=(30, 40, 90))
    d.rectangle([x + 9, y - 12, x + 15, y - 9], fill=(120, 170, 210))
    d.rectangle([x, y - 8, x + 23, y - 3], fill=(235, 235, 240))
    d.line([(x, y - 5), (x + 23, y - 5)], fill=(40, 70, 200))
    on = int(t * 6) % 2
    d.rectangle([x + 10, y - 15, x + 11, y - 14], fill=(255, 30, 30) if on else (90, 10, 10))
    d.rectangle([x + 12, y - 15, x + 13, y - 14], fill=(40, 40, 90) if on else (40, 90, 255))
    for wx in (x + 5, x + 18):
        d.ellipse([wx - 3, y - 6, wx + 3, y], fill=(30, 30, 30))


def draw_plane(d, x, y):
    x, y = int(x), int(y)
    d.line([(x - 12, y + 1), (x - 2, y + 1)], fill=(235, 240, 255))
    d.line([(x, y), (x + 12, y)], fill=WHITE, width=2)
    d.polygon([(x + 5, y), (x + 2, y + 5), (x + 8, y)], fill=(200, 200, 210))
    d.polygon([(x, y), (x - 1, y - 4), (x + 3, y)], fill=(200, 60, 60))
    d.point([(x + 7, y), (x + 9, y)], fill=(80, 130, 200))


# ---------------------------------------------------------------- kulisy

def night_sky(t):
    img = gradient((5, 8, 35), (30, 40, 90))
    d = ImageDraw.Draw(img)
    draw_stars(d, t, 22, ymax=30)
    return img, d


def day_sky():
    img = gradient((110, 170, 235), (210, 230, 250))
    d = ImageDraw.Draw(img)
    d.ellipse([50, 3, 60, 13], fill=(255, 240, 150))
    return img, d


def draw_house(d, t, ox=0, base=56, lit=True, night=True):
    wall = (170, 90, 70)
    d.rectangle([0, base, 63, 63], fill=SNOW_NIGHT if night else (240, 245, 255))
    d.rectangle([ox + 10, base - 30, ox + 54, base - 2], fill=wall)
    for y in range(base - 28, base - 2, 4):
        d.line([(ox + 10, y), (ox + 54, y)], fill=(150, 75, 60))
    d.rectangle([ox + 44, base - 44, ox + 48, base - 36], fill=(120, 60, 50))
    d.line([(ox + 44, base - 44), (ox + 48, base - 44)], fill=SNOW)
    for i in range(3):
        ph = (t * 0.5 + i / 3) % 1
        d.point((int(ox + 46 + ph * 5), int(base - 46 - ph * 9)), fill=(150, 150, 170))
    d.polygon([(ox + 6, base - 30), (ox + 32, base - 46), (ox + 58, base - 30)], fill=(70, 40, 40))
    d.line([(ox + 6, base - 30), (ox + 32, base - 46), (ox + 58, base - 30)], fill=SNOW, width=2)
    lamp = (255, 210, 90)
    unlit = (30, 30, 50) if night else (150, 200, 240)
    d.ellipse([ox + 29, base - 40, ox + 35, base - 34], fill=lamp if lit and night else unlit)
    for i, (wx, wy) in enumerate(((15, 26), (42, 26), (15, 15), (42, 15))):
        c = lamp if lit and night else unlit
        if lit and night and (int(t * 0.7) + i) % 5 == 0:
            c = (255, 180, 70)
        box = [ox + wx, base - wy, ox + wx + 7, base - wy + 6]
        d.rectangle(box, fill=c)
        d.line([(ox + wx + 3, base - wy), (ox + wx + 3, base - wy + 6)], fill=(230, 220, 200))
        d.line([(ox + wx, base - wy + 3), (ox + wx + 7, base - wy + 3)], fill=(230, 220, 200))
    d.rectangle([ox + 28, base - 14, ox + 36, base - 2], fill=(110, 30, 30))
    d.ellipse([ox + 30, base - 12, ox + 34, base - 8], outline=GREEN)
    d.point((ox + 32, base - 8), fill=RED)
    d.point((ox + 34, base - 7), fill=GOLD)
    d.rectangle([ox + 26, base - 2, ox + 38, base], fill=(150, 150, 150))
    d.ellipse([ox + 11, base - 6, ox + 20, base + 1], fill=DARK_GREEN)
    d.ellipse([ox + 44, base - 6, ox + 53, base + 1], fill=DARK_GREEN)
    if lit and night:
        colors = (RED, GREEN, GOLD, LIGHT_BLUE)
        for i in range(13):
            k = i / 12
            px = lerp(ox + 6, ox + 58, k)
            py = lerp(base - 30, base - 46, k * 2) if k < 0.5 else lerp(base - 46, base - 30, (k - 0.5) * 2)
            d.point((int(px), int(py) + 1), fill=colors[(i + int(t * 3)) % 4])


def hall_bg(t):
    """Chodba: dvere vlevo, schody vpravo, podlaha."""
    img = Image.new("RGB", (SIZE, SIZE), (95, 110, 70))
    d = ImageDraw.Draw(img)
    for x in range(3, SIZE, 6):
        d.line([(x, 0), (x, 53)], fill=(85, 100, 62))
    d.rectangle([0, 54, 63, 63], fill=(130, 85, 45))
    for y in (58, 62):
        d.line([(0, y), (63, y)], fill=(100, 62, 30))
    d.rectangle([2, 22, 16, 54], fill=(20, 25, 60))                 # otevrene dvere
    for i in range(5):
        d.point((4 + (i * 5) % 11, 24 + int((i * 7 + t * 8) % 28)), fill=WHITE)
    d.polygon([(16, 22), (21, 25), (21, 55), (16, 54)], fill=(110, 30, 30))
    d.rectangle([1, 21, 17, 22], fill=(200, 170, 120))
    for i in range(5):                                             # schody
        d.rectangle([40 + i * 5, 54 - (i + 1) * 5, 63, 54 - i * 5], fill=(140, 90, 45))
        d.line([(40 + i * 5, 54 - (i + 1) * 5), (63, 54 - (i + 1) * 5)], fill=(175, 120, 65))
    return img, d


# ---------------------------------------------------------------- sceny

def s_title(t):
    img, d = night_sky(t)
    draw_house(d, t)
    draw_text(d, "SAFE HOME", 1, [RED, GREEN, GOLD, WHITE], wave=0.8, t=t)
    draw_snow(d, t, 30)
    return img


def s_leave(t):
    img, d = day_sky()
    draw_house(d, t, ox=-16, lit=False, night=False)
    vx = 36 + max(0.0, t - 6.3) ** 2 * 8
    draw_van(d, vx, 63, (90, 140, 200), moving=t > 6.3, t=t)
    family = [
        ("adult", DAD, (90, 60, 40)), ("adult", MOM, (200, 120, 60)),
        ("kid", dict(sweater=(60, 170, 80)), None), ("kid", dict(sweater=(240, 140, 40)), None)]
    for i, (kind, look, case) in enumerate(family):
        k = clamp((t - 0.6 - i * 1.3) / 1.6)
        if 0 < k < 1:
            x = lerp(16, 46, k)
            if kind == "adult":
                draw_adult(d, x, 61, t, walking=True, suitcase=case, **look)
            else:
                draw_kid(d, x, 61, t, walking=True, **look)
    if t > 7:
        k = (t - 7) / 3
        draw_plane(d, lerp(-14, 70, k), lerp(30, 4, k))
    return img


def s_wake(t):
    img = Image.new("RGB", (SIZE, SIZE), (70, 80, 140))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 52, 63, 63], fill=(120, 80, 50))
    d.rectangle([40, 10, 56, 26], fill=(150, 200, 240))
    d.line([(48, 10), (48, 26)], fill=(230, 220, 200))
    d.line([(40, 18), (56, 18)], fill=(230, 220, 200))
    d.rectangle([40, 24, 56, 26], fill=SNOW)
    d.rectangle([20, 12, 29, 23], fill=(230, 180, 40))             # plakat
    d.ellipse([22, 14, 27, 19], fill=(200, 40, 50))
    d.rectangle([2, 42, 30, 52], fill=(120, 75, 35))               # postel
    d.rectangle([3, 39, 29, 43], fill=WHITE)
    d.rectangle([3, 36, 9, 40], fill=(230, 230, 240))
    if t < 2.6:
        d.rectangle([4, 33, 8, 37], fill=SKIN)
        d.rectangle([4, 32, 8, 33], fill=HAIR)
        d.line([(6, 35), (7, 35)], fill=BLACK)
        d.rectangle([9, 37, 29, 45], fill=(60, 120, 200))
        for i in range(3):
            ph = (t * 0.6 + i / 3) % 1
            draw_glyph(d, "Z", int(10 + ph * 10), int(26 - ph * 18), dim(WHITE, 1 - ph * 0.6))
        return img
    d.rectangle([9, 39, 29, 45], fill=(60, 120, 200))
    if t < 4:
        draw_kid(d, 34, 58, t, arms_up=True)
    elif t < 6.5:
        x = 34 + math.sin((t - 4) * 2) * 8
        face = 1 if math.cos((t - 4) * 2) > 0 else -1
        draw_kid(d, x, 58, t, face=face, walking=True)
        draw_glyph(d, "?", int(x) - 2, 34, YELLOW)
    else:
        jump = abs(math.sin((t - 6.5) * 5)) * 8
        draw_kid(d, 18, 40, t, arms_up=True, jump=jump, shout=True)
        draw_text(d, "YES!", 2, [YELLOW, (255, 90, 90), (90, 255, 120), LIGHT_BLUE], scale=2, wave=1.2, t=t)
    return img


def s_fun(t):
    img, d = draw_room(t, fire=1.0, day=True)
    if t < 4:
        d.rectangle([33, 50, 47, 51], fill=(150, 90, 40))           # stolek
        d.line([(35, 51), (35, 58)], fill=(110, 65, 30))
        d.line([(45, 51), (45, 58)], fill=(110, 65, 30))
        d.polygon([(36, 44), (44, 44), (42, 48), (38, 48)], fill=(170, 220, 240))
        d.rectangle([39, 48, 41, 49], fill=(170, 220, 240))
        left = 3 - int(t / 1.3)
        scoops = [((38, 42), (255, 150, 200)), ((42, 42), (250, 245, 230)), ((40, 39), (140, 80, 40))]
        for (sx, sy), c in scoops[:max(0, left)]:
            d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=c)
        if left >= 3:
            d.rectangle([40, 35, 41, 36], fill=RED)
        draw_kid(d, 28, 58, t, face=1, jump=abs(math.sin(t * 3)) * 1)
        sp = 40 if int(t * 3) % 2 else 34
        d.line([(32, 50), (sp, 44)], fill=(200, 200, 210))
    else:
        d.rectangle([30, 36, 46, 49], fill=(30, 30, 35))             # televize
        flick = [(80, 160, 255), (255, 120, 80), (120, 255, 140), (255, 230, 90)]
        d.rectangle([32, 38, 44, 47], fill=flick[int(t * 4) % 4])
        d.line([(34, 36), (31, 31)], fill=(90, 90, 90))
        d.line([(42, 36), (45, 31)], fill=(90, 90, 90))
        d.rectangle([33, 49, 43, 52], fill=(90, 55, 30))
        laugh = abs(math.sin(t * 6)) * 2 if int(t) % 2 else 0
        draw_kid(d, 24, 61, t, face=1, jump=laugh, shout=laugh > 0)
        d.ellipse([15, 57, 21, 61], fill=(220, 60, 60))              # popcorn
        d.point([(17, 56), (19, 56), (18, 55)], fill=(255, 245, 200))
    return img


def s_sled(t):
    img = Image.new("RGB", (SIZE, SIZE), (110, 60, 50))
    d = ImageDraw.Draw(img)
    for x in range(2, SIZE, 6):
        d.line([(x, 0), (x, 55)], fill=(125, 70, 58))
    d.rectangle([0, 56, 63, 63], fill=(130, 85, 45))
    d.rectangle([50, 26, 62, 56], fill=(200, 220, 250))             # otevrene dvere ven
    d.rectangle([50, 50, 62, 56], fill=WHITE)
    d.polygon([(50, 26), (45, 29), (45, 57), (50, 56)], fill=(110, 30, 30))
    for i in range(8):
        x0, y0 = i * 5, 18 + i * 5
        d.rectangle([x0, y0, x0 + 5, 63], fill=(140, 90, 45))
        d.line([(x0, y0), (x0 + 5, y0)], fill=(175, 120, 65))
    d.line([(2, 8), (40, 46)], fill=(90, 50, 25), width=2)
    for i in range(0, 40, 6):
        d.line([(2 + i, 8 + i), (2 + i, 18 + i)], fill=(90, 50, 25))
    if t < 0.8:
        sx, sy = 2.0, 18.0
    elif t < 3.2:
        k = (t - 0.8) / 2.4
        sx, sy = lerp(2, 42, k * k), lerp(18, 56, k * k)
    elif t < 4.2:
        k = (t - 3.2) / 1.0
        sx, sy = lerp(42, 66, k), 56 - math.sin(k * math.pi) * 6
    else:
        sx, sy = 99, 99
    if sx < 70:
        draw_kid(d, sx, sy - 2, t, arms_up=t > 0.8, shout=t > 0.8)
        d.line([(sx - 4, sy - 1), (sx + 4, sy - 1)], fill=RED, width=2)
        d.point((int(sx) + 5, int(sy) - 2), fill=RED)
    if t > 4.0:
        age = t - 4.0
        for i in range(10):
            a = i * math.pi / 9 + math.pi
            r = min(age, 0.6) * 12
            d.ellipse([56 + math.cos(a) * r - 1, 52 + math.sin(a) * r - 1,
                       56 + math.cos(a) * r + 1, 52 + math.sin(a) * r + 1], fill=WHITE)
        if t > 5:
            draw_sparkle(d, 56, 46, int(t * 5) % 3, YELLOW)
    return img


def s_scout(t):
    img, d = night_sky(t)
    draw_house(d, t)
    if t < 3:
        vx = lerp(-28, 20, t / 3)
    elif t < 7.5:
        vx = 20
    else:
        vx = lerp(20, 70, (t - 7.5) / 2.5)
    if 3.5 < t < 7.2:                                               # baterka
        ex = lerp(14, 50, (math.sin((t - 3.5) * 1.5) + 1) / 2)
        sx, sy = vx + 8, 54
        d.polygon([(sx, sy), (ex - 4, 30), (ex + 4, 30)], fill=(150, 145, 95))
        d.ellipse([ex - 4, 27, ex + 4, 33], fill=(230, 220, 150))
    if t > 4:                                                       # kluk v okne
        d.rectangle([44, 33, 47, 35], fill=SKIN)
        d.line([(44, 32), (47, 32)], fill=HAIR)
        d.point((45, 34), fill=BLACK)
        if t > 5:
            d.rectangle([53, 22, 54, 26], fill=YELLOW)
            d.rectangle([53, 28, 54, 29], fill=YELLOW)
    draw_van(d, vx, 63, (90, 80, 70), t=t, moving=t < 3 or t > 7.5, burglars=True)
    draw_snow(d, t, 20)
    return img


def s_plan(t):
    img = Image.new("RGB", (SIZE, SIZE), (120, 75, 40))
    d = ImageDraw.Draw(img)
    for y in range(4, SIZE, 9):
        d.line([(0, y), (63, y)], fill=(105, 64, 33))
    d.rectangle([5, 14, 58, 61], fill=(245, 240, 225))
    d.line([(31, 16), (31, 59)], fill=(200, 195, 185))
    d.line([(7, 37), (56, 37)], fill=(200, 195, 185))
    draw_text(d, "PLAN", 1, [RED], scale=2, wave=0.6, t=t)
    times = [1.0, 3.0, 5.0, 7.0]

    def icon_cars(cx, cy):
        for i, c in enumerate(((220, 40, 40), (40, 90, 220))):
            x = cx - 8 + i * 9
            d.rectangle([x, cy, x + 6, cy + 2], fill=c)
            d.rectangle([x + 1, cy - 2, x + 4, cy], fill=c)
            d.point([(x + 1, cy + 3), (x + 5, cy + 3)], fill=BLACK)

    def icon_can(cx, cy):
        px = cx + math.sin(t * 3) * 3
        d.line([(cx, cy - 12), (px, cy - 2)], fill=(120, 100, 70))
        d.rectangle([px - 3, cy - 2, px + 3, cy + 5], fill=(170, 170, 185))
        d.rectangle([px - 3, cy - 2, px + 3, cy - 1], fill=(40, 90, 220))

    def icon_ice(cx, cy):
        d.rectangle([cx - 8, cy, cx + 8, cy + 3], fill=(150, 150, 155))
        d.rectangle([cx - 5, cy - 3, cx + 8, cy], fill=(150, 150, 155))
        d.line([(cx - 8, cy), (cx + 8, cy)], fill=(140, 210, 255))
        d.line([(cx - 5, cy - 3), (cx + 8, cy - 3)], fill=(140, 210, 255))
        draw_sparkle(d, cx + int(math.sin(t * 2) * 5), cy - 6, int(t * 5) % 2, LIGHT_BLUE)

    def icon_feathers(cx, cy):
        d.rectangle([cx - 6, cy - 3, cx + 6, cy + 3], fill=(220, 220, 235))
        d.rectangle([cx - 5, cy - 2, cx + 5, cy + 2], fill=WHITE)
        for i in range(4):
            ph = (t * 0.5 + i / 4) % 1
            d.line([(cx - 6 + i * 4, cy - 5 - ph * 6), (cx - 4 + i * 4, cy - 6 - ph * 6)], fill=(150, 150, 170))

    icons = [(icon_cars, 18, 27), (icon_can, 44, 27), (icon_ice, 18, 50), (icon_feathers, 44, 50)]
    for (fn, cx, cy), start in zip(icons, times):
        if t > start:
            fn(cx, cy)
            if t < start + 0.5:
                draw_sparkle(d, cx, cy - 4, 3, GOLD)
        if t > start + 0.8:                                         # fajfka
            d.line([(cx + 8, cy - 8), (cx + 10, cy - 6), (cx + 13, cy - 11)], fill=(30, 160, 60), width=2)
    return img


def s_ice(t):
    img = Image.new("RGB", (SIZE, SIZE), (160, 85, 65))
    d = ImageDraw.Draw(img)
    for y in range(3, 50, 5):
        d.line([(0, y), (63, y)], fill=(140, 72, 55))
    d.rectangle([24, 14, 40, 50], fill=(110, 30, 30))
    d.rectangle([26, 17, 38, 30], outline=(85, 20, 20))
    d.rectangle([26, 34, 38, 47], outline=(85, 20, 20))
    d.ellipse([28, 18, 36, 26], outline=GREEN, width=2)
    d.point([(31, 26), (33, 26), (32, 27)], fill=RED)
    d.point((37, 33), fill=GOLD)
    d.rectangle([44, 20, 47, 26], fill=(255, 220, 110))
    d.rectangle([16, 50, 48, 54], fill=(150, 150, 155))
    d.rectangle([10, 54, 54, 58], fill=(135, 135, 140))
    d.rectangle([0, 58, 63, 63], fill=SNOW_NIGHT)
    d.line([(16, 50), (48, 50)], fill=(170, 225, 255), width=2)
    d.line([(10, 54), (54, 54)], fill=(170, 225, 255), width=2)
    rnd = random.Random(int(t * 5))
    for _ in range(3):
        draw_sparkle(d, rnd.randint(12, 52), rnd.choice((50, 54)), 1, WHITE)

    def burglar(look, x, ground, start, face=1):
        if t < start:
            draw_adult(d, lerp(-8, x, t / start) if start == 2.6 else lerp(-8, x, (t - 4.5) / 2.0),
                       ground, t, walking=True, face=face, **look)
            return
        ang = lerp(0, 90, (t - start) / 0.35)
        paste_fallen(img, lambda dd, xx, ff: draw_adult(dd, xx, ff, t, face=face, **look), x, ground - 3, ang)
        if t > start + 0.4:
            dizzy(d, x - 19, ground - 6, t)

    burglar(SHORT, 18, 58, 2.6)
    if t > 4.5:
        burglar(TALL, 30, 54, 6.5)
    return img


def s_paint(t):
    img, d = hall_bg(t)
    for cx, c in ((22, (220, 40, 40)), (27, (40, 90, 220)), (33, (240, 200, 40))):
        d.rectangle([cx, 51, cx + 3, 53], fill=c)
        d.point([(cx, 54), (cx + 3, 54)], fill=BLACK)
    if t < 6.4:
        theta = 1.2
    else:
        dt = t - 6.4
        theta = 1.2 * math.cos(dt * 3.5) * math.exp(-dt * 0.3)
    cx, cy = 30 + math.sin(theta) * 26, math.cos(theta) * 26
    d.line([(30, 0), (cx, cy)], fill=(200, 190, 150))
    d.rectangle([cx - 3, cy, cx + 3, cy + 6], fill=(185, 185, 200))
    d.rectangle([cx - 3, cy, cx + 3, cy + 1], fill=(40, 90, 220))
    hit = 6.85
    kid_x = 58
    draw_kid(d, kid_x, 29, t, face=-1, arms_up=t > hit, jump=abs(math.sin(t * 6)) * 2 if t > hit else 0)
    if t < hit:
        if t < 3:
            x = lerp(8, 24, t / 3)
            draw_adult(d, x, 54, t, walking=True, **TALL)
        elif t < 5.5:
            jump = abs(math.sin(t * 8)) * 4
            face = 1 if int(t * 3) % 2 else -1
            draw_adult(d, 25, 54, t, jump=jump, face=face, **TALL)
            draw_glyph(d, "!", 30, 18, YELLOW, 2)
        else:
            x = lerp(25, 31, (t - 5.5) / 1.3)
            draw_adult(d, x, 54, t, walking=True, **TALL)
    else:
        ang = lerp(0, 90, (t - hit) / 0.35)
        paste_fallen(img, lambda dd, xx, ff: draw_adult(dd, xx, ff, t, **TALL), 31, 51, ang)
        if t > hit + 0.4:
            d.rectangle([10, 47, 13, 49], fill=(40, 90, 220))
            dizzy(d, 12, 46, t)
    return img


def s_feathers(t):
    img, d = hall_bg(t)
    burst = 3.4
    if t < 2.5:
        x = lerp(8, 28, t / 2.5)
        draw_adult(d, x, 54, t, walking=True, **SHORT)
    else:
        sneeze = t > 7 and int(t * 4) % 2
        draw_adult(d, 28, 54, t, feathers=clamp((t - burst - 0.6) / 1.5), arms_up=t > burst, jump=1 if sneeze else 0, **SHORT)
        if t > 7:
            draw_glyph(d, "!", 34, 22, YELLOW, 2)
    d.rectangle([31, 2, 37, 7], fill=(150, 150, 160))               # kbelik s lepidlem
    if 2.6 < t < 3.2:
        d.line([(34, 7), (29, 30)], fill=(240, 230, 150), width=2)
    if t < burst:                                                   # polstar
        d.line([(24, 0), (24, 8)], fill=(200, 190, 150))
        d.rectangle([20, 8, 28, 13], fill=(230, 230, 240))
    else:
        rnd = random.Random(4)
        age = t - burst
        for _ in range(40):
            a, sp = rnd.uniform(0, 2 * math.pi), rnd.uniform(4, 22)
            px = 24 + math.cos(a) * sp * min(age, 1.0) + math.sin(age * 3 + sp) * 2
            py = 11 + math.sin(a) * sp * min(age, 1.0) + age * 4
            if py < 53:
                d.point((int(px), int(py)), fill=WHITE)
    draw_kid(d, 58, 29, t, face=-1, arms_up=t > burst, jump=abs(math.sin(t * 6)) * 2 if t > burst else 0)
    if 3.0 < t < burst:
        d.line([(55, 20), (28, 9)], fill=(200, 190, 150))
    return img


def s_zip(t):
    img, d = night_sky(t)
    draw_house(d, t, ox=-22)
    d.rectangle([50, 20, 54, 63], fill=(90, 55, 30))                # strom a domek
    d.line([(52, 30), (62, 22)], fill=(90, 55, 30), width=2)
    d.rectangle([42, 26, 63, 28], fill=(130, 85, 45))
    d.rectangle([46, 15, 60, 26], fill=(150, 100, 55))
    d.polygon([(44, 15), (53, 8), (62, 15)], fill=(110, 50, 40))
    d.line([(44, 15), (53, 8), (62, 15)], fill=SNOW)
    d.rectangle([51, 19, 55, 26], fill=(40, 25, 15))
    cut = 6.0
    a, b = (12, 19), (46, 27)
    if t < cut:
        d.line([a, b], fill=(220, 200, 150))
    else:
        d.line([a, (15, 40)], fill=(220, 200, 150))
    if t < 1:
        d.rectangle([10, 18, 13, 21], fill=SKIN)
    elif t < 3.5:
        k = (t - 1) / 2.5
        x, y = lerp(a[0], b[0], k), lerp(a[1], b[1], k)
        draw_kid(d, x, y + 15, t, arms_up=True, shout=True)
    else:
        draw_kid(d, 50, 26, t, face=-1, arms_up=t > 6.8, jump=abs(math.sin(t * 6)) * 2 if t > 6.8 else 0)
        if 5.4 < t < 6.2:
            d.line([(46, 24), (44, 28)], fill=(200, 200, 210))
            d.line([(44, 24), (46, 28)], fill=(200, 200, 210))
    if 4 < t < cut:
        k = clamp((t - 4) / 1.5)
        x, y = lerp(12, 20, k), lerp(19, 21, k)
        draw_adult(d, x, y + 22, t, arms_up=True, **TALL)
    elif cut <= t < 6.8:
        k = (t - cut) / 0.8
        draw_adult(d, 20, lerp(43, 66, k * k), t, arms_up=True, **TALL)
    d.ellipse([12, 54, 34, 68], fill=SNOW)                         # zavej
    if t >= 6.8:
        d.line([(21, 54), (20, 47)], fill=(50, 50, 60), width=2)
        d.line([(25, 54), (26, 47)], fill=(50, 50, 60), width=2)
        dizzy(d, 23, 48, t)
        age = t - 6.8
        if age < 0.6:
            for i in range(10):
                an = i * math.pi / 9 + math.pi
                r = age * 20
                d.ellipse([23 + math.cos(an) * r - 1, 54 + math.sin(an) * r - 1,
                           23 + math.cos(an) * r + 1, 54 + math.sin(an) * r + 1], fill=WHITE)
    draw_snow(d, t, 16)
    return img


def s_police(t):
    img, d = night_sky(t)
    draw_house(d, t)
    if t < 2.5:
        px = lerp(66, 36, 1 - (1 - t / 2.5) ** 2)
    elif t < 6.5:
        px = 36
    else:
        px = lerp(36, -30, (t - 6.5) / 3)
    draw_police(d, px, 63, t)
    for i, look in enumerate((TALL, SHORT)):
        k = clamp((t - 2.6 - i * 1.0) / 1.6)
        if 0 < k < 1:
            draw_adult(d, lerp(30, 42, k), 59, t, walking=True, arms_behind=True, face=1, **look)
    k = clamp((t - 3.0) / 2.8)
    if 0 < k < 1:
        draw_adult(d, lerp(24, 42, k), 60, t, walking=True, face=1, **COP)
    if t > 5.0:
        draw_kid(d, 32, 56, t, arms_up=True, jump=abs(math.sin(t * 5)) * 2)
    draw_snow(d, t, 16)
    if t < 9:
        tint = (255, 0, 0) if int(t * 4) % 2 else (0, 60, 255)
        img = Image.blend(img, Image.new("RGB", img.size, tint), 0.12)
    return img


def s_return(t):
    img, d = day_sky()
    draw_house(d, t, lit=False, night=False)
    vx = lerp(-30, 2, 1 - (1 - clamp(t / 2.5)) ** 2)
    draw_van(d, vx, 63, (90, 140, 200), moving=t < 2.5, t=t)
    if t > 2.5:
        k = clamp((t - 2.5) / 1.5)
        draw_adult(d, lerp(26, 12, k), 61, t, walking=k < 1, face=1, **DAD)
        draw_kid(d, lerp(26, 6, k), 61, t, walking=k < 1, sweater=(60, 170, 80))
        draw_kid(d, lerp(26, 44, k), 61, t, walking=k < 1, face=-1, sweater=(240, 140, 40))
        mk = clamp((t - 2.8) / 2.0)
        draw_adult(d, lerp(26, 24, mk), 61, t, walking=mk < 1, face=1, arms_up=t > 5.2, **MOM)
    if t > 3:
        k = clamp((t - 3) / 2.0)
        draw_kid(d, lerp(32, 28, k), lerp(56, 61, k), t, face=-1, walking=k < 1, arms_up=t > 5.2)
    if t > 5.5:
        beat = 1 + 0.15 * max(0.0, math.sin(t * 7))
        draw_heart(d, 26, 32, 0.32 * beat, (240, 30, 60))
        for i in range(6):
            draw_sparkle(d, (i * 19 + 5) % 56 + 4, (i * 11 + 3) % 24 + 2, int((t * 5 + i) % 3), GOLD)
    draw_snow(d, t, 18)
    return img


def s_end(t):
    img, d = draw_room(t, fire=1.0, day=False)
    draw_gift(d, 38, 50, 8, 6)
    draw_gift(d, 52, 52, 7, 5)
    if t > 0.5:
        draw_text(d, "THE", 4, [GOLD], scale=2, wave=0.8, t=t)
    if t > 1.2:
        draw_text(d, "END", 22, [RED, WHITE, (60, 230, 90)], scale=2, wave=0.8, t=t + 1)
    draw_snow(d, t, 14)
    return img


# (funkce sceny, delka v sekundach)
SCENES = [
    (s_title, 7.0),
    (s_leave, 10.0),
    (s_wake, 10.0),
    (s_fun, 8.0),
    (s_sled, 7.0),
    (s_scout, 10.0),
    (s_plan, 10.0),
    (s_ice, 10.0),
    (s_paint, 11.0),
    (s_feathers, 9.0),
    (s_zip, 10.0),
    (s_police, 10.0),
    (s_return, 11.0),
    (s_end, 6.0),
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
                   help="od ktere sceny zacit (1-%d)" % len(SCENES))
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
