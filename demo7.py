#!/usr/bin/env python3
"""Demo 7 pro Waveshare RGB-Matrix 64x64: STAR SAGA - vesmirna saga v sesti dilech.

Vlastni postavy a lode; dej volne sleduje klasickou vesmirnou ságu:
  I    chlapec z poustni planety vyhraje zavod a odchazi s ucitelem
  II   valka: modri vojaci proti robotum, hrdina s modrym mecem
  III  souboj u lavy, hrdina propadne temnote a vstane jako temny rytir;
       narodi se dvojcata a kazde odleti na jinou planetu
  IV   syn na poustni planete dostane mec; vesmirna bitva a zniceni prstencove stanice
  V    ledova planeta a obri pavoukovity kracej; mudrc v bazinach; odhaleni "FATHER?"
  VI   vladce s bleskem, temny rytir zachrani syna a obrati se k dobru; oslava
Pouziva pomocne funkce z demo5.py (musi lezet ve stejne slozce).

Spusteni na Raspberry Pi:
    sudo python3 demo7.py
    sudo python3 demo7.py --scene 7          # od sceny 7
    python3 demo7.py --gif saga.gif          # nahled bez displeje
"""
import argparse
import math
import random
import time

from PIL import Image, ImageDraw

from demo5 import (BLACK, GOLD, GREEN, LIGHT_BLUE, RED, SKIN, WHITE, YELLOW, FADE, FONT, SIZE,
                   BRIGHTNESS, CHAIN, COLS, GPIO_MAPPING, NO_HARDWARE_PULSE, ROWS, SLOWDOWN_GPIO,
                   clamp, draw_snow, draw_sparkle, draw_stars, draw_text, gradient, lerp)

FONT["G"] = ["01110", "10001", "10000", "10111", "10001", "10001", "01111"]
FONT["V"] = ["10001", "10001", "10001", "10001", "10001", "01010", "00100"]
FONT["F"] = ["11111", "10000", "10000", "11110", "10000", "10000", "10000"]
FONT["?"] = ["01110", "10001", "00001", "00010", "00100", "00000", "00100"]
FONT["-"] = ["00000", "00000", "00000", "11111", "00000", "00000", "00000"]

CARD = 1.8                       # delka uvodni karty dilu (s)
BLUE_BLADE = (60, 140, 255)
RED_BLADE = (255, 40, 40)
HERO_HAIR = (230, 120, 30)       # otec (dily I-III)
SON_HAIR = (250, 215, 90)        # syn (dily IV-VI)


def mix(c, o, k):
    k = clamp(k)
    return tuple(int(c[i] + (o[i] - c[i]) * k) for i in range(3))


def dim(c, k):
    return tuple(int(v * k) for v in c)


# ---------------------------------------------------------------- postavy

def draw_blade(d, p, ang, face, color, length=11):
    """Svetelny mec z bodu p; ang = uhel od svisle osy smerem, kam se postava diva."""
    if length <= 0:
        return p
    e = (p[0] + math.sin(ang) * face * length, p[1] - math.cos(ang) * length)
    d.line([p, e], fill=dim(color, 0.5), width=3)
    d.line([p, e], fill=mix(color, WHITE, 0.5))
    d.point((int(p[0]), int(p[1])), fill=(160, 160, 170))
    return e


def draw_person(d, x, feet, t, robe, hair, face=1, walking=False, hood=False, beard=False,
                small=False, blade=None, ang=0.5, blade_len=11, arm_up=False, jump=0,
                skin=SKIN, legs=(70, 50, 35)):
    """Obecna postava v plasti. Vraci pozici ruky."""
    x, feet = int(x), int(feet - jump)
    k = 3 if small else 0

    def u(n):
        return feet - n + k

    step = int(t * 7) % 2 if walking else 0
    d.line([(x - 1, feet - 4), (x - 1 - step, feet)], fill=legs)
    d.line([(x + 1, feet - 4), (x + 1 + (1 - step if walking else 0), feet)], fill=legs)
    d.polygon([(x - 2, u(12)), (x + 2, u(12)), (x + 3, feet - 3), (x - 3, feet - 3)], fill=robe)
    belt = (u(12) + feet - 3) // 2
    d.line([(x - 2, belt), (x + 2, belt)], fill=dim(robe, 0.55))
    d.rectangle([x - 2, u(17), x + 2, u(13)], fill=skin)
    if hood:
        d.rectangle([x - 3, u(18), x + 3, u(13)], fill=dim(robe, 0.85))
        d.rectangle([x - 1 + face, u(16), x + 1 + face, u(13)], fill=skin)
    else:
        d.rectangle([x - 2, u(18), x + 2, u(17)], fill=hair)
        d.line([(x - face * 2, u(16)), (x - face * 2, u(15))], fill=hair)
    d.point((x + face, u(15)), fill=BLACK)
    if beard:
        d.rectangle([x - 2, u(14), x + 2, u(12)], fill=(225, 225, 225))
    hand = (x + face * 3, u(19)) if arm_up else (x + face * 4, u(9))
    d.line([(x + face, u(11)), hand], fill=dim(robe, 0.7))
    d.point(hand, fill=skin)
    if blade:
        draw_blade(d, hand, ang, face, blade, blade_len)
    return hand


def draw_knight(d, x, feet, t, face=1, visor=(255, 30, 30), blade=None, ang=0.5,
                kneel=False, arm_out=False):
    """Temny rytir: tmave brneni, plast, helma s hrebenem a svitici pruhledi."""
    x, feet = int(x), int(feet) + (3 if kneel else 0)
    armor, dark = (75, 75, 90), (25, 25, 35)
    hem = feet - (3 if kneel else 0)
    d.polygon([(x - 3, feet - 14), (x + 3, feet - 14), (x + 6, hem), (x - 6, hem)], fill=dark)
    if not kneel:
        d.rectangle([x - 2, feet - 5, x - 1, feet], fill=armor)
        d.rectangle([x + 1, feet - 5, x + 2, feet], fill=armor)
    d.rectangle([x - 3, feet - 14, x + 3, feet - 5], fill=armor)
    d.point((x - 1, feet - 10), fill=RED)
    d.point((x, feet - 10), fill=GREEN)
    d.point((x + 1, feet - 10), fill=LIGHT_BLUE)
    d.line([(x - 3, feet - 7), (x + 3, feet - 7)], fill=dark)
    d.ellipse([x - 3, feet - 20, x + 3, feet - 14], fill=(95, 95, 110))
    d.line([(x, feet - 22), (x, feet - 20)], fill=(130, 130, 145))
    d.line([(x - 2 + face, feet - 17), (x + 1 + face, feet - 17)], fill=visor)
    hand = (x + face * 6, feet - 14) if arm_out else (x + face * 4, feet - 9)
    d.line([(x + face * 2, feet - 12), hand], fill=armor, width=2)
    if blade:
        draw_blade(d, hand, ang, face, blade)
    return hand


def draw_sage(d, x, feet, t, glow=0.0):
    """Maly stary mudrc s bilym vousem a holi se zarici koulí."""
    x, feet = int(x), int(feet)
    d.polygon([(x - 2, feet - 7), (x + 2, feet - 7), (x + 4, feet), (x - 4, feet)], fill=(120, 105, 80))
    d.rectangle([x - 2, feet - 11, x + 2, feet - 7], fill=(225, 190, 160))
    d.line([(x - 3, feet - 11), (x + 3, feet - 11)], fill=WHITE)
    d.point([(x - 1, feet - 9), (x + 1, feet - 9)], fill=BLACK)
    d.polygon([(x - 2, feet - 7), (x + 2, feet - 7), (x, feet - 3)], fill=(235, 235, 235))
    d.line([(x + 5, feet), (x + 5, feet - 14)], fill=(140, 95, 45))
    r = 1 + int(glow * 2)
    d.ellipse([x + 5 - r, feet - 15 - r, x + 5 + r, feet - 15 + r], fill=mix((40, 200, 220), WHITE, glow * 0.5))


def draw_ruler(d, x, feet, t, face=-1):
    """Zly vladce v cernem plasti s kapuci. Vraci pozici ruky."""
    x, feet = int(x), int(feet)
    robe = (20, 15, 25)
    d.polygon([(x - 3, feet - 15), (x + 3, feet - 15), (x + 5, feet), (x - 5, feet)], fill=robe)
    d.rectangle([x - 3, feet - 20, x + 3, feet - 14], fill=(40, 34, 52))
    d.rectangle([x - 1 + face, feet - 18, x + 1 + face, feet - 15], fill=(200, 200, 185))
    d.point((x + face, feet - 17), fill=(255, 200, 0))
    hand = (x + face * 5, feet - 11)
    d.line([(x + face, feet - 12), hand], fill=(45, 38, 58))
    d.point(hand, fill=(200, 200, 185))
    return hand


def draw_lightning(d, a, b, t, seed=0):
    rnd = random.Random(int(t * 25) * 7 + seed)
    pts = [a]
    for i in range(1, 7):
        k = i / 7
        pts.append((lerp(a[0], b[0], k) + rnd.uniform(-3, 3), lerp(a[1], b[1], k) + rnd.uniform(-3, 3)))
    pts.append(b)
    d.line(pts, fill=(140, 60, 255), width=2)
    d.line(pts, fill=(230, 200, 255))


def draw_trooper(d, x, feet, t):
    """Modry vojak s zlutym hledim."""
    x, feet = int(x), int(feet)
    step = int(t * 5) % 2
    armor = (70, 120, 210)
    d.line([(x - 1, feet - 3), (x - 1 - step, feet)], fill=dim(armor, 0.6))
    d.line([(x + 1, feet - 3), (x + 1 + step, feet)], fill=dim(armor, 0.6))
    d.rectangle([x - 2, feet - 8, x + 2, feet - 3], fill=armor)
    d.rectangle([x - 2, feet - 12, x + 2, feet - 9], fill=mix(armor, WHITE, 0.25))
    d.line([(x - 1, feet - 11), (x + 2, feet - 11)], fill=(255, 210, 60))
    d.line([(x + 1, feet - 6), (x + 5, feet - 6)], fill=(50, 50, 55))


def draw_droid(d, x, feet, t):
    """Hubeny sedy robot (diva se doleva)."""
    x, feet = int(x), int(feet)
    step = int(t * 5 + 1) % 2
    grey = (170, 165, 150)
    d.line([(x - 1, feet - 4), (x - 1 - step, feet)], fill=grey)
    d.line([(x + 1, feet - 4), (x + 1 + step, feet)], fill=grey)
    d.rectangle([x - 1, feet - 9, x + 1, feet - 4], fill=grey)
    d.ellipse([x - 3, feet - 13, x + 1, feet - 10], fill=grey)
    d.point((x - 2, feet - 12), fill=RED)
    d.line([(x - 1, feet - 7), (x - 5, feet - 7)], fill=(90, 90, 95))


def draw_bike(d, x, y, rider=True):
    """Zavodni vznasedlo."""
    x, y = int(x), int(y)
    d.line([(x, y + 5), (x + 13, y + 5)], fill=(180, 140, 80))
    d.polygon([(x, y - 1), (x + 11, y - 2), (x + 15, y), (x + 11, y + 2), (x, y + 1)], fill=(230, 110, 30))
    d.line([(x + 2, y), (x + 10, y)], fill=(255, 200, 80))
    d.rectangle([x - 3, y - 2, x, y + 2], fill=(120, 120, 130))
    d.point((x - 4, y), fill=YELLOW)
    if rider:
        d.rectangle([x + 5, y - 5, x + 7, y - 2], fill=(200, 170, 120))
        d.rectangle([x + 6, y - 8, x + 8, y - 6], fill=SKIN)
        d.line([(x + 6, y - 9), (x + 8, y - 9)], fill=HERO_HAIR)


def draw_fighter(d, x, y, color=(215, 215, 225), face=1, s=1):
    """Mala stihacka (vlastni design)."""
    def p(dx, dy):
        return (x + dx * face * s, y + dy * s)

    d.polygon([p(-1, -1), p(-4, -5), p(-3, -1)], fill=dim(color, 0.7))
    d.polygon([p(-1, 1), p(-4, 5), p(-3, 1)], fill=dim(color, 0.7))
    d.polygon([p(6, 0), p(-4, -2), p(-4, 2)], fill=color)
    d.line([p(-3, 0), p(4, 0)], fill=(220, 60, 50))
    d.point((int(p(2, -1)[0]), int(p(2, -1)[1])), fill=(80, 160, 255))
    ex, ey = p(-5, 0)
    d.ellipse([ex - s, ey - s, ex + s, ey + s], fill=(255, 150, 40))


def draw_enemy(d, x, y, t):
    """Nepratelsky sestiuhelnikovy stroj."""
    pts = [(x + math.cos(a) * 4, y + math.sin(a) * 3) for a in [i * math.pi / 3 for i in range(6)]]
    d.polygon(pts, fill=(90, 90, 100))
    d.line([(x - 4, y - 4), (x - 4, y + 4)], fill=(60, 60, 70))
    d.line([(x + 4, y - 4), (x + 4, y + 4)], fill=(60, 60, 70))
    d.point((int(x), int(y)), fill=RED)


def draw_station(d, cx, cy, r, t, built=1.0):
    """Prstencova bitevni stanice (vlastni design)."""
    rot = t * 0.4
    for i in range(6):
        a = rot + i * math.pi / 3
        d.line([(cx + math.cos(a) * r * 0.3, cy + math.sin(a) * r * 0.3),
                (cx + math.cos(a) * r, cy + math.sin(a) * r)], fill=(90, 90, 105))
    box = [cx - r, cy - r, cx + r, cy + r]
    if built >= 1:
        d.ellipse(box, outline=(150, 150, 165), width=3)
    else:
        d.arc(box, 0, int(360 * built), fill=(150, 150, 165), width=3)
    d.ellipse([cx - r * 0.3, cy - r * 0.3, cx + r * 0.3, cy + r * 0.3], fill=(70, 70, 85))
    d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(255, int(40 + 40 * math.sin(t * 5)), 30))
    for i in range(8):
        a = -rot * 1.5 + i * math.pi / 4
        if i / 8 <= built:
            d.point((int(cx + math.cos(a) * r), int(cy + math.sin(a) * r)), fill=YELLOW)


def draw_explosion(d, cx, cy, age, size=1.0):
    if age < 0 or age > 2.5:
        return
    rnd = random.Random(11)
    for _ in range(30):
        a, sp = rnd.uniform(0, 2 * math.pi), rnd.uniform(8, 30) * size
        if age < 2.2:
            c = (255, max(0, int(230 - age * 100)), max(0, int(120 - age * 80)))
            d.point((int(cx + math.cos(a) * sp * age), int(cy + math.sin(a) * sp * age)), fill=c)
    if age < 0.9:
        rr = (6 + age * 26) * size
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(255, 170, 60), width=2)
        f = 1 - age / 0.9
        r2 = (4 + age * 10) * size * f + 1
        d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], fill=mix((255, 140, 40), WHITE, f))


def draw_crawler(d, x, y, t, fallen=0.0):
    """Obri sestinohy ledovy kracej."""
    x, y = int(x), int(y + fallen * 12)
    body, dark = (115, 105, 100), (70, 65, 62)
    if fallen < 1:
        for i in range(3):
            lx = x - 10 + i * 10
            sw = math.sin(t * 4 + i * 2.1) * 3 * (1 - fallen)
            ln = 14 * (1 - fallen)
            knee = (lx + sw - 3, y + 3 + ln * 0.5)
            d.line([(lx, y + 3), knee], fill=dark, width=2)
            d.line([knee, (lx + sw, y + 3 + ln)], fill=dark, width=2)
    d.ellipse([x - 14, y - 8, x + 14, y + 5], fill=body)
    d.arc([x - 14, y - 8, x + 14, y + 5], 200, 340, fill=(160, 150, 145))
    for i in range(3):
        d.line([(x - 8 + i * 8, y - 7), (x - 8 + i * 8, y + 4)], fill=dark)
    d.ellipse([x - 22, y - 5, x - 12, y + 3], fill=body)
    d.point([(x - 20, y - 2), (x - 17, y - 2)], fill=RED)
    d.line([(x - 22, y + 1), (x - 26, y + 2)], fill=dark)


def draw_q(d, x, y, color=WHITE, s=2):
    for gy, row in enumerate(FONT["?"]):
        for gx, bit in enumerate(row):
            if bit == "1":
                d.rectangle([x + gx * s, y + gy * s, x + gx * s + s - 1, y + gy * s + s - 1], fill=color)


def clash(d, t, xa, xb, feet, a_kw, b_draw):
    """Souboj dvou postav; a_kw = parametry pro draw_person, b_draw(ang) nakresli soupere."""
    ph = t * 7
    draw_person(d, xa, feet, t, ang=0.6 + 0.6 * math.sin(ph), **a_kw)
    b_draw(0.6 + 0.6 * math.sin(ph + math.pi))
    if math.sin(ph) > 0.85:
        draw_sparkle(d, (xa + xb) // 2, feet - 13, 2, WHITE)


# ---------------------------------------------------------------- kulisy

def desert_bg(t, sunset=0.0):
    img = gradient(mix((90, 150, 220), (70, 30, 80), sunset), mix((250, 220, 160), (250, 140, 60), sunset))
    d = ImageDraw.Draw(img)
    s1, s2 = lerp(12, 44, sunset), lerp(18, 50, sunset)
    d.ellipse([36, s1 - 5, 46, s1 + 5], fill=(255, 240, 180))
    d.ellipse([49, s2 - 3, 55, s2 + 3], fill=(255, 200, 120))
    d.ellipse([-30, 44, 40, 90], fill=mix((225, 180, 110), (170, 100, 60), sunset))
    d.ellipse([20, 48, 100, 95], fill=mix((205, 160, 95), (140, 80, 50), sunset))
    d.chord([4, 40, 18, 54], 180, 360, fill=mix((230, 215, 190), (150, 110, 90), sunset))
    d.rectangle([9, 44, 12, 47], fill=(40, 30, 30))
    return img, d


def chapter_card(numeral, t):
    img = Image.new("RGB", (SIZE, SIZE), (0, 0, 8))
    d = ImageDraw.Draw(img)
    draw_stars(d, t, 30, ymax=64)
    draw_text(d, numeral, 21, [GOLD], scale=3)
    return img


def chapter(numeral, fn):
    def scene(t):
        return chapter_card(numeral, t) if t < CARD else fn(t - CARD)
    return scene


# ---------------------------------------------------------------- sceny

def scene_title(t):
    img = Image.new("RGB", (SIZE, SIZE), (0, 0, 8))
    d = ImageDraw.Draw(img)
    for i in range(45):                                          # let hyperprostorem
        a = i * 2.39996
        ph = (t * 0.5 + i * 0.618) % 1
        r1 = ph * ph * 48
        c = int(60 + 195 * ph)
        d.line([(32 + math.cos(a) * r1 * 0.75, 32 + math.sin(a) * r1 * 0.75),
                (32 + math.cos(a) * r1, 32 + math.sin(a) * r1)], fill=(c, c, min(255, c + 30)))
    if t > 1.2:
        draw_text(d, "STAR", 12, [GOLD], scale=2, wave=0.8, t=t)
    if t > 2.0:
        draw_text(d, "SAGA", 30, [GOLD], scale=2, wave=0.8, t=t + 1)
    if t > 3.0:
        draw_text(d, "I-VI", 52, [WHITE])
    return img


def ep1_race(t):
    """I: chlapec vyhraje zavod a odchazi s ucitelem (8 s)."""
    img, d = desert_bg(t)
    d.line([(50, 36), (50, 52)], fill=(80, 60, 40))               # cilova vlajka
    for i in range(3):
        for j in range(2):
            d.rectangle([51 + i * 2, 36 + j * 2, 52 + i * 2, 37 + j * 2],
                        fill=WHITE if (i + j) % 2 else BLACK)
    boy = dict(robe=(200, 170, 120), hair=HERO_HAIR, small=True)
    if t < 3.2:
        k = clamp((t - 0.4) / 2.6)
        bx = lerp(-20, 38, 1 - (1 - k) ** 2)
        by = 46 + math.sin(t * 25) * 0.6
        if k < 1:
            for i in range(6):
                d.point((int(bx - 5 - i * 3), int(by + 2 + i % 2)), fill=(235, 205, 145))
        draw_bike(d, bx, by)
        return img
    draw_bike(d, 38, 46, rider=False)
    if t < 6.3:
        jump = abs(math.sin((t - 3.2) * 7)) * 3 if t < 5 else 0
        draw_person(d, 34, 58, t, arm_up=t < 5, jump=jump, face=-1 if t > 4.4 else 1, **boy)
        if t > 4.0:
            k = clamp((t - 4.0) / 2.0)
            draw_person(d, lerp(-6, 24, k), 58, t, robe=(130, 95, 60), hair=(110, 70, 40), walking=k < 1)
    else:
        off = (t - 6.3) * 14
        draw_person(d, 34 + off, 58, t, walking=True, **boy)
        draw_person(d, 24 + off, 58, t, robe=(130, 95, 60), hair=(110, 70, 40), walking=True)
    return img


def ep2_war(t):
    """II: zacina valka (8 s)."""
    img = gradient((110, 55, 45), (210, 130, 80))
    d = ImageDraw.Draw(img)
    d.ellipse([44, 4, 58, 18], fill=(230, 170, 120))
    d.rectangle([0, 50, 63, 63], fill=(150, 90, 50))
    d.polygon([(6, 50), (9, 30), (12, 50)], fill=(120, 70, 40))
    d.polygon([(54, 50), (57, 34), (61, 50)], fill=(120, 70, 40))
    fx = (t * 18) % 90 - 15
    draw_fighter(d, fx, 12)
    draw_fighter(d, fx - 12, 18)
    for i in range(5):
        draw_trooper(d, 2 + i * 6 + int(t * 1.2), 49 + (i % 2) * 4, t)
        draw_droid(d, 62 - i * 6 - int(t * 1.2), 49 + (i % 2) * 4, t)
    for i in range(8):                                           # strely
        ph = (t * 1.5 + i * 0.37) % 1
        right = i % 2 == 0
        bx = lerp(10, 60, ph) if right else lerp(56, 6, ph)
        by = 40 + (i * 5) % 10
        d.line([(bx, by), (bx + 3, by)], fill=(80, 160, 255) if right else RED)
    draw_person(d, 32, 62, t, robe=(110, 80, 50), hair=HERO_HAIR, blade=BLUE_BLADE,
                ang=0.3 + math.sin(t * 6) * 0.9)
    return img


def ep3_duel(t):
    """III: souboj u lavy, zrod temneho rytire (9 s)."""
    img = gradient((35, 5, 5), (130, 35, 10))
    d = ImageDraw.Draw(img)
    for i in range(20):
        d.point(((i * 29) % 64, int(50 - (t * 8 + i * 7) % 50)), fill=(255, 120 + (i * 13) % 100, 30))
    d.polygon([(0, 30), (8, 24), (16, 34), (16, 52), (0, 52)], fill=(25, 15, 15))
    d.polygon([(48, 52), (52, 36), (60, 30), (64, 40), (64, 52)], fill=(25, 15, 15))
    d.rectangle([10, 52, 54, 55], fill=(40, 30, 30))
    d.rectangle([0, 56, 63, 63], fill=(200, 60, 0))
    for x in range(0, 64, 2):
        d.line([(x, 56), (x, 56 + 1 + abs(math.sin(t * 3 + x * 0.4)) * 2)], fill=(255, 200, 40))
    teacher = dict(robe=(180, 150, 110), hair=(150, 100, 60), beard=True)
    if t < 5.5:
        scol = mix(BLUE_BLADE, RED_BLADE, (t - 3.5) / 1.0)      # mec zrudne
        clash(d, t, 25, 39, 52, dict(robe=(45, 30, 25), hair=HERO_HAIR, face=1, blade=scol),
              lambda a: draw_person(d, 39, 52, t, face=-1, blade=BLUE_BLADE, ang=a, **teacher))
    elif t < 6.5:
        draw_person(d, lerp(39, 46, t - 5.5), 52, t, face=-1, **teacher)
        r = (t - 5.5) * 16
        d.ellipse([25 - r, 56 - r * 1.4, 25 + r, 56 + r * 0.3], fill=(255, 150, 30))
        d.ellipse([25 - r / 2, 56 - r * 0.7, 25 + r / 2, 56 + r * 0.15], fill=(255, 240, 120))
    else:
        if t < 7.7:
            draw_person(d, lerp(46, 70, (t - 6.5) / 1.2), 52, t, face=1, walking=True, **teacher)
        feet = lerp(80, 52, (t - 6.5) / 1.8)
        draw_knight(d, 25, feet, t, face=1, blade=RED_BLADE if t > 8.3 else None, ang=0.2)
    return img


def ep3_twins(t):
    """III: narodi se dvojcata a odleti kazde na jinou planetu (7 s)."""
    img = gradient((0, 0, 10), (10, 5, 30))
    d = ImageDraw.Draw(img)
    draw_stars(d, t, 30, ymax=64)
    d.ellipse([2, 42, 22, 62], fill=(220, 170, 100))
    d.line([(4, 50), (20, 50)], fill=(190, 140, 80))
    d.line([(5, 55), (19, 55)], fill=(190, 140, 80))
    d.ellipse([44, 4, 60, 20], fill=(60, 150, 80))
    d.point([(48, 8), (49, 8), (55, 14), (56, 14), (51, 16)], fill=WHITE)
    colors = [(120, 200, 255), (255, 170, 220)]
    if t < 2:
        draw_sparkle(d, 32, 32, 3 + int(t * 4) % 2, GOLD)
        for s in (0, 1):
            a = t * 4 + s * math.pi
            px, py = 32 + math.cos(a) * 4, 32 + math.sin(a) * 4
            d.ellipse([px - 1, py - 1, px + 1, py + 1], fill=colors[s])
    else:
        targets = [(12, 52, -8), (52, 12, 8)]
        for s, (tx, ty, bow) in enumerate(targets):
            for j in range(8):
                k = clamp((t - 2 - j * 0.06) / 3)
                px = lerp(32, tx, k) + math.sin(k * math.pi) * bow
                py = lerp(32, ty, k)
                c = colors[s] if j == 0 else dim(colors[s], 1 - j / 9)
                r = 1 if j == 0 else 0
                d.ellipse([px - r, py - r, px + r, py + r], fill=c)
    if t > 5.2:
        for i, (x, y) in enumerate(((12, 46), (52, 8))):
            draw_sparkle(d, x, y, int((t * 5 + i) % 3), colors[i])
    return img


def ep4_sunset(t):
    """IV: syn hledi na dve zapadajici slunce a dostane mec (8 s)."""
    img, d = desert_bg(t, clamp(t / 6))
    bl = 11 * clamp((t - 5.6) / 0.6)
    draw_person(d, 20, 58, t, robe=(225, 225, 215), hair=SON_HAIR, face=1,
                blade=BLUE_BLADE if t > 5.6 else None, ang=0.1, blade_len=bl, arm_up=t > 5.6)
    if t > 3:
        k = clamp((t - 3) / 2.2)
        draw_person(d, lerp(70, 34, k), 58, t, robe=(140, 110, 80), hair=None, hood=True,
                    beard=True, face=-1, walking=k < 1)
    if t > 6.2:
        draw_sparkle(d, 23, 26, int(t * 6) % 3, WHITE)
    return img


def ep4_battle(t):
    """IV: vesmirna bitva a zniceni prstencove stanice (10 s)."""
    img = Image.new("RGB", (SIZE, SIZE), (0, 0, 12))
    d = ImageDraw.Draw(img)
    draw_stars(d, t, 30, ymax=64)
    d.ellipse([40, 50, 100, 110], fill=(40, 60, 110))
    if t < 6.6:
        draw_station(d, 40, 26, 15, t)
        for i in range(4):                                       # obranna palba
            ph = (t * 1.3 + i * 0.27) % 1
            a = i * 1.7 + 0.4
            r = 16 + ph * 30
            d.point((int(40 + math.cos(a) * r), int(26 + math.sin(a) * r)), fill=GREEN)
    if t < 6.2:
        k = t / 6.2
        hx, hy = lerp(-8, 26, k), 50 - math.sin(k * math.pi / 2) * 24 + math.sin(t * 5) * 2
        for i in range(2):
            ex, ey = hx - 12 - i * 7, hy + (i * 2 - 1) * 4 + math.sin(t * 4 + i) * 2
            draw_enemy(d, ex, ey, t)
            lx = lerp(ex + 5, hx, (t * 2 + i * 0.5) % 1)
            d.line([(lx, ey), (lx + 2, ey)], fill=RED)
        if t > 5.9:
            d.line([(hx + 6, hy), (40, 26)], fill=(255, 255, 180))
    else:
        k = clamp((t - 6.2) / 1.8)
        hx, hy = lerp(26, 76, k), lerp(26, 2, k)
    draw_fighter(d, hx, hy)
    age = t - 6.3
    draw_explosion(d, 40, 26, age, size=1.6)
    if 0 < age:
        r = 15 + age * 20
        if r < 60:
            for i in range(8):
                a = i * math.pi / 4
                d.line([(40 + math.cos(a) * r, 26 + math.sin(a) * r),
                        (40 + math.cos(a + 0.2) * r, 26 + math.sin(a + 0.2) * r)], fill=(150, 150, 165))
    if t > 8.2:
        for i in range(8):
            draw_sparkle(d, (i * 23 + 5) % 60 + 2, (i * 13 + 7) % 50 + 2, int((t * 6 + i) % 3))
    return img


def ep5_ice(t):
    """V: utok obriho kraceje na ledove planete (9 s)."""
    img = gradient((150, 185, 230), (235, 242, 255))
    d = ImageDraw.Draw(img)
    d.ellipse([-20, 36, 40, 70], fill=(215, 225, 245))
    d.ellipse([25, 38, 90, 72], fill=(200, 215, 240))
    d.rectangle([0, 52, 63, 63], fill=(240, 245, 252))
    cx = lerp(72, 38, t / 5)
    fallen = clamp((t - 6) / 1.2)
    draw_crawler(d, cx, 38, t, fallen)
    if fallen > 0:
        for i in range(8):
            ph = (t * 0.8 + i / 8) % 1
            d.point((int(cx - 6 + i * 2 + math.sin(ph * 6) * 2), int(40 - ph * 30)), fill=(90, 90, 95))
    draw_explosion(d, cx, 44, t - 5.8, 0.7)
    for i in range(2):
        a = t * 1.6 + i * math.pi
        fx, fy = 32 + math.cos(a) * 26, 20 + math.sin(a) * 8
        draw_fighter(d, fx, fy, (230, 120, 40), 1 if -math.sin(a) > 0 else -1)
        if 3.5 < t < 6.2 and int(t * 8 + i) % 3 == 0:
            d.line([(fx, fy), (cx, 46)], fill=(255, 80, 60))
    draw_snow(d, t, 20)
    return img


def ep5_swamp(t):
    """V: mudrc v bazinach vyzvedne lod silou (9 s)."""
    img = gradient((15, 30, 25), (55, 85, 55))
    d = ImageDraw.Draw(img)
    for i in range(4):
        fx = (i * 22 + t * 3) % 90 - 15
        d.ellipse([fx, 30 + i * 5, fx + 26, 36 + i * 5], fill=(70, 100, 75))
    d.polygon([(2, 52), (6, 10), (10, 52)], fill=(45, 35, 25))
    d.line([(6, 20), (16, 12)], fill=(45, 35, 25), width=2)
    d.line([(6, 30), (0, 24)], fill=(45, 35, 25), width=2)
    d.point([(14, 13), (15, 14), (1, 25), (8, 17)], fill=(90, 140, 60))
    lift = clamp((t - 3) / 3)
    sy = lerp(66, 34, lift) + lerp(0, 10, (t - 6.5) / 1.2)
    draw_fighter(d, 46, sy, s=2)
    d.rectangle([28, 52, 63, 63], fill=(30, 60, 55))
    d.rectangle([0, 53, 27, 63], fill=(30, 60, 55))
    for i in range(5):
        x = (i * 13 + int(t * 4)) % 60
        d.line([(x, 57 + i % 3 * 2), (x + 3, 57 + i % 3 * 2)], fill=(60, 100, 90))
    d.rectangle([0, 48, 28, 52], fill=(60, 70, 40))
    glow = clamp((t - 2.5) / 1.0) * (1 - clamp((t - 6.8) / 1.0))
    draw_sage(d, 9, 48, t, glow)
    jump = abs(math.sin(t * 4)) * 2 if t < 2.5 else 0
    draw_person(d, 21, 48, t, robe=(220, 220, 210), hair=SON_HAIR, arm_up=t < 2.5, jump=jump)
    if 3 < t < 6.8:
        rnd = random.Random(int(t * 12))
        for _ in range(6):
            d.point((46 + rnd.randint(-14, 14), int(sy) + rnd.randint(-8, 8)), fill=(120, 230, 255))
    return img


def ep5_reveal(t):
    """V: souboj s temnym rytirem a odhaleni (8 s)."""
    img = gradient((8, 8, 22), (30, 32, 60))
    d = ImageDraw.Draw(img)
    for x in (6, 16, 46, 56):
        d.rectangle([x, 0, x + 3, 49], fill=(20, 22, 40))
        d.point((x + 1, (int(t * 20) + x) % 50), fill=(80, 140, 255))
    d.rectangle([0, 50, 63, 53], fill=(70, 70, 85))
    son = dict(robe=(200, 200, 190), hair=SON_HAIR, face=1)
    if t < 4:
        clash(d, t, 22, 42, 50, dict(blade=BLUE_BLADE, **son),
              lambda a: draw_knight(d, 42, 50, t, face=-1, blade=RED_BLADE, ang=a))
    else:
        draw_person(d, 22, 50, t, blade=BLUE_BLADE, ang=2.2, **son)
        draw_knight(d, 42, 50, t, face=-1, arm_out=True)
        if t > 5:
            for x in range(26, 37, 2):
                c = mix((255, 90, 140), WHITE, 0.5 + 0.5 * math.sin(t * 6 + x))
                d.point((x, int(34 + math.sin(t * 6 + x) * 1)), fill=c)
        if t < 5.6:
            draw_q(d, 17, 12 + int(math.sin(t * 8)), YELLOW)
        else:
            draw_text(d, "FATHER?", 6, [WHITE, (255, 90, 90)], wave=0.6, t=t)
    return img


def ep6_throne(t):
    """VI: vladce, blesky, rytir zachrani syna a vrati se k dobru (11 s)."""
    img = gradient((25, 25, 35), (55, 50, 65))
    d = ImageDraw.Draw(img)
    win = Image.new("RGB", (SIZE, SIZE), (0, 0, 12))
    wd = ImageDraw.Draw(win)
    draw_stars(wd, t, 20, ymax=40)
    if t < 8.7:
        draw_station(wd, 32, 20, 10, t, built=0.7)
    draw_explosion(wd, 32, 20, t - 8.6, 1.2)
    draw_fighter(wd, (t * 20) % 60, 10 + math.sin(t) * 3)
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).ellipse([14, 2, 50, 38], fill=255)
    img.paste(win, (0, 0), mask)
    frame = (90, 90, 105)
    d.ellipse([14, 2, 50, 38], outline=frame, width=2)
    d.line([(32, 2), (32, 38)], fill=frame)
    d.line([(14, 20), (50, 20)], fill=frame)
    d.rectangle([0, 52, 63, 63], fill=(35, 35, 45))
    d.rectangle([44, 46, 63, 52], fill=(50, 45, 60))
    d.rectangle([54, 32, 62, 46], fill=(30, 25, 40))
    son = dict(robe=(30, 30, 35), hair=SON_HAIR)

    if t < 6.8:
        hand = draw_ruler(d, 50, 46, t)
    elif t < 7.6:
        k = (t - 6.8) / 0.8
        draw_ruler(d, lerp(50, 72, k), lerp(46, 70, k * k) - math.sin(k * math.pi) * 14, t)

    if t < 2.5:
        clash(d, t, 16, 32, 58, dict(blade=BLUE_BLADE, face=1, **son),
              lambda a: draw_knight(d, 32, 58, t, face=-1, blade=RED_BLADE, ang=a))
    elif t < 6.0:
        sx = 16 + (int(t * 20) % 2)
        draw_person(d, sx, 61, t, small=True, face=1, **son)
        draw_lightning(d, hand, (sx + 1, 50), t)
        draw_knight(d, 32, 58, t, face=1 if t > 4.5 else -1)
    elif t < 7.5:
        draw_person(d, 16, 61, t, small=True, face=1, **son)
        k = clamp((t - 6.0) / 0.8)
        kx = lerp(32, 44, k)
        if t < 6.8:
            draw_lightning(d, hand, (kx, 44), t, seed=3)
        draw_knight(d, kx, 58, t, face=1, arm_out=True)
    else:
        visor = mix((255, 30, 30), (150, 210, 255), (t - 7.5) / 1.0)
        draw_knight(d, 40, 58, t, face=-1, kneel=True, visor=visor)
        k = clamp((t - 8.0) / 1.5)
        draw_person(d, lerp(16, 32, k), 58, t, face=1, walking=0 < k < 1, **son)
        if t > 9.5:
            draw_sparkle(d, 36, 36, int(t * 5) % 3, WHITE)
    return img


def ep6_party(t):
    """VI: oslava, ohnostroj a tri svetelne duchove (9 s)."""
    img = gradient((3, 6, 25), (20, 30, 55))
    d = ImageDraw.Draw(img)
    draw_stars(d, t, 20, ymax=30)
    for j in range(4):                                           # ohnostroj
        tt = t + j * 0.5
        n, age = int(tt / 2.0), tt % 2.0
        rnd = random.Random(n * 10 + j)
        cx, cy = rnd.randint(8, 56), rnd.randint(8, 24)
        color = rnd.choice([(255, 80, 80), (80, 255, 120), (255, 220, 80), (120, 180, 255), (255, 120, 255)])
        if age < 1.4:
            for i in range(14):
                a = i * 2 * math.pi / 14
                r = age * 14
                d.point((int(cx + math.cos(a) * r), int(cy + math.sin(a) * r + age * age * 5)),
                        fill=dim(color, 1 - age / 1.6))
    for i in range(7):
        x, h = i * 10 - 2, 18 + (i * 7) % 10
        d.polygon([(x, 52 - h), (x - 7, 55), (x + 7, 55)], fill=(10, 40, 25))
    d.rectangle([0, 54, 63, 63], fill=(25, 45, 25))
    d.ellipse([26, 55, 38, 62], fill=(90, 60, 20))                # taborak
    for i in range(4):
        fx = 29 + i * 2
        h = 4 + abs(math.sin(t * 8 + i * 1.7)) * 4
        d.polygon([(fx - 2, 58), (fx + 2, 58), (fx, 58 - h)], fill=(255, 120 + i * 30, 20))
    if t > 3:
        alpha = clamp((t - 3) / 1.5) * (0.8 + 0.2 * math.sin(t * 3))
        col = dim((90, 150, 255), alpha)
        ghost = dict(robe=col, hair=col, skin=mix(col, WHITE, 0.3 * alpha), legs=col)
        draw_person(d, 40, 34, t, beard=True, **ghost)
        draw_person(d, 48, 34, t, small=True, beard=True, **ghost)
        draw_person(d, 56, 34, t, **ghost)
    for i, (x, robe, hair) in enumerate(((14, (230, 230, 220), SON_HAIR), (46, (240, 240, 245), (70, 40, 25)),
                                         (54, (60, 60, 70), (90, 60, 30)))):
        jump = abs(math.sin(t * 5 + i * 1.3)) * 3
        draw_person(d, x, 62, t, robe=robe, hair=hair, arm_up=(int(t * 3) + i) % 2 == 0, jump=jump,
                    face=1 if x < 32 else -1)
        if i == 1:                                               # dlouhe vlasy
            d.line([(x + 2, int(62 - jump) - 18), (x + 2, int(62 - jump) - 12)], fill=hair)
    return img


def scene_end(t):
    img = Image.new("RGB", (SIZE, SIZE), (0, 0, 8))
    d = ImageDraw.Draw(img)
    draw_stars(d, t, 40, ymax=64)
    fx = lerp(-10, 74, t / 7)
    draw_fighter(d, fx, 52)
    draw_fighter(d, fx - 10, 57)
    if t > 0.5:
        draw_text(d, "THE", 10, [GOLD], scale=2, wave=0.8, t=t)
    if t > 1.2:
        draw_text(d, "END", 28, [GOLD], scale=2, wave=0.8, t=t + 1)
    return img


# (funkce sceny, delka v sekundach)
SCENES = [
    (scene_title, 6.0),
    (chapter("I", ep1_race), CARD + 8.0),
    (chapter("II", ep2_war), CARD + 8.0),
    (chapter("III", ep3_duel), CARD + 9.0),
    (ep3_twins, 7.0),
    (chapter("IV", ep4_sunset), CARD + 8.0),
    (ep4_battle, 10.0),
    (chapter("V", ep5_ice), CARD + 9.0),
    (ep5_swamp, 9.0),
    (ep5_reveal, 8.0),
    (chapter("VI", ep6_throne), CARD + 11.0),
    (ep6_party, 9.0),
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
