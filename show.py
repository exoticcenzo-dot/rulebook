#!/usr/bin/env python3
"""THE RULE BOOK: script-driven dialogue episodes.
usage: show.py still EP t1 t2.. | show.py render EP"""
import sys, os, re, json, math, random, subprocess, wave, textwrap, zlib
import numpy as np, cv2
import film as F
import engine as E
from film import W, H, FPS, clamp, ease, out, line, circle, quad, text, POSES
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + "/out"
S = json.load(open(HERE + "/series.json")); CAST = S["characters"]
FLOOR = 1360
Z = 1.25
SETS = {}

def px(c): return tuple(int(v) for v in c)

def grad(top, bot, a=0, b=H):
    k = np.linspace(0, 1, b - a, dtype=np.float32)[..., None, None]
    g = np.clip(np.array(top, np.float32) * (1 - k) + np.array(bot, np.float32) * k, 0, 255)
    return np.repeat(g, W, axis=1)

def rect(i, x0, y0, x1, y1, c): cv2.rectangle(i, (int(x0), int(y0)), (int(x1), int(y1)), c, -1, cv2.LINE_AA)

def glow(i, s=26, k=.8):
    g = cv2.GaussianBlur(i, (0, 0), s); return cv2.addWeighted(i, 1, g, k, 0)

def window_pane(i, x, y, w, h, sky, frame=(70, 90, 110)):
    rect(i, x, y, x + w, y + h, sky)
    cv2.ellipse(i, (x + w // 2, y), (w // 2, w // 2), 0, 180, 360, sky, -1, cv2.LINE_AA)
    cv2.ellipse(i, (x + w // 2, y), (w // 2, w // 2), 0, 180, 360, frame, 6, cv2.LINE_AA)
    for a, b, c, d in ((x, y, x, y + h), (x + w, y, x + w, y + h), (x, y + h, x + w, y + h), (x + w // 2, y - w // 2, x + w // 2, y + h), (x, y + h // 2, x + w, y + h // 2)):
        cv2.line(i, (a, b), (c, d), frame, 6, cv2.LINE_AA)

def chandelier(i, x, y, c=(120, 220, 255), L=0):
    cv2.line(i, (x, 0), (x, y), (60, 90, 110), 4)
    cv2.ellipse(i, (x, y + 20), (120, 34), 0, 0, 180, (70, 150, 200), 8, cv2.LINE_AA)
    for k in range(-3, 4):
        circle(i, (x + k * 36, y + 26 + (9 - k * k) * 3), 12, c)

def sofa(i, x0, x1, y, col, dark):
    rect(i, x0, y - 340, x1, y - 70, col)
    for sx in range(x0 + 10, x1 - 40, (x1 - x0) // 3):
        rect(i, sx, y - 165, sx + (x1 - x0) // 3 - 14, y - 66, tuple(min(255, v + 18) for v in col))
    rect(i, x0 - 40, y - 262, x0 + 26, y - 18, dark); rect(i, x1 - 26, y - 262, x1 + 40, y - 18, dark)
    rect(i, x0 - 20, y - 18, x0 + 8, y, (40, 50, 60)); rect(i, x1 - 8, y - 18, x1 + 20, y, (40, 50, 60))

def base(top, bot): return np.clip(grad(top, bot), 0, 255).astype(np.uint8)

def mansion():
    i = base((46, 52, 74), (26, 30, 44))
    for x in range(0, W, 240): rect(i, x, 0, x + 6, FLOOR, (38, 44, 62))
    for x in (40, 390, 740): window_pane(i, x, 480, 300, 520, (62, 34, 20), (86, 118, 150))
    r = random.Random(2)
    for _ in range(40):
        x = r.choice((60, 410, 760)) + r.randint(0, 260); circle(i, (x, r.randint(440, 980)), 2, (230, 230, 200))
    i = glow(i, 24, .45); chandelier(i, 540, 170)
    i[FLOOR - 30:] = base((96, 110, 124), (34, 38, 48))[FLOOR - 30:]
    for x in range(-200, W + 200, 190): cv2.line(i, (x, FLOOR - 30), (int(x * 1.6 - 320), H), (60, 70, 82), 2, cv2.LINE_AA)
    rect(i, 0, FLOOR - 40, W, FLOOR - 30, (30, 36, 50))
    sofa(i, 160, 900, FLOOR, (62, 42, 120), (46, 30, 96))
    for y in (FLOOR - 150,): rect(i, 470, y + 60, 570, y + 110, (60, 60, 160))
    # plant and table lamp
    rect(i, 1, FLOOR - 120, 120, FLOOR - 30, (40, 60, 90))
    for a in range(-4, 5): cv2.ellipse(i, (60, FLOOR - 120), (22, 150), a * 18, 180, 360, (50, 110, 60), -1, cv2.LINE_AA)
    return i, None

def hotel():
    i = base((30, 42, 62), (20, 26, 34))
    for x in range(40, W, 200): rect(i, x, 300, x + 150, FLOOR - 280, (40, 58, 80))
    window_pane(i, 340, 500, 400, 430, (70, 34, 18), (120, 150, 180))
    r = random.Random(4)
    for _ in range(90):
        x = r.randint(350, 730); h = r.randint(760, 930); rect(i, x, h, x + 8, h + 12, (110, 190, 240))
    i = glow(i, 18, .4)
    chandelier(i, 220, 210); chandelier(i, 860, 210)
    i[FLOOR - 200:] = base((30, 28, 54), (14, 14, 26))[FLOOR - 200:]
    f = np.zeros((H, W, 4), np.uint8)
    t = 1170
    rect(f, 60, t, 1020, t + 34, (238, 240, 245, 255)); rect(f, 90, t + 34, 990, FLOOR + 90, (210, 216, 226, 255))
    for x, c in ((220, (80, 150, 240)), (430, (120, 200, 90)), (650, (70, 90, 230)), (860, (90, 200, 245))):
        cv2.ellipse(f, (x, t - 2), (88, 18), 0, 0, 360, (250, 250, 250, 255), -1, cv2.LINE_AA)
        cv2.ellipse(f, (x, t - 8), (46, 26), 0, 180, 360, c + (255,), -1, cv2.LINE_AA)
    for x in (330, 540, 750):
        rect(f, x - 8, t - 56, x + 8, t, (235, 235, 235, 255)); circle(f, (x, t - 72), 10, (100, 220, 255, 255))
    return i, f

def gameroom():
    i = base((54, 16, 34), (20, 8, 18))
    rect(i, 800, 660, 1060, 1090, (14, 12, 16)); rect(i, 812, 672, 1048, 1078, (140, 60, 30))
    r = random.Random(9)
    for k in range(9):
        h = r.randint(70, 330); rect(i, 826 + k * 24, 1040 - h, 842 + k * 24, 1040, (60, 230, 250) if k % 2 else (240, 120, 230))
    i = glow(i, 26, .9)
    cv2.line(i, (0, 470), (W, 470), (240, 100, 255), 8, cv2.LINE_AA); i = glow(i, 18, .6)
    for x, y, c in ((90, 560, (70, 200, 255)), (290, 610, (200, 90, 255)), (500, 560, (90, 230, 120))):
        rect(i, x, y, x + 150, y + 210, (30, 22, 38)); rect(i, x + 12, y + 12, x + 138, y + 198, c)
    i[FLOOR - 30:] = base((46, 22, 44), (10, 8, 14))[FLOOR - 30:]
    sofa(i, 80, 740, FLOOR, (120, 58, 38), (92, 44, 30))
    return i, None

def plane():
    i = base((180, 176, 170), (120, 118, 116))
    for x in range(40, W, 240):
        cv2.ellipse(i, (x + 90, 800), (62, 92), 0, 0, 360, (210, 150, 90), -1, cv2.LINE_AA)
        cv2.ellipse(i, (x + 90, 800), (62, 92), 0, 0, 360, (70, 70, 70), 7, cv2.LINE_AA)
    rect(i, 0, 410, W, 500, (150, 146, 140))
    i[FLOOR - 25:] = base((60, 50, 54), (30, 26, 30))[FLOOR - 25:]
    for x, d in ((250, 1), (730, -1)):
        bx = x - 110 * d
        rect(i, bx - 70, FLOOR - 620, bx + 70, FLOOR - 40, (120, 60, 40))
        rect(i, min(bx, x + 150 * d), FLOOR - 170, max(bx, x + 150 * d), FLOOR - 56, (140, 74, 50))
    return i, None

def tokyo():
    i = base((70, 26, 40), (20, 10, 20))
    r = random.Random(12); x = -20
    neon = [(255, 90, 230), (90, 230, 255), (90, 240, 120), (60, 110, 255)]
    while x < W:
        w = r.randint(130, 230); top = r.randint(260, 640)
        rect(i, x, top, x + w, FLOOR, (34, 22, 32))
        for wy in range(top + 26, FLOOR - 40, 46):
            for wx in range(x + 16, x + w - 20, 40):
                if r.random() < .45: rect(i, wx, wy, wx + 22, wy + 28, (70, 110, 150))
        c = r.choice(neon); sx = x + w - 40; sy = top + 60
        rect(i, sx, sy, sx + 36, sy + 300, (20, 16, 24))
        for k in range(5):
            rect(i, sx + 8, sy + 16 + k * 56, sx + 28, sy + 50 + k * 56, c)
        x += w + 8
    i = glow(i, 18, .9)
    rect(i, 0, FLOOR - 24, W, H, (24, 22, 28))
    for k in range(-2, 8):
        rect(i, 90 + k * 130, FLOOR + 90, 180 + k * 130, FLOOR + 120, (220, 220, 220))
    lamp = base((80, 70, 80), (10, 10, 14))[FLOOR:]
    i[FLOOR:] = cv2.addWeighted(i[FLOOR:], .7, lamp, .4, 0)
    return i, None

def paris_tower(i, cx, top, sc, col=(30, 40, 60)):
    """Eiffel Tower silhouette, feet on the floor line."""
    hgt = FLOOR - top
    pts = np.array([(cx, top), (cx - 35 * sc, top + hgt * .45), (cx - 120 * sc, FLOOR), (cx - 70 * sc, FLOOR), (cx - 10 * sc, top + hgt * .62),
                    (cx + 10 * sc, top + hgt * .62), (cx + 70 * sc, FLOOR), (cx + 120 * sc, FLOOR), (cx + 35 * sc, top + hgt * .45)], np.int32)
    cv2.fillPoly(i, [pts], col, cv2.LINE_AA)
    for k in (.45, .7): rect(i, cx - 60 * sc * k * 1.4, top + hgt * k, cx + 60 * sc * k * 1.4, top + hgt * k + 14 * sc, col)
    cv2.ellipse(i, (int(cx), int(FLOOR)), (int(62 * sc), int(hgt * .2)), 0, 180, 360, (130, 150, 175), -1, cv2.LINE_AA)

def paris_lamp(i, x):
    cv2.line(i, (x, FLOOR - 20), (x, FLOOR - 470), (30, 34, 40), 10, cv2.LINE_AA)
    cv2.line(i, (x - 40, FLOOR - 440), (x + 40, FLOOR - 440), (30, 34, 40), 6, cv2.LINE_AA)
    for dx in (-40, 40):
        rect(i, x + dx - 14, FLOOR - 500, x + dx + 14, FLOOR - 444, (120, 210, 245)); rect(i, x + dx - 18, FLOOR - 506, x + dx + 18, FLOOR - 498, (30, 34, 40))

def paris_table(i, x, cloth=(240, 240, 240)):
    cv2.ellipse(i, (x, FLOOR - 150), (62, 12), 0, 0, 360, (150, 160, 170), -1, cv2.LINE_AA)
    rect(i, x - 5, FLOOR - 150, x + 5, FLOOR - 26, (40, 44, 50)); rect(i, x - 30, FLOOR - 32, x + 30, FLOOR - 24, (40, 44, 50))
    for dx in (-96, 96):
        rect(i, x + dx - 26, FLOOR - 110, x + dx + 26, FLOOR - 100, (60, 90, 150))
        cv2.line(i, (x + dx - 22, FLOOR - 100), (x + dx - 22, FLOOR - 26), (40, 44, 50), 4); cv2.line(i, (x + dx + 22, FLOOR - 100), (x + dx + 22, FLOOR - 26), (40, 44, 50), 4)
        cv2.line(i, (x + dx + (24 if dx > 0 else -24), FLOOR - 110), (x + dx + (24 if dx > 0 else -24), FLOOR - 190), (40, 44, 50), 4)

def paris_front(i, x, w, top, wall, name, awn, kind):
    rect(i, x, top, x + w, FLOOR, wall)
    for wy in range(top + 30, top + 300, 110):
        for wx in range(x + 24, x + w - 50, 78):
            rect(i, wx, wy, wx + 46, wy + 74, (200, 215, 225)); rect(i, wx - 6, wy + 74, wx + 52, wy + 84, (60, 60, 64))
            for fx in range(wx, wx + 46, 14): circle(i, (fx + 6, wy + 70), 7, (90, 60, 220) if (fx // 14) % 2 else (60, 180, 240))
    sy = top + 330
    rect(i, x, sy, x + w, sy + 60, (40, 70, 40) if kind == "pharm" else (40, 40, 120) if kind == "cafe" else (50, 80, 130))
    label(i, name, x + 16, sy + 44, .95, (235, 240, 245))
    for ax in range(x, x + w, 36):
        quad(i, [(ax, sy + 60), (ax + 36, sy + 60), (ax + 44, sy + 110), (ax + 8, sy + 110)], awn if (ax - x) // 36 % 2 == 0 else (240, 240, 240))
    rect(i, x + 16, sy + 130, x + w - 16, FLOOR - 40, (120, 100, 70)); rect(i, x + 24, sy + 138, x + w - 24, FLOOR - 48, (180, 200, 215))
    if kind == "bakery":
        for k in range(4): cv2.ellipse(i, (x + 60 + k * 50, FLOOR - 130), (24, 10), -20, 0, 360, (60, 140, 200), -1, cv2.LINE_AA)
        for k in range(3): cv2.line(i, (x + 50 + k * 60, FLOOR - 200), (x + 100 + k * 60, FLOOR - 240), (70, 150, 210), 12, cv2.LINE_AA)
    if kind == "pharm":
        cx, cy = x + w - 50, sy - 50
        rect(i, cx - 12, cy - 34, cx + 12, cy + 34, (90, 220, 90)); rect(i, cx - 34, cy - 12, cx + 34, cy + 12, (90, 220, 90))
    if kind == "cafe":
        for k in range(5):
            bx = x + 40 + k * 46; rect(i, bx, sy + 150, bx + 16, sy + 200, ((40, 120, 60), (40, 60, 150), (30, 160, 200), (120, 60, 40), (60, 40, 120))[k])
        rect(i, x + 30, sy + 202, x + w - 30, sy + 208, (60, 50, 40))

def paris():
    i = base((150, 120, 150), (190, 200, 235))
    cv2.circle(i, (840, 420), 70, (200, 230, 255), -1, cv2.LINE_AA)
    r = random.Random(4)
    for x in range(-40, W, 150): rect(i, x, 640 + r.randint(0, 60), x + 150, FLOOR, (150, 160, 185))
    paris_tower(i, 540, 230, 1.6)
    paris_front(i, 0, 300, 600, (175, 200, 225), "BOULANGERIE", (60, 120, 200), "bakery")
    paris_front(i, 760, 320, 580, (165, 190, 215), "PHARMACIE", (60, 140, 60), "pharm")
    rect(i, 0, FLOOR - 26, W, H, (110, 120, 130))
    for x in range(-60, W, 70): rect(i, x, FLOOR + 10 + (x // 70 % 2) * 30, x + 64, FLOOR + 36 + (x // 70 % 2) * 30, (130, 140, 150))
    for x in (330, 720): paris_lamp(i, x)
    for px_ in (380, 640): cv2.ellipse(i, (px_, FLOOR - 16), (14, 9), 0, 0, 360, (110, 110, 120), -1, cv2.LINE_AA); circle(i, (px_ + 12, FLOOR - 26), 6, (110, 110, 120))
    return i, None

def pariscafe():
    i = base((160, 130, 160), (195, 205, 238))
    paris_tower(i, 900, 380, 1.0, (80, 90, 120))
    paris_front(i, -20, 1120, 520, (170, 195, 220), "CAFE LE HAUT   *   BAR   *   TABAC-PRESSE", (40, 40, 170), "cafe")
    rect(i, 0, FLOOR - 26, W, H, (120, 128, 136))
    for x in range(-60, W, 70): rect(i, x, FLOOR + 10 + (x // 70 % 2) * 30, x + 64, FLOOR + 36 + (x // 70 % 2) * 30, (140, 148, 156))
    for x in (130, 560, 960): paris_table(i, x)
    for fx in (40, 1040): rect(i, fx - 34, FLOOR - 120, fx + 34, FLOOR - 26, (60, 80, 120)); [circle(i, (fx - 24 + k * 16, FLOOR - 128), 12, (80, 60, 210) if k % 2 else (60, 200, 240)) for k in range(4)]
    label(i, "MENU", 680, FLOOR - 250, .8, (240, 240, 240), (40, 40, 40))
    return i, None

def dubai():
    i = base((170, 100, 40), (120, 170, 240))
    cv2.circle(i, (820, 1010), 120, (120, 200, 255), -1, cv2.LINE_AA)
    for x, w, top in ((60, 70, 660), (190, 90, 500), (340, 60, 300), (450, 110, 700), (620, 80, 420), (770, 96, 620), (920, 100, 780)):
        pts = np.array([(x, FLOOR), (x, top + 60), (x + w // 2, top), (x + w, top + 60), (x + w, FLOOR)], np.int32)
        cv2.fillPoly(i, [pts], (70, 56, 50), cv2.LINE_AA)
        for wy in range(top + 80, FLOOR - 40, 34): rect(i, x + 10, wy, x + w - 10, wy + 8, (150, 190, 230))
    rect(i, 0, FLOOR - 24, W, H, (100, 150, 190))
    return i, None

def harare():
    i = base((200, 150, 100), (150, 200, 240))
    for x, w, top, c in ((30, 260, 760, (120, 120, 130)), (320, 200, 620, (100, 110, 124)), (560, 280, 800, (130, 120, 112)), (860, 200, 700, (108, 116, 120))):
        rect(i, x, top, x + w, FLOOR, c)
        for wy in range(top + 30, FLOOR - 40, 62):
            for wx in range(x + 18, x + w - 30, 54): rect(i, wx, wy, wx + 30, wy + 34, (60, 80, 100))
    for tx, sc in ((140, 1.0), (700, 1.2)):
        cv2.line(i, (tx, FLOOR), (tx, FLOOR - int(300 * sc)), (40, 60, 80), int(20 * sc))
        for a in range(-4, 5):
            cv2.ellipse(i, (tx + a * int(30 * sc), FLOOR - int(350 * sc) + a * a * 3), (int(90 * sc), int(52 * sc)), 0, 0, 360, (180, 80, 200), -1, cv2.LINE_AA)
    rect(i, 0, FLOOR - 24, W, H, (70, 90, 120))
    return i, None

def desk():
    i = base((34, 22, 18), (12, 10, 12))
    for mx, my in ((130, 560), (430, 520), (730, 560)):
        rect(i, mx - 8, my - 8, mx + 268, my + 208, (30, 30, 34)); rect(i, mx, my, mx + 260, my + 200, (22, 16, 12))
        r = random.Random(mx); y_ = my + 100
        for k in range(16):
            x_ = mx + 12 + k * 15; dy = r.randint(-30, 30); c = (70, 70, 235) if dy > 0 else (90, 215, 110)
            cv2.line(i, (x_ + 4, min(y_, y_ + dy) - 10), (x_ + 4, max(y_, y_ + dy) + 10), c, 1, cv2.LINE_AA)
            rect(i, x_, min(y_, y_ + dy), x_ + 8, max(y_, y_ + dy) + 2, c); y_ = int(clamp(y_ + dy, my + 28, my + 172))
    i = glow(i, 20, .7)
    i[FLOOR - 30:] = base((40, 34, 38), (12, 12, 14))[FLOOR - 30:]
    f = np.zeros((H, W, 4), np.uint8)
    rect(f, 40, 1120, 1040, 1160, (70, 80, 92, 255)); rect(f, 80, 1160, 130, FLOOR, (46, 50, 58, 255)); rect(f, 950, 1160, 1000, FLOOR, (46, 50, 58, 255))
    for kx in (240, 690): rect(f, kx, 1104, kx + 170, 1120, (42, 42, 50, 255))
    return i, f

def gym():
    i = base((40, 42, 46), (20, 20, 24))
    for x in range(60, W, 330):
        rect(i, x, 380, x + 280, 1010, (86, 84, 76)); rect(i, x + 8, 388, x + 272, 1002, (120, 112, 96))
        cv2.line(i, (x + 40, 960), (x + 170, 430), (150, 142, 124), 8, cv2.LINE_AA)
    for lx in (220, 860):
        rect(i, lx - 150, 240, lx + 150, 254, (235, 245, 255))
    i = glow(i, 22, .6)
    i[FLOOR - 30:] = base((58, 56, 60), (18, 18, 22))[FLOOR - 30:]
    rect(i, 30, FLOOR - 260, 70, FLOOR - 30, (52, 54, 60)); rect(i, 960, FLOOR - 260, 1000, FLOOR - 30, (52, 54, 60)); rect(i, 30, FLOOR - 196, 1000, FLOOR - 182, (52, 54, 60))
    for dx in range(100, 960, 96):
        cv2.line(i, (dx - 24, FLOOR - 210), (dx + 24, FLOOR - 210), (120, 120, 128), 8, cv2.LINE_AA)
        for e_ in (dx - 24, dx + 24): circle(i, (e_, FLOOR - 210), 14, (46, 46, 54))
    return i, None

BUILDERS = dict(gym=gym, desk=desk, mansion=mansion, hotel=hotel, gameroom=gameroom, plane=plane, tokyo=tokyo, paris=paris, dubai=dubai, harare=harare)


def label(i, tx, x, y, sc, col, bg=None):
    (w, h), _ = cv2.getTextSize(tx, cv2.FONT_HERSHEY_DUPLEX, sc, max(1, int(sc * 2)))
    if bg is not None: rect(i, x - 12, y - h - 12, x + w + 12, y + 12, bg)
    cv2.putText(i, tx, (x, y), cv2.FONT_HERSHEY_DUPLEX, sc, col, max(1, int(sc * 2)), cv2.LINE_AA)

def shopfront(i, x, w, top, wall, name, awn):
    rect(i, x, top, x + w, FLOOR, wall)
    label(i, name, x + 14, top + 58, .95, (30, 30, 34), (235, 235, 225))
    for wx in range(x + 18, x + w - 70, 92):
        rect(i, wx, top + 110, wx + 72, FLOOR - 130, (95, 80, 60)); rect(i, wx + 4, top + 114, wx + 68, FLOOR - 134, (150, 130, 90))
    for ax in range(x, x + w, 34):
        quad(i, [(ax, top + 78), (ax + 34, top + 78), (ax + 42, top + 120), (ax + 8, top + 120)], awn if (ax - x) // 34 % 2 == 0 else (235, 235, 235))
    rect(i, x + w - 76, FLOOR - 190, x + w - 18, FLOOR, (46, 64, 92))

def kombi(i, x, y):
    rect(i, x, y - 110, x + 300, y - 22, (235, 235, 240)); rect(i, x, y - 60, x + 300, y - 40, (170, 90, 30))
    for k in range(4): rect(i, x + 16 + k * 70, y - 100, x + 74 + k * 70, y - 66, (120, 90, 60))
    for e_ in (x + 60, x + 240): circle(i, (e_, y - 18), 25, (24, 24, 28)); circle(i, (e_, y - 18), 11, (150, 150, 158))

def jacaranda(i, tx, sc):
    cv2.line(i, (tx, FLOOR), (tx, FLOOR - int(330 * sc)), (40, 60, 86), int(22 * sc))
    r = random.Random(tx)
    for _ in range(26):
        cv2.circle(i, (tx + r.randint(-140, 140), FLOOR - int((330 + r.randint(0, 150)) * sc)), r.randint(30, 62), (190 + r.randint(-20, 20), 90, 165), -1, cv2.LINE_AA)

def powerline(i):
    for px_ in (70, 720):
        cv2.line(i, (px_, FLOOR), (px_, 420), (50, 56, 66), 12); cv2.line(i, (px_ - 60, 450), (px_ + 60, 450), (50, 56, 66), 8)
    cv2.line(i, (0, 470), (W, 470), (40, 44, 50), 3, cv2.LINE_AA); cv2.line(i, (0, 500), (W, 492), (40, 44, 50), 3, cv2.LINE_AA)

def road(i, base_col=(82, 96, 112)):
    """Street with depth (2026-11-30): pavement, then tarmac that lightens toward the viewer, with lane dashes that
    grow in size, thickness and spacing as they come closer (instead of one flat row of dashes)."""
    yy = np.linspace(0, 1, H - (FLOOR - 26), dtype=np.float32)[:, None, None]
    tar = np.array(base_col, np.float32) * (.72 + .45 * yy)
    i[FLOOR - 26:] = np.clip(tar, 0, 255).astype(np.uint8)
    rect(i, 0, FLOOR - 26, W, FLOOR + 40, (150, 158, 166)); rect(i, 0, FLOOR + 36, W, FLOOR + 44, (110, 116, 124))  # kerb
    for y_, ln_, th_, gap_ in ((FLOOR + 110, 70, 7, 140), (FLOOR + 240, 120, 13, 220), (FLOOR + 470, 210, 24, 380)):
        for k in range(-1, W // gap_ + 2):
            x_ = 40 + k * gap_; rect(i, x_, y_, x_ + ln_, y_ + th_, (225, 228, 226))

def harare():
    i = base((210, 165, 110), (170, 210, 245))
    for bx, w, h in ((120, 150, 660), (300, 130, 560), (470, 180, 720), (690, 140, 610)):
        rect(i, bx, FLOOR - h, bx + w, FLOOR, (172, 164, 150))
        for wy in range(FLOOR - h + 24, FLOOR - 320, 54):
            for wx in range(bx + 14, bx + w - 24, 40): rect(i, wx, wy, wx + 24, wy + 32, (120, 106, 84))
    x = -10
    for n_, w, c, a in (("TUCKSHOP", 260, (110, 170, 215), (40, 40, 200)), ("SALON", 210, (170, 200, 150), (150, 60, 150)), ("BAKERY", 230, (135, 190, 225), (30, 140, 230)), ("HARDWARE", 290, (150, 170, 190), (40, 140, 60)), ("BUTCHERY", 260, (130, 150, 200), (40, 40, 180))):
        shopfront(i, x, w, FLOOR - 360, c, n_, a); x += w
    jacaranda(i, 140, .95); jacaranda(i, 880, 1.1); powerline(i); road(i); kombi(i, 690, FLOOR + 10)
    label(i, "HARARE", 410, 320, 1.6, (255, 255, 255))
    return i, None

def bulawayo():
    i = base((225, 185, 130), (150, 205, 245))
    x = -10
    for n_, w, c in (("GENERAL DEALER", 370, (160, 200, 225)), ("TAILOR", 240, (140, 175, 205)), ("CAFE", 240, (170, 210, 180)), ("CHEMIST", 300, (195, 200, 150))):
        rect(i, x, FLOOR - 470, x + w, FLOOR, c); label(i, n_, x + 16, FLOOR - 410, .9, (35, 35, 40))
        rect(i, x, FLOOR - 340, x + w, FLOOR - 316, (235, 235, 230))
        for px_ in range(x + 24, x + w, 80): rect(i, px_, FLOOR - 316, px_ + 12, FLOOR, (235, 235, 230))
        for wx in range(x + 46, x + w - 40, 80): rect(i, wx, FLOOR - 280, wx + 46, FLOOR - 120, (95, 80, 62))
        x += w
    for tx in (190, 620, 990):
        cv2.line(i, (tx, FLOOR), (tx, FLOOR - 420), (54, 72, 92), 14)
        for a in range(0, 360, 40):
            cv2.ellipse(i, (tx, FLOOR - 430), (120, 26), a, 0, 180, (60, 130, 70), -1, cv2.LINE_AA)
    road(i, (96, 116, 140)); label(i, "BULAWAYO", 370, 340, 1.5, (255, 255, 255))
    return i, None

def train():
    i = base((132, 138, 142), (92, 96, 100))
    for x in range(40, W, 260):
        rect(i, x, 560, x + 200, 860, (190, 170, 130)); rect(i, x + 6, 566, x + 194, 854, (205, 190, 150))
        pts = np.array([(x + 6, 780), (x + 70, 690), (x + 130, 740), (x + 194, 670), (x + 194, 854), (x + 6, 854)], np.int32)
        cv2.fillPoly(i, [pts], (70, 120, 80), cv2.LINE_AA)
    rect(i, 0, 470, W, 500, (58, 58, 64))
    for x in range(30, W, 120): cv2.line(i, (x, 500), (x, 540), (150, 150, 158), 4); cv2.ellipse(i, (x, 550), (16, 12), 0, 0, 360, (150, 150, 158), 4, cv2.LINE_AA)
    i[FLOOR - 25:] = base((70, 58, 50), (32, 28, 26))[FLOOR - 25:]
    for x in (240, 760):
        rect(i, x - 110, FLOOR - 560, x + 110, FLOOR - 50, (40, 90, 150)); rect(i, x - 110, FLOOR - 172, x + 130, FLOOR - 60, (56, 110, 170))
    return i, None

def ship():
    i = base((230, 180, 120), (200, 170, 140))
    rect(i, 0, 980, W, FLOOR - 120, (150, 110, 60))
    r = random.Random(4)
    for _ in range(80):
        x = r.randint(0, W); y = r.randint(990, FLOOR - 140); cv2.line(i, (x, y), (x + r.randint(20, 60), y), (205, 165, 110), 2, cv2.LINE_AA)
    cv2.circle(i, (830, 960), 90, (150, 225, 255), -1, cv2.LINE_AA)
    for k in range(7):
        x = r.randint(60, W - 60); y = r.randint(420, 760); cv2.ellipse(i, (x, y), (22, 12), 0, 180, 360, (245, 245, 245), 3, cv2.LINE_AA); cv2.ellipse(i, (x + 42, y), (22, 12), 0, 180, 360, (245, 245, 245), 3, cv2.LINE_AA)
    rect(i, 0, FLOOR - 120, W, H, (120, 150, 180))
    for x in range(-20, W, 110): cv2.line(i, (x, FLOOR - 120), (x, FLOOR - 230), (235, 235, 235), 8)
    cv2.line(i, (0, FLOOR - 230), (W, FLOOR - 230), (235, 235, 235), 8); cv2.line(i, (0, FLOOR - 175), (W, FLOOR - 175), (235, 235, 235), 5)
    cv2.circle(i, (90, FLOOR - 170), 44, (40, 40, 220), 16, cv2.LINE_AA)
    return i, None

def home():
    i = base((60, 96, 130), (36, 56, 80))
    window_pane(i, 360, 500, 360, 390, (205, 170, 120), (235, 235, 235))
    rect(i, 300, 400, 360, 930, (40, 40, 190)); rect(i, 720, 400, 780, 930, (40, 40, 190))
    for x, y, w, h in ((60, 480, 180, 240), (830, 480, 190, 230)):
        rect(i, x, y, x + w, y + h, (70, 90, 110)); rect(i, x + 12, y + 12, x + w - 12, y + h - 12, (150, 195, 225))
    rect(i, 60, 790, 240, 900, (60, 80, 110))
    label(i, "HOME", 465, 455, 1.2, (240, 240, 240))
    i[FLOOR - 30:] = base((80, 110, 140), (30, 40, 56))[FLOOR - 30:]
    sofa(i, 160, 900, FLOOR, (60, 130, 170), (42, 100, 135))
    return i, None

def alley():
    i = base((30, 26, 22), (10, 10, 12))
    for x, w, h in ((-10, 300, 900), (280, 250, 780), (520, 270, 960), (780, 320, 860)):
        rect(i, x, FLOOR - h, x + w, FLOOR, (40, 44, 50))
        for k in range(40):
            r_ = random.Random(x * k); bx, by = r_.randint(x, x + w - 50), r_.randint(FLOOR - h, FLOOR - 60); rect(i, bx, by, bx + 44, by + 20, (46 + r_.randint(0, 14), 50, 58))
        for wy in range(FLOOR - h + 60, FLOOR - 240, 150): rect(i, x + 60, wy, x + 130, wy + 80, (22, 24, 28)); rect(i, x + 60, wy + 76, x + 130, wy + 80, (70, 70, 74))
    cv2.circle(i, (560, 700), 240, (40, 70, 110), -1, cv2.LINE_AA); i = cv2.GaussianBlur(i, (0, 0), 2)
    rect(i, 540, 520, 552, FLOOR, (30, 30, 34)); circle(i, (546, 510), 18, (120, 210, 255))
    rect(i, 780, FLOOR - 150, 930, FLOOR - 28, (40, 58, 56)); rect(i, 780, FLOOR - 150, 930, FLOOR - 134, (60, 80, 78))
    for x in (120, 640): rect(i, x, FLOOR - 92, x + 76, FLOOR - 28, (34, 38, 44))
    rect(i, 0, FLOOR - 26, W, H, (26, 28, 32))
    return i, None

def villa():
    i = base((200, 150, 95), (170, 205, 235))
    rect(i, 80, 700, 1000, FLOOR - 26, (236, 240, 244)); quad(i, [(40, 700), (1040, 700), (920, 560), (160, 560)], (70, 90, 130))
    for x in (160, 400, 640, 830): rect(i, x, 780, x + 120, 1090, (120, 130, 110)); rect(i, x + 8, 788, x + 112, 1082, (190, 170, 120))
    for x in range(110, 1000, 120): rect(i, x, 1120, x + 14, FLOOR - 26, (245, 245, 248))
    for tx in (50, 1040):
        for k in range(5): cv2.ellipse(i, (tx, FLOOR - 120 - k * 90), (56 - k * 8, 64), 0, 0, 360, (50, 110, 60), -1, cv2.LINE_AA)
    rect(i, 0, FLOOR - 26, W, H, (90, 130, 90))
    rect(i, 0, FLOOR + 120, W, H, (150, 158, 165))
    return i, None

def trainnight():
    i = base((110, 92, 84), (70, 58, 54))
    r = random.Random(9)
    for x in range(40, W, 260):
        rect(i, x, 560, x + 200, 860, (150, 140, 120)); rect(i, x + 6, 566, x + 194, 854, (70, 34, 18))
        for _ in range(6): circle(i, (x + r.randint(14, 186), r.randint(576, 720)), r.choice((2, 3)), (230, 235, 240))
        pts = np.array([(x + 6, 820), (x + 70, 760), (x + 130, 790), (x + 194, 750), (x + 194, 854), (x + 6, 854)], np.int32)
        cv2.fillPoly(i, [pts], (30, 22, 16), cv2.LINE_AA)
        circle(i, (x + r.randint(30, 170), 800 + r.randint(-6, 20)), 4, (90, 200, 250))
    circle(i, (560, 630), 34, (215, 240, 250)); circle(i, (574, 622), 30, (70, 34, 18))
    rect(i, 0, 470, W, 500, (48, 44, 46))
    for x in range(30, W, 120): cv2.line(i, (x, 500), (x, 540), (130, 130, 138), 4); cv2.ellipse(i, (x, 550), (16, 12), 0, 0, 360, (130, 130, 138), 4, cv2.LINE_AA)
    i[FLOOR - 25:] = base((60, 50, 44), (28, 24, 22))[FLOOR - 25:]
    for x in (240, 760):
        rect(i, x - 110, FLOOR - 560, x + 110, FLOOR - 50, (34, 70, 120)); rect(i, x - 110, FLOOR - 172, x + 130, FLOOR - 60, (46, 90, 140))
    return i, None

def station(city="HARARE"):
    """Railway station concourse (Harare by default; set "bulawayo_station" for Bulawayo): arches onto the platform, departures board, lockers, ticket kiosk."""
    i = base((150, 190, 215), (120, 160, 190))
    rect(i, 0, 0, W, 300, (70, 86, 104))
    for x in range(0, W, 180): cv2.line(i, (x, 0), (x + 90, 300), (90, 106, 124), 6, cv2.LINE_AA)
    for ax in (60, 420, 780):
        rect(i, ax, 520, ax + 260, 1000, (225, 200, 160)); cv2.ellipse(i, (ax + 130, 520), (130, 110), 0, 180, 360, (225, 200, 160), -1, cv2.LINE_AA)
        rect(i, ax, 840, ax + 260, 1000, (60, 70, 82))
        for k in range(4): rect(i, ax + 10 + k * 62, 870, ax + 62 + k * 62, 930, (150, 175, 195))
        rect(i, ax, 940, ax + 260, 958, (40, 120, 70))
        rect(i, ax, 1000, ax + 260, 1010, (110, 110, 118))
    for px_ in (20, 380, 740, 1060): rect(i, px_ - 20, 420, px_ + 20, FLOOR, (190, 205, 215)); rect(i, px_ - 28, 420, px_ + 28, 446, (160, 175, 188))
    label(i, city + " STATION", 390, 500, 1.3, (40, 40, 44), (230, 235, 240))
    circle(i, (930, 360), 50, (240, 240, 240)); cv2.circle(i, (930, 360), 50, (40, 40, 44), 5, cv2.LINE_AA)
    cv2.line(i, (930, 360), (930, 326), (30, 30, 34), 5, cv2.LINE_AA); cv2.line(i, (930, 360), (954, 372), (30, 30, 34), 5, cv2.LINE_AA)
    rect(i, 60, 470, 360, 650, (30, 30, 34))
    for k, (dst, tm) in enumerate(((("HARARE" if city == "BULAWAYO" else "BULAWAYO"), "20:00"), ("MUTARE", "21:30"), ("VIC FALLS", "19:00"))):
        label(i, dst, 76, 520 + k * 50, .75, (60, 200, 250)); label(i, tm, 270, 520 + k * 50, .75, (60, 200, 250))
    lx = 560
    for k in range(8):
        cx = lx + (k % 4) * 125; cy = 1030 + (k // 4) * 150
        rect(i, cx, cy, cx + 115, cy + 140, (120, 130, 150)); rect(i, cx + 6, cy + 6, cx + 109, cy + 134, (150, 162, 182))
        for v in range(4): rect(i, cx + 20, cy + 18 + v * 10, cx + 95, cy + 22 + v * 10, (110, 120, 138))
        label(i, str(k + 1), cx + 46, cy + 90, .9, (255, 255, 255) if k == 3 else (40, 40, 44), (40, 60, 200) if k == 3 else None)
        circle(i, (cx + 96, cy + 110), 7, (60, 160, 200))
    label(i, "LOCKERS", lx + 150, 1000, .8, (40, 40, 44))
    rect(i, 40, 1030, 300, FLOOR - 26, (60, 110, 160)); rect(i, 40, 1030, 300, 1070, (50, 90, 200))
    label(i, "TICKETS", 90, 1062, .8, (255, 255, 255))
    rect(i, 70, 1100, 270, 1200, (150, 175, 195))
    i[FLOOR - 26:] = base((150, 160, 168), (90, 98, 108))[FLOOR - 26:]
    for x in range(-200, W + 200, 150): cv2.line(i, (x, FLOOR - 26), (int(x * 1.5 - 270), H), (120, 128, 136), 2, cv2.LINE_AA)
    rect(i, 0, FLOOR + 240, W, FLOOR + 262, (50, 200, 240))
    return i, None

BUILDERS.update(pariscafe=pariscafe, station=station, alley=alley, villa=villa, harare=harare, bulawayo=bulawayo, train=train, trainnight=trainnight, ship=ship, home=home)
BUILDERS["bulawayo_station"] = lambda: station("BULAWAYO")
BUILDERS["newyork"] = lambda: paris()  # 2026-12-07: New York is painted (assets/bg/newyork.jpg); code fallback only

def auction():
    """Bulawayo auction house at midnight (Ep 30): wood panels, MIDNIGHT SALE banner, clock at 11:59,
    LOT 80 easel, auctioneer's podium with gavel, rows of bidders seen from behind; one bidder (the Collector,
    never seen fully) holds paddle 80 with a gold ring on his hand."""
    i = base((40, 34, 70), (26, 22, 44))
    for x in range(0, W, 180):
        rect(i, x + 8, 330, x + 172, FLOOR - 260, (46, 40, 84)); rect(i, x + 20, 342, x + 160, FLOOR - 272, (54, 48, 96))
    rect(i, 0, 300, W, 330, (30, 70, 130))
    rect(i, 150, 120, 930, 240, (30, 30, 120)); rect(i, 160, 130, 920, 230, (40, 40, 150))
    label(i, "BULAWAYO AUCTION HOUSE", 196, 176, 1.05, (120, 215, 245))
    label(i, "MIDNIGHT SALE", 380, 218, .8, (235, 235, 240))
    circle(i, (540, 400), 52, (235, 238, 240)); cv2.circle(i, (540, 400), 52, (40, 80, 140), 6, cv2.LINE_AA)
    cv2.line(i, (540, 400), (530, 360), (30, 30, 34), 6, cv2.LINE_AA); cv2.line(i, (540, 400), (535, 354), (30, 30, 200), 3, cv2.LINE_AA)
    label(i, "11:59", 498, 488, .8, (235, 235, 240))
    # LOT 80 easel (left)
    cv2.line(i, (110, FLOOR - 300), (70, FLOOR - 40), (40, 70, 110), 10, cv2.LINE_AA); cv2.line(i, (250, FLOOR - 300), (290, FLOOR - 40), (40, 70, 110), 10, cv2.LINE_AA)
    rect(i, 50, 560, 310, 880, (40, 70, 110)); rect(i, 62, 572, 298, 868, (215, 232, 240))
    label(i, "LOT 80", 104, 630, 1.1, (40, 40, 180))
    rect(i, 110, 660, 250, 840, (170, 215, 235)); rect(i, 116, 666, 244, 834, (195, 230, 245))
    for k in range(6): rect(i, 128, 690 + k * 22, 232 - (k % 3) * 18, 698 + k * 22, (110, 130, 150))
    label(i, "?", 166, 820, .9, (40, 40, 180))
    # podium + gavel (right, under the poster)
    rect(i, 780, FLOOR - 330, 1030, FLOOR - 26, (40, 70, 110)); rect(i, 760, FLOOR - 350, 1050, FLOOR - 320, (30, 55, 90))
    rect(i, 800, FLOOR - 300, 1010, FLOOR - 220, (60, 110, 160)); label(i, "SOLD", 852, FLOOR - 245, .9, (120, 215, 245))
    cv2.line(i, (840, FLOOR - 362), (900, FLOOR - 380), (50, 90, 140), 9, cv2.LINE_AA); rect(i, 892, FLOOR - 398, 930, FLOOR - 366, (40, 75, 120))
    i[FLOOR - 26:] = base((60, 70, 110), (26, 28, 44))[FLOOR - 26:]
    for x in range(-200, W + 200, 160): cv2.line(i, (x, FLOOR - 26), (int(x * 1.5 - 270), H), (48, 54, 84), 2, cv2.LINE_AA)
    # front row of bidders from behind, on chairs; paddle 80 + gold ring (the Collector)
    r = random.Random(30)
    for k, x in enumerate((120, 260, 400, 540, 680, 820, 960)):
        rect(i, x - 52, FLOOR - 190, x + 52, FLOOR - 120, (40, 60, 110)); rect(i, x - 46, FLOOR - 120, x - 36, FLOOR - 40, (30, 40, 70)); rect(i, x + 36, FLOOR - 120, x + 46, FLOOR - 40, (30, 40, 70))
        sh_ = (28, 28, 32) if k == 5 else r.choice(((90, 70, 60), (60, 90, 130), (120, 110, 100), (70, 110, 70)))
        cv2.ellipse(i, (x, FLOOR - 200), (50, 40), 0, 180, 360, sh_, -1, cv2.LINE_AA)
        circle(i, (x, FLOOR - 262), 30, (28, 28, 32) if k == 5 else r.choice(((40, 50, 70), (30, 36, 50), (50, 70, 100))))
        if k in (1, 3):
            rect(i, x + 30, FLOOR - 330, x + 70, FLOOR - 290, (235, 235, 240)); cv2.line(i, (x + 50, FLOOR - 290), (x + 40, FLOOR - 230), (200, 200, 205), 5, cv2.LINE_AA)
            label(i, str(40 + k * 7), x + 34, FLOOR - 302, .5, (40, 40, 44))
    x = 820
    cv2.line(i, (x + 30, FLOOR - 230), (x + 60, FLOOR - 330), (28, 28, 32), 14, cv2.LINE_AA)
    circle(i, (x + 62, FLOOR - 334), 12, (28, 28, 32)); cv2.circle(i, (x + 62, FLOOR - 340), 7, (40, 200, 245), 4, cv2.LINE_AA)
    rect(i, x + 30, FLOOR - 420, x + 96, FLOOR - 350, (245, 245, 248)); cv2.line(i, (x + 63, FLOOR - 350), (x + 63, FLOOR - 338), (200, 200, 205), 5)
    label(i, "80", x + 40, FLOOR - 372, .9, (30, 30, 34))
    return i, None

BUILDERS["auction"] = auction

def baobab(i, x, sc=1.0):
    trunk = (70, 96, 120)
    quad(i, [(x - 70 * sc, FLOOR - 20), (x + 70 * sc, FLOOR - 20), (x + 46 * sc, FLOOR - 420 * sc), (x - 46 * sc, FLOOR - 420 * sc)], trunk)
    for a in (-60, -25, 10, 45, 80):
        ex = x + int(150 * sc * math.sin(math.radians(a))); ey = FLOOR - int((470 + 60 * math.cos(math.radians(a))) * sc)
        cv2.line(i, (int(x), int(FLOOR - 400 * sc)), (ex, ey), trunk, max(4, int(18 * sc)), cv2.LINE_AA)
        cv2.ellipse(i, (ex, ey - int(10 * sc)), (int(46 * sc), int(22 * sc)), 0, 0, 360, (70, 130, 80), -1, cv2.LINE_AA)

def mist(i, cx, top, w, seed=3):
    """Soft rising spray (2026-11-30): blurred and streaked, so the storybook ink pass finds no hard edge to outline."""
    r = random.Random(seed); m = np.zeros(i.shape[:2], np.float32)
    for _ in range(46):
        cv2.circle(m, (cx + r.randint(-w, w), top + r.randint(-60, 280)), r.randint(50, 130), 1.0, -1, cv2.LINE_AA)
    for _ in range(14):  # vertical plumes
        x_ = cx + r.randint(-w, w); cv2.line(m, (x_, top + 300), (x_ + r.randint(-30, 30), top - r.randint(80, 200)), .8, r.randint(30, 70), cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), 38); m = np.clip(m / max(m.max(), 1e-6), 0, 1)[..., None] * .7
    i[:] = np.clip(i.astype(np.float32) * (1 - m) + np.array((246, 246, 243), np.float32) * m, 0, 255).astype(np.uint8)

def vicfalls():
    """Victoria Falls town (Ep 33): station sign, curio stalls with wooden carvings, a baobab, and the
    spray of the Falls rising over the trees in the distance ('the smoke that thunders')."""
    i = base((215, 170, 120), (170, 215, 240))
    for k in range(-1, 12): cv2.ellipse(i, (k * 100, 820), (90, 60), 0, 180, 360, (60, 120, 70), -1, cv2.LINE_AA)
    rect(i, 0, 810, W, 900, (60, 120, 70))
    mist(i, 640, 380, 200, 7)
    label(i, "MOSI-OA-TUNYA", 520, 760, .7, (255, 255, 255))
    rect(i, 300, 850, 700, 935, (40, 70, 40)); rect(i, 310, 860, 690, 925, (235, 235, 230))
    label(i, "VICTORIA FALLS", 340, 910, 1.0, (40, 60, 40))
    x = -10
    for n_, w, c, a in (("CURIOS", 270, (110, 160, 205), (40, 90, 170)), ("CRAFT MARKET", 340, (150, 190, 215), (40, 140, 60)), ("SAFARI TOURS", 320, (130, 170, 190), (40, 60, 180)), ("SNACKS", 200, (160, 200, 170), (30, 140, 230))):
        shopfront(i, x, w, FLOOR - 400, c, n_, a); x += w
    for k in range(7):  # carved animals on the curio table
        cx = 40 + k * 34; rect(i, cx, FLOOR - 120, cx + 22, FLOOR - 60, (50, 80, 110)); circle(i, (cx + 11, FLOOR - 128), 12, (50, 80, 110))
    rect(i, 20, FLOOR - 60, 290, FLOOR - 40, (40, 70, 100))
    baobab(i, 980, .9)
    road(i, (90, 120, 150))
    return i, None

def falls():
    """Victoria Falls rainforest path (Ep 34): a wall of falling water across the gorge, spray, a rainbow,
    wet green rainforest and the slippery viewpoint railing in front ('NO RUNNING ON THE BRIDGE')."""
    i = base((200, 185, 160), (215, 225, 230))
    rect(i, 0, 380, W, 520, (70, 110, 80))  # far lip of the gorge
    rect(i, 0, 520, W, 1040, (225, 212, 200))
    r = random.Random(34)
    for _ in range(260):  # falling water streaks
        x = r.randint(0, W); y = r.randint(520, 980); cv2.line(i, (x, y), (x + r.randint(-3, 3), y + r.randint(60, 200)), r.choice(((250, 250, 248), (215, 200, 185), (235, 225, 210))), r.choice((6, 8, 10)), cv2.LINE_AA)
    for x in range(0, W, 60): cv2.line(i, (x, 520), (x, 1040), (205, 205, 200), 2)
    mist(i, 540, 900, 560, 34)
    for k, c in enumerate(((60, 60, 230), (40, 160, 245), (60, 230, 245), (80, 200, 80), (220, 140, 60), (200, 70, 120))):
        cv2.ellipse(i, (760, 1120), (380 - k * 14, 380 - k * 14), 0, 200, 300, c, 10, cv2.LINE_AA)
    for tx in (60, 1030):
        cv2.line(i, (tx, FLOOR), (tx, 600), (40, 60, 70), 26)
        for k in range(7): cv2.ellipse(i, (tx + r.randint(-70, 70), 560 + k * 70), (120, 50), r.randint(-20, 20), 0, 360, (50 + r.randint(0, 30), 120 + r.randint(0, 30), 60), -1, cv2.LINE_AA)
    rect(i, 0, FLOOR - 26, W, H, (80, 110, 90))
    for k in range(30): cv2.ellipse(i, (r.randint(0, W), r.randint(FLOOR + 10, H - 40)), (r.randint(30, 80), 8), 0, 0, 360, (150, 170, 175), -1, cv2.LINE_AA)  # puddles
    for x in range(-10, W, 130): rect(i, x, FLOOR - 220, x + 14, FLOOR - 20, (40, 70, 110))  # railing posts
    rect(i, 0, FLOOR - 226, W, FLOOR - 206, (40, 70, 110)); rect(i, 0, FLOOR - 140, W, FLOOR - 128, (40, 70, 110))
    rect(i, 60, FLOOR - 330, 72, FLOOR - 226, (40, 70, 110)); label(i, "SLIPPERY WHEN WET", 40, FLOOR - 300, .7, (255, 255, 255), (40, 60, 40))
    return i, None

BUILDERS["vicfalls"] = vicfalls
BUILDERS["falls"] = falls

def grade_bg(img):
    """Push backgrounds back so the white-headed cast pops (WCAG-style 3:1 separation):
    mute saturation, lower value, and darken the ground band where captions and TikTok UI sit."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] *= .7; hsv[..., 2] *= .8
    g = np.ones((H, 1), np.float32); g[FLOOR - 40:] = np.linspace(1, .62, H - FLOOR + 40)[:, None]
    hsv[..., 2] *= g
    return cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR)

INKP = (22, 20, 26)
def _rr(img, x0, y0, x1, y1, col, r=14, ink=True):
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1); r = int(min(r, (x1 - x0) // 2, (y1 - y0) // 2))
    for c_, th in (((INKP, 7) if ink else (None, 0)), (col, 0)):
        if c_ is None: continue
        e = th // 2
        cv2.rectangle(img, (x0 + r - e, y0 - e), (x1 - r + e, y1 + e), c_, -1); cv2.rectangle(img, (x0 - e, y0 + r - e), (x1 + e, y1 - r + e), c_, -1)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)): cv2.circle(img, (cx, cy), r + e, c_, -1, cv2.LINE_AA)

def draw_props(img, sh, t, ep):
    """Story props (2026-12-01) for physical comedy and literal sign gags. Shot field "props": a list of
    {"kind": sign|car|cake|money|box|bag|trophy|balloon, "x": world x, "text": for signs, "col": [B, G, R], "y": lift}."""
    for k, pr in enumerate(sh.get("props") or []):
        kd = pr.get("kind"); x = float(pr.get("x", 540)); y = FLOOR - float(pr.get("y", 0)); col = tuple(pr.get("col", (60, 170, 240)))
        if kd == "sign":
            lines_ = str(pr.get("text", "")).upper().split("\n")[:3]; hw = max(110, max(len(l_) for l_ in lines_) * 17 + 34)
            cv2.line(img, (int(x), int(y)), (int(x), int(y - 330)), INKP, 22); cv2.line(img, (int(x), int(y)), (int(x), int(y - 330)), (90, 110, 130), 12)
            top = y - 330 - 70 * len(lines_) - 24
            _rr(img, x - hw, top, x + hw, y - 320, col if pr.get("col") else (245, 245, 240), 16)
            for i_, l_ in enumerate(lines_): text(img, l_, x, top + 14 + i_ * 70, 54, col=(30, 30, 40), track=1, glow=0)
        elif kd == "car":
            bob = abs(math.sin(t * 9)) * 3
            _rr(img, x - 260, y - 190 - bob, x + 260, y - 70 - bob, col, 40)
            _rr(img, x - 150, y - 290 - bob, x + 120, y - 180 - bob, col, 36)
            _rr(img, x - 128, y - 272 - bob, x - 20, y - 196 - bob, (235, 220, 190), 14); _rr(img, x - 6, y - 272 - bob, x + 98, y - 196 - bob, (235, 220, 190), 14)
            for wx in (x - 160, x + 160):
                cv2.circle(img, (int(wx), int(y - 62)), 60, INKP, -1, cv2.LINE_AA); cv2.circle(img, (int(wx), int(y - 62)), 26, (190, 190, 196), -1, cv2.LINE_AA)
            cv2.circle(img, (int(x + 246), int(y - 150 - bob)), 16, (120, 230, 255), -1, cv2.LINE_AA)
        elif kd == "cake":
            _rr(img, x - 130, y - 150, x + 130, y - 20, (200, 160, 245), 18); _rr(img, x - 85, y - 250, x + 85, y - 150, (230, 200, 255), 16)
            for cx in (x - 40, x, x + 40):
                cv2.line(img, (int(cx), int(y - 250)), (int(cx), int(y - 300)), (90, 200, 250), 10)
                fl = 6 * math.sin(t * 13 + cx); cv2.ellipse(img, (int(cx), int(y - 312 + fl * .3)), (9, 16), 0, 0, 360, (60, 190, 255), -1, cv2.LINE_AA)
        elif kd == "money":
            for i_ in range(4): _rr(img, x - 90, y - 34 - i_ * 30, x + 90, y - 6 - i_ * 30, (110, 190, 110), 6)
            if pr.get("rain", True):
                r_ = random.Random(ep * 7 + k)
                for j in range(26):
                    fx = x + r_.uniform(-420, 420) + 40 * math.sin(t * 2 + j); fy = (r_.uniform(0, 1400) + t * 380) % 1500 + FLOOR - 1500
                    ang = 30 * math.sin(t * 4 + j); pts = cv2.boxPoints(((fx, fy), (64, 32), ang)).astype(np.int32)
                    cv2.fillConvexPoly(img, pts, (110, 190, 110), cv2.LINE_AA); cv2.polylines(img, [pts], True, INKP, 3, cv2.LINE_AA)
        elif kd == "box":
            _rr(img, x - 120, y - 210, x + 120, y, (90, 150, 205), 6); cv2.line(img, (int(x), int(y - 210)), (int(x), int(y)), (60, 110, 160), 10)
        elif kd == "bag":
            _rr(img, x - 80, y - 190, x + 80, y, col if pr.get("col") else (245, 245, 245), 10)
            cv2.ellipse(img, (int(x), int(y - 190)), (46, 46), 0, 180, 360, INKP, 8, cv2.LINE_AA)
            if pr.get("text"): text(img, str(pr["text"]).upper()[:6], x, y - 128, 40, col=(40, 40, 60), track=1, glow=0)
        elif kd == "trophy":
            cv2.ellipse(img, (int(x), int(y - 230)), (90, 100), 0, 0, 180, INKP, -1, cv2.LINE_AA); cv2.ellipse(img, (int(x), int(y - 230)), (82, 92), 0, 0, 180, (40, 200, 250), -1, cv2.LINE_AA)
            _rr(img, x - 18, y - 140, x + 18, y - 60, (40, 200, 250), 6); _rr(img, x - 70, y - 64, x + 70, y, (40, 160, 220), 8)
        elif kd == "balloon":
            by = y - 520 + 14 * math.sin(t * 2 + k)
            cv2.line(img, (int(x), int(y - 120)), (int(x + 8 * math.sin(t * 2)), int(by + 70)), INKP, 3, cv2.LINE_AA)
            cv2.ellipse(img, (int(x), int(by)), (66, 80), 0, 0, 360, INKP, -1, cv2.LINE_AA); cv2.ellipse(img, (int(x), int(by)), (60, 74), 0, 0, 360, col, -1, cv2.LINE_AA)

LOOK = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "series.json"))).get("look", "painted")
if os.environ.get("RB_LOOK"): LOOK = os.environ["RB_LOOK"]

def flat_bg(img):
    """Crisp flat cartoon background (2026-12-01): the builders' own flat shapes, a little brighter and more
    saturated, with thin clean ink edges. No painterly smoothing, no muting."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.12 + 6, 0, 255); hsv[..., 2] = np.clip(hsv[..., 2] * 1.06 + 10, 0, 255)
    p = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    ed = cv2.Canny(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 40, 110)
    ed = cv2.dilate(ed, np.ones((2, 2), np.uint8))
    p[ed > 0] = (p[ed > 0] * .28).astype(np.uint8)
    g = np.ones((H, 1, 1), np.float32); g[FLOOR - 40:] = np.linspace(1, .86, H - FLOOR + 40)[:, None, None]  # light ground falloff
    return np.clip(p * g, 0, 255).astype(np.uint8)

BG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "bg")
PAINTED_BG = set()

def painted_plate(n):
    """Painted semi-realistic background plate (2026-12-01): assets/bg/<set>.jpg|png, generated once per location
    and reused every episode. Cropped to fill 1080x1920; the ground line sits at about 70% height like FLOOR."""
    for ext in (".jpg", ".png", ".webp"):
        f = os.path.join(BG_DIR, n + ext)
        if os.path.exists(f):
            im = cv2.imread(f, cv2.IMREAD_COLOR)
            if im is None: return None
            h0, w0 = im.shape[:2]; sc = max(W / w0, H / h0)
            im = cv2.resize(im, (int(round(w0 * sc)), int(round(h0 * sc))), interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC)
            y0 = (im.shape[0] - H) // 2; x0 = (im.shape[1] - W) // 2
            return np.ascontiguousarray(im[y0:y0 + H, x0:x0 + W])
    return None

def get_set(n):
    k = (n, STYLE, LOOK)
    if k not in SETS:
        plate = painted_plate(n) if STYLE == "illus" else None
        if plate is not None:  # painted location: use it as-is (it is already finished art)
            PAINTED_BG.add(n); SETS[k] = (plate, None); return SETS[k]
        back, front = BUILDERS[n]()
        if STYLE == "anime":
            back = painted(back) if n in ("harare", "bulawayo", "home", "villa") else cel(back)
        if STYLE == "illus" and LOOK == "flat":
            back = flat_bg(back)
            if front is not None:
                f3 = flat_bg(np.ascontiguousarray(front[..., :3])); front = np.dstack([f3, front[..., 3]])
        elif STYLE == "illus":
            back = grade_bg(storybook(back))
            if front is not None:
                f3 = storybook(np.ascontiguousarray(front[..., :3])); front = np.dstack([f3, front[..., 3]])
            if front is not None:
                f3 = cel(np.ascontiguousarray(front[..., :3])); front = np.dstack([f3, front[..., 3]])
        SETS[k] = (back, front)
    return SETS[k]

def storybook(img):
    """Bright painted storybook background with clean ink edges."""
    p = cv2.stylization(img, sigma_s=60, sigma_r=.42)
    hsv = cv2.cvtColor(p, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.25 + 8, 0, 255); hsv[..., 2] = np.clip(hsv[..., 2] * 1.25 + 45, 0, 255)
    p = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    ed = cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (0, 0), 1.2), 30, 90)
    ed = cv2.dilate(ed, np.ones((2, 2), np.uint8))
    p[ed > 0] = (p[ed > 0] * .25).astype(np.uint8)
    return p

def cel(img):
    """Anime background: flattened colour bands, bolder saturation and ink lines."""
    sm = cv2.bilateralFilter(img, 9, 60, 9)
    hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.55 + 18, 0, 255); hsv[..., 2] = np.clip(np.round(hsv[..., 2] / 46) * 46 + 22, 0, 255)
    out = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR)
    ed = cv2.Canny(cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY), 22, 70)
    ed = cv2.dilate(ed, np.ones((3, 3), np.uint8))
    out[ed > 0] = (out[ed > 0] * .12).astype(np.uint8)
    yy = np.clip(np.linspace(0, H / FLOOR, H, dtype=np.float32), 0, 1)[:, None, None]
    grade = np.array((30, 8, -12), np.float32) * (1 - yy)
    return np.clip(out.astype(np.float32) + grade, 0, 255).astype(np.uint8)

_SH = np.array((92, 40, 58), np.float32); _HL = np.array((175, 225, 255), np.float32)
def palette(img):
    """EXOTICCENZO signature look: plum shadows, warm golden highlights."""
    f = img.astype(np.float32); lum = (f @ np.array((.114, .587, .299), np.float32))[..., None] / 255
    tone = _SH * (1 - lum) + _HL * lum
    return np.clip(f * .78 + tone * .22 * (.4 + lum), 0, 255).astype(np.uint8)

def painted(img):
    """Soft painted look for home scenes: watercolour smoothing with light ink."""
    p = cv2.stylization(img, sigma_s=50, sigma_r=.38)
    p = cv2.addWeighted(p, .82, cv2.GaussianBlur(img, (0, 0), 2), .18, 0)
    ed = cv2.Canny(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 40, 120)
    p[ed > 0] = (p[ed > 0] * .45).astype(np.uint8)
    return p

def speed_lines(img, t, strength=1.0, seed=0):
    r = random.Random(int(t * 12) + seed); c = (W / 2, 900); ov = img.copy()
    for _ in range(int(46 * strength)):
        a = r.uniform(0, math.tau); r0 = r.uniform(430, 620); r1 = r0 + r.uniform(260, 700); w = r.randint(2, 7)
        p0 = (int(c[0] + r0 * math.cos(a)), int(c[1] + r0 * math.sin(a))); p1 = (int(c[0] + r1 * math.cos(a)), int(c[1] + r1 * math.sin(a)))
        cv2.line(ov, p0, p1, (250, 250, 255), w, cv2.LINE_AA)
    return cv2.addWeighted(ov, .55, img, .45, 0)

# seated world height: seat level relative to the floor line
SEAT = 130
POSES_X = {
    "reach": dict(hip=(-20, -150), neck=(40, -262), head=(70, -300), hF=(168, -60), hB=(150, -92), fF=(40, 0), fB=(-96, 0)),  # 2027-01-01: leaning down to pull someone up (Framewise BRO/YOU rescue reel)
    "hang": dict(hip=(0, -150), neck=(0, -300), head=(0, -350), hF=(14, -470), hB=(-40, -200), fF=(22, 30), fB=(-16, 46)),  # arm up, grabbing the hand from above
    "sit": dict(hip=(0, -135), neck=(10, -282), head=(16, -342), hF=(70, -176), hB=(46, -170), fF=(112, 0), fB=(82, 0)),
    "seat": dict(hip=(0, -130), neck=(14, -278), head=(24, -338), hF=(96, -254), hB=(70, -240), fF=(90, 0), fB=(70, 0)),
    "lift": dict(hip=(0, -176), neck=(2, -322), head=(6, -382), hF=(78, -470), hB=(-70, -470), fF=(42, 0), fB=(-42, 0)),
    "curl": dict(hip=(0, -176), neck=(4, -322), head=(10, -382), hF=(56, -300), hB=(40, -176), fF=(34, 0), fB=(-34, 0)),
    "seat2": dict(hip=(0, -135), neck=(10, -282), head=(16, -342), hF=(70, -176), hB=(46, -170), fF=(112, 0), fB=(82, 0)),
    "eat": dict(hip=(0, -130), neck=(16, -278), head=(30, -336), hF=(76, -300), hB=(84, -238), fF=(90, 0), fB=(70, 0)),
    "game": dict(hip=(0, -135), neck=(22, -278), head=(42, -332), hF=(96, -212), hB=(78, -208), fF=(112, 0), fB=(82, 0)),
}


SKIN = [(52, 74, 102), (40, 58, 84), (66, 92, 128), (34, 48, 70), (84, 116, 156), (120, 158, 205)]
CLOTH = [(60, 60, 200), (190, 120, 40), (70, 170, 90), (40, 170, 230), (150, 60, 150), (215, 215, 220), (50, 50, 60), (30, 110, 200), (120, 200, 200), (100, 90, 180)]

def npc(i, x, y, sc, skin, shirt, pants, phase, kind="walk", dir_=1, hat=None):
    """A background person. y = feet, sc = size."""
    leg = 72 * sc; torso = 92 * sc; hd = 22 * sc; th = max(3, 15 * sc)
    hip = (x, y - leg * 1.05); nk = (x, hip[1] - torso)
    if kind == "walk":
        w = math.sin(phase) * 32 * sc
        lf, rf, la, ra = (x + w, y), (x - w, y), (x - w * .8, hip[1] - 8 * sc), (x + w * .8, hip[1] - 8 * sc)
    elif kind == "run":
        w = math.sin(phase * 1.6) * 42 * sc
        lf, rf, la, ra = (x + w, y - abs(w) * .2), (x - w, y - abs(w) * .2), (x - w, nk[1] + 40 * sc), (x + w, nk[1] + 40 * sc)
    elif kind == "stand":  # 2026-11-30: standing extras sway and gesture a little instead of freezing
        sw = math.sin(phase * .7) * 6 * sc; gq = max(0, math.sin(phase * .45)) * 40 * sc
        nk = (x + sw, nk[1] + abs(math.sin(phase * .7)) * 2 * sc)
        lf, rf, la, ra = (x - 15 * sc, y), (x + 15 * sc, y), (x - 26 * sc + sw, hip[1]), (x + 26 * sc + sw, hip[1] - gq)
    elif kind == "press":
        v = (math.sin(phase) + 1) / 2 * 42 * sc
        lf, rf, la, ra = (x - 22 * sc, y), (x + 22 * sc, y), (x - 42 * sc, nk[1] - 34 * sc - v), (x + 42 * sc, nk[1] - 34 * sc - v)
    elif kind == "squat":
        v = (math.sin(phase) + 1) / 2 * 34 * sc
        hip = (x, hip[1] + v); nk = (x, hip[1] - torso)
        lf, rf, la, ra = (x - 28 * sc, y), (x + 28 * sc, y), (x - 34 * sc, nk[1] + 2), (x + 34 * sc, nk[1] + 2)
    elif kind == "sit":
        hip = (x, y); nk = (x, y - torso); lf, rf = (x + 30 * sc * dir_, y + 22 * sc), (x + 20 * sc * dir_, y + 22 * sc)
        v = math.sin(phase) * 5 * sc
        la, ra = (x + 34 * sc * dir_, nk[1] + 44 * sc + v), (x + 24 * sc * dir_, nk[1] + 48 * sc)
    else:
        lf, rf, la, ra = (x, y), (x, y), (x + 26 * sc, nk[1] + 34 * sc), (x - 24 * sc, hip[1])
    if STYLE == "illus":
        # solid, rounded silhouettes instead of thin smeared sticks
        lt, tt, at = th * 1.3, th * 2.9, th * 1.05
        line(i, hip, lf, lt, pants); line(i, hip, rf, lt, pants)
        line(i, nk, la, at, shirt); line(i, nk, ra, at, shirt)
        line(i, (hip[0], hip[1] + 4 * sc), (nk[0], nk[1] + 10 * sc), tt, shirt)
    else:
        line(i, hip, lf, th, pants); line(i, hip, rf, th, pants)
        line(i, hip, nk, th * 1.5, shirt)
        line(i, nk, la, th * .8, shirt); line(i, nk, ra, th * .8, shirt)
    if kind == "press":
        line(i, (x - 70 * sc, la[1]), (x + 70 * sc, la[1]), max(2, 5 * sc), (150, 150, 160))
        for e_ in (x - 70 * sc, x + 70 * sc): circle(i, (e_, la[1]), 13 * sc, (50, 50, 60))
    if kind == "squat":
        line(i, (x - 74 * sc, nk[1] + 3), (x + 74 * sc, nk[1] + 3), max(2, 5 * sc), (150, 150, 160))
        for e_ in (x - 74 * sc, x + 74 * sc): circle(i, (e_, nk[1] + 3), 14 * sc, (50, 50, 60))
    hc = (nk[0], nk[1] - hd * 1.05)
    v_ = int(abs(x * 7.3 + y * 3.1)) % 9  # stable per-person variety (2026-11-30)
    hair_ = (22, 20, 26) if v_ % 3 else (40, 60, 90)
    if hat is None and v_ in (0, 4): circle(i, (hc[0], hc[1] - hd * .35), hd * 1.28, hair_)  # afro / puff
    circle(i, hc, hd, skin)
    if hat is None and v_ in (1, 5, 7): cv2.ellipse(i, (int(hc[0]), int(hc[1])), (int(hd * 1.02), int(hd * 1.02)), 0, 190, 350, hair_, -1, cv2.LINE_AA)  # short hair
    if hat is None and v_ == 2: circle(i, (hc[0] - 6 * sc * dir_, hc[1] - hd * 1.05), hd * .5, hair_)  # bun
    if v_ in (3, 6) and kind in ("walk", "stand"):  # shoulder bag / shopping bag
        bx_ = nk[0] - 18 * sc * dir_; rect(i, bx_ - 13 * sc, hip[1] - 26 * sc, bx_ + 13 * sc, hip[1] + 10 * sc, (40, 110, 200) if v_ == 3 else (220, 220, 225))
    if hat is not None:
        quad(i, [(hc[0] - hd, hc[1] - 4 * sc), (hc[0] - hd * .7, hc[1] - hd * 1.1), (hc[0] + hd * .7, hc[1] - hd * 1.1), (hc[0] + hd, hc[1] - 4 * sc)], hat)
    circle(i, (hc[0] + 7 * sc * dir_, hc[1] - 3 * sc), max(1.2, 2.6 * sc), (15, 15, 18))

LOCAL_STYLE = {"tokyo": [(30, 30, 34), (60, 60, 66), (235, 235, 240), (160, 90, 200), (70, 170, 220)],
 "paris": [(40, 44, 60), (120, 130, 150), (230, 225, 215), (40, 40, 46), (70, 60, 130)],
 "pariscafe": [(40, 44, 60), (120, 160, 190), (230, 225, 215), (40, 40, 46), (70, 60, 130), (100, 140, 170)],
 "dubai": [(245, 245, 245), (230, 235, 240), (30, 30, 36), (210, 225, 235)],
 "alley": [(26, 26, 30), (42, 44, 50), (34, 36, 54), (20, 20, 24)],
 "villa": [(230, 230, 235), (40, 90, 170), (190, 200, 210), (30, 40, 60)]}

def extras(img, sh, t, ep):
    """Everyday people who belong in this place; a different crowd each episode."""
    name = sh["set"]; shot_s = zlib.crc32(repr(("x", name, ep, sh.get("card", ""))).encode()) % 100000  # stable across runs (hash() is randomised per process)
    r = random.Random(ep * 97 + shot_s)
    outdoors = name in ("tokyo", "paris", "pariscafe", "dubai", "harare", "bulawayo", "port", "alley", "villa", "station", "bulawayo_station", "vicfalls", "falls", "newyork")
    want = sh.get("crowd", 0)
    style = LOCAL_STYLE.get(name, CLOTH)
    pick = lambda: (r.choice(SKIN if name in ("harare", "bulawayo", "alley", "station", "bulawayo_station", "vicfalls") else SKIN + SKIN[3:]), r.choice(style), r.choice(CLOTH[5:8] + [(70, 60, 45)]))
    if outdoors:
        # crowd reacts to big moments: walkers freeze and turn toward the action, a few film it on their phones
        rt = REACT.get("t"); rx = REACT.get("x", 540)
        reacting = rt is not None and 0 <= t - rt < 1.1
        for k in range(want or (r.randint(14, 22) if name in ("harare", "bulawayo", "station", "bulawayo_station") else r.randint(12, 18))):
            skin, shirt, pants = pick(); layer = r.random()
            y = FLOOR - 22 - layer * 34; sc = .78 + (1 - layer) * .34; spd = r.uniform(26, 62) * r.choice((-1, 1)); x0 = r.uniform(0, W + 200)
            kind = r.choice(("walk", "walk", "walk", "stand")); hat = r.choice((None, None, r.choice(CLOTH))) if name != "alley" else (28, 28, 34)
            delay = abs(((x0 + spd * (rt or 0)) % (W + 240) - 120) - rx) / 900 * .25 if reacting else 0
            if reacting and t - rt >= delay:
                x = (x0 + spd * rt) % (W + 240) - 120
                dir_ = 1 if rx > x else -1
                npc(img, x, y, sc, skin, shirt, pants, k, "stand", dir_, hat)
                if k % 4 == 1:  # phone filmer
                    hy_ = y - 72 * sc * 1.05 - 92 * sc - 22 * sc * 1.05
                    px_ = x + dir_ * 30 * sc
                    rect(img, px_ - 9 * sc, hy_ - 4 * sc, px_ + 9 * sc, hy_ + 26 * sc, (30, 30, 36))
                    circle(img, (px_, hy_ + 6 * sc), 3 * sc, (120, 230, 255) if int(t * 6) % 2 else (255, 255, 255))
            else:
                x = (x0 + spd * t) % (W + 240) - 120
                npc(img, x, y, sc, skin, shirt, pants, t * (4 + r.random() * 3) + k, kind, 1 if spd > 0 else -1, hat)
        for kind_, rx_ in REGULARS.get(name, []): regular(img, kind_, rx_, t, ep)
        # running gag: Bucket Hat Guy hides in every outdoor crowd (a different spot each episode)
        bx = 120 + (ep * 389) % 840; by = FLOOR - 30
        npc(img, bx, by, .9, SKIN[2], (70, 160, 80), (60, 50, 40), t * 2 + ep, "stand", 1 if bx < 540 else -1, (40, 140, 245))
    elif name == "gym":
        spots = [(120, "run"), (300, "press"), (470, "squat"), (640, "press"), (800, "squat"), (960, "run")]
        for k, (x, kind) in enumerate(spots):
            skin, shirt, pants = pick(); npc(img, x + r.uniform(-25, 25), FLOOR - 34, .82, skin, shirt, pants, t * (2.6 + k * .3) + k, kind)
        for k in range(want or 3):
            skin, shirt, pants = pick(); x = (r.uniform(0, W) + r.uniform(20, 50) * t) % (W + 200) - 100
            npc(img, x, FLOOR - 26, .95, skin, shirt, pants, t * 5 + k, "walk")
        ix = 540 + math.sin(t * .8) * 260
        npc(img, ix, FLOOR - 30, 1.0, SKIN[1], (30, 30, 200), (40, 40, 48), t * 4, "walk", 1, (30, 30, 200))
        text(img, "COACH", ix, FLOOR - 265, 22, col=(30, 30, 220), track=1, glow=0)
    elif name == "hotel":
        for k, x in enumerate((110, 330, 760, 970)):
            skin, shirt, pants = pick(); npc(img, x, FLOOR - 140, .72, skin, shirt, pants, t * 3 + k, "sit", 1 if k % 2 == 0 else -1)
            rect(img, x - 62, FLOOR - 120, x + 62, FLOOR - 100, (225, 228, 235)); rect(img, x - 8, FLOOR - 100, x + 8, FLOOR - 30, (120, 120, 128))
        wx = (r.uniform(0, W) + 70 * t) % (W + 200) - 100
        npc(img, wx, FLOOR - 30, .95, SKIN[0], (240, 240, 245), (28, 28, 34), t * 5, "tray"); rect(img, wx + 2, FLOOR - 222, wx + 60, FLOOR - 214, (205, 205, 212))
    elif name in ("plane", "train", "trainnight"):
        for k in range(want or 3):
            skin, shirt, pants = pick(); x = (30, 500, 1040)[k % 3]
            rect(img, x - 62, FLOOR - 380, x + 62, FLOOR - 40, (92, 72, 60)); npc(img, x, FLOOR - 175, .92, skin, shirt, pants, t * 2 + k, "sit", r.choice((1, -1)))
        cx = (r.uniform(0, W) + 44 * t) % (W + 200) - 100
        npc(img, cx, FLOOR - 40, 1.05, SKIN[2], (150, 60, 40), (40, 30, 30), t * 4, "tray", 1, (150, 60, 40))
    elif name == "ship":
        for k in range(want or 9):
            skin, shirt, pants = pick(); x = (r.uniform(0, W) + r.uniform(-30, 30) * t) % W
            npc(img, x, FLOOR - 95 - r.uniform(0, 70), r.uniform(.7, .95), skin, shirt, pants, t * 3 + k, r.choice(("walk", "stand", "stand")))
    elif name in ("mansion", "home", "gameroom", "desk", "auction"):
        n_ = want or 2
        for k in range(n_):
            skin, shirt, pants = pick(); x = (70 if k % 2 == 0 else 1010) + r.uniform(-25, 25) + (k // 2) * (90 if k % 2 == 0 else -90)
            npc(img, x, FLOOR - 28, .86, skin, shirt, pants, t * 2.2 + k, "stand", 1 if k % 2 == 0 else -1)

class Cam2:
    def __init__(s, ox, fy, z=Z): s.ox, s.fy, s.z = ox, fy, z
    def p(s, x, y): return (s.ox + x * s.z, s.fy + y * s.z)

CURRENT_EP = 1
EP_FITS = {}
REACT = {}
SIGNS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "signs.json")))
OUTDOOR_SETS = ("tokyo", "paris", "pariscafe", "dubai", "harare", "bulawayo", "port", "alley", "villa", "station", "bulawayo_station", "vicfalls", "falls", "newyork", "ship")

def pun_sign(img, name, ep):
    """Running background gag: a sign whose joke changes every episode (Bob's Burgers 'store next door' style)."""
    if name in OUTDOOR_SETS:
        lines = SIGNS["outdoor"][ep % len(SIGNS["outdoor"])]
        hw_ = max(110, max(map(len, lines)) * 12 + 30); x, y = min(905, W - 14 - hw_), FLOOR - 300  # hanging shop board, above the crowd's heads
        cv2.line(img, (x - 50, y - 210), (x - 50, y - 250), (50, 40, 34), 5, cv2.LINE_AA)
        cv2.line(img, (x + 50, y - 210), (x + 50, y - 250), (50, 40, 34), 5, cv2.LINE_AA)
        rect(img, x - hw_, y - 212, x + hw_, y, (70, 52, 40)); rect(img, x - hw_ + 8, y - 204, x + hw_ - 8, y - 8, (48, 58, 52))
        for i, l in enumerate(lines):
            text(img, l, x, y - 198 + i * 56, 30, col=(250, 252, 250), track=0, glow=0)
    else:
        lines = SIGNS["indoor"][ep % len(SIGNS["indoor"])]
        x, y = 905, FLOOR - 640
        hw_ = max(90, max(map(len, lines)) * 11 + 24); x = min(905, W - 14 - hw_)
        rect(img, x - hw_ - 6, y - 6, x + hw_ + 6, y + 184, (40, 40, 48)); rect(img, x - hw_, y, x + hw_, y + 178, (225, 238, 245))
        for i, l in enumerate(lines):
            text(img, l, x, y + 14 + i * 54, 28, col=(30, 30, 50), track=1, glow=0)

# Regulars: the same background people in the same places every episode (Simpsons-style), ready to be promoted later
REGULARS = {
    "harare": [("tout", 160), ("aunty", 760)], "bulawayo": [("aunty", 220), ("vendor", 640)],
    "station": [("tout", 330), ("vendor", 980)], "bulawayo_station": [("tout", 330), ("vendor", 980)], "paris": [("baguette", 260)], "vicfalls": [("vendor", 640), ("aunty", 900)], "falls": [("aunty", 880)], "pariscafe": [("baguette", 980)],
}
def regular(img, kind, x, t, ep):
    y = FLOOR - 28
    if kind == "tout":  # kombi tout: red cap, orange vest, arm up shouting
        npc(img, x, y, 1.0, SKIN[1], (40, 130, 240), (50, 45, 40), t * 3, "stand", 1, (40, 40, 200))
        cv2.line(img, (int(x + 10), int(y - 200)), (int(x + 40), int(y - 290 - 12 * abs(math.sin(t * 5)))), (40, 130, 240), 10, cv2.LINE_AA)
    elif kind == "aunty":  # aunty: purple doek, patterned dress, big shopping bag
        npc(img, x, y, .98, SKIN[0], (150, 60, 150), (150, 60, 150), t * 2, "stand", -1, (180, 80, 200))
        rect(img, x + 22, y - 110, x + 62, y - 60, (60, 160, 230)); cv2.line(img, (int(x + 26), int(y - 110)), (int(x + 18), int(y - 150)), (40, 40, 40), 3, cv2.LINE_AA)
    elif kind == "vendor":  # fruit vendor behind a crate
        npc(img, x, y, .95, SKIN[3], (60, 170, 90), (60, 50, 40), t * 2, "stand", 1, (230, 230, 235))
        rect(img, x - 60, y - 70, x + 60, y, (60, 110, 160))
        for k in range(5): circle(img, (x - 44 + k * 22, y - 76), 10, (40, 120, 240) if k % 2 else (40, 200, 240))
    elif kind == "baguette":  # Paris regular: beret, striped shirt, baguette
        npc(img, x, y, .96, SKIN[5], (230, 230, 235), (40, 40, 48), t * 2, "stand", 1, (30, 30, 34))
        cv2.line(img, (int(x - 30), int(y - 150)), (int(x + 30), int(y - 230)), (90, 170, 220), 12, cv2.LINE_AA)
STYLE = "classic"
def hash_str(t_): return sum(ord(c) * (i + 1) for i, c in enumerate(t_))
# Outfit eras, every 20 episodes. Styles only, no real logos.
OUTFITS = {
 "cenzo": [dict(top=(34, 34, 40), pants=(46, 46, 54), gear=["chain"]),
           dict(top=(150, 55, 120), pants=(38, 38, 44), gear=["chain", "fur"], fur=(24, 24, 28)),
           dict(top=(232, 232, 236), pants=(32, 32, 38), gear=["chain"]),
           dict(top=(26, 26, 30), pants=(26, 26, 30), gear=["chain", "fur"], fur=(60, 190, 240))],
 "clyde": [dict(top=(40, 130, 240), pants=(238, 238, 240), gear=["chain", "headphones"]),
           dict(top=(70, 220, 190), pants=(160, 90, 220), gear=["chain", "fur"], fur=(235, 225, 245)),
           dict(top=(220, 110, 220), pants=(245, 245, 245), gear=["chain"]),
           dict(top=(245, 245, 245), pants=(240, 170, 60), gear=["chain", "fur"], fur=(90, 220, 240))],
}
def glowup(who, base_):
    """Appearance by chapter: changes every 10 episodes, starting at episode 11."""
    L = dict(base_); stage = max(0, (CURRENT_EP - 1) // 10)
    if who == "prof": return L  # the Prof always wears his orange bucket hat and green shirt
    if who == "cenzo": L["muscle"] = min(1.0, stage * .34)
    if who == "clyde": L["scale"] = 1 + min(.09, stage * .03)
    look = (CURRENT_EP - 1) // 20
    fits = OUTFITS.get(who)
    ef_ = (EP_FITS or {}).get(who)
    if ef_:  # 2027-01-01: per-episode outfit from the script's top-level "outfits" (WARDROBE rule)
        L.update({k: (tuple(v) if isinstance(v, list) else v) for k, v in ef_.items() if k in ("top", "pants", "fur", "hoodie", "accent", "hair")})
        if "gear" in ef_: L["gear"] = list(ef_["gear"])
        return L
    if fits and look > 0:
        fit = fits[min(look, len(fits)) - 1]
        L.update({k: v for k, v in fit.items() if k != "gear"})
        L["gear"] = fit.get("gear", L.get("gear", []))
    elif not fits and look > 0:
        r_ = random.Random(hash_str(who) + look * 31)
        L["top"], L["pants"] = r_.choice(CLOTH), r_.choice(CLOTH)
    return L

# talking gestures (2026-11-30), hand targets relative to the neck; one per line, rotated so lines differ
GESTURES = [
    {"hF": (122, 18)},                        # point at the listener
    {"hF": (96, 70), "hB": (-60, 74)},        # open palms / shrug
    {"hF": (22, 34)},                         # hand on chest
    {"hF": (78, -80)},                        # hand raised
    {"hF": (92, -6)},                         # counting / making a point
    {"hF": (88, 62)},                         # explaining low
]

def draw_char(canvas, c, t, speaking, shot_t, mouth=False):
    L = glowup(c["who"], CAST[c["who"]])
    if STYLE == "anime": L["anime"] = True
    pose = c["pose"]
    P = POSES.get(pose) or POSES_X.get(pose) or POSES["stand"]
    P = {k: v for k, v in P.items()}
    if pose == "walk":
        P = dict(POSES["stand"]); w = math.sin(shot_t * 11) * 46
        P["fF"] = (w, 0); P["fB"] = (-w, 0); P["hF"] = (-w * .6, -176); P["hB"] = (w * .6, -176)
    if pose == "eat":
        P["hF"] = (70, -290 + math.sin(shot_t * 7) * 28)
    if pose == "lift":
        v = (math.sin(shot_t * 3.2) + 1) / 2 * 80; P["hF"] = (78, -390 - v); P["hB"] = (-70, -390 - v)
    if pose == "curl":
        v = (math.sin(shot_t * 4) + 1) / 2; P["hF"] = (56 - 8 * v, -190 - 130 * v)
    if pose == "game":
        j = math.sin(shot_t * 19) * 5; P["hF"] = (P["hF"][0] + j, P["hF"][1]); P["hB"] = (P["hB"][0] - j, P["hB"][1])
    mo = None
    if STYLE == "illus":
        ph0 = hash_str(c["who"]) % 7
        sw_ = 0 if (c.get("react") == "freeze" and 0 <= t - c.get("_rt", -99) < 1.4) else math.sin(t * 1.3 + ph0) * 5  # idle sway (frozen in a 'freeze' reaction)
        P["neck"] = (P["neck"][0] + sw_ * .6, P["neck"][1]); P["head"] = (P["head"][0] + sw_, P["head"][1])
        # hair/hat follow-through: trails the head's sway, walk bob and talking bob by a few frames
        hlx = -math.cos(t * 1.3 + ph0) * 3.5
        hly = (-math.cos(shot_t * 22) * 5 if pose == "walk" else 0) - (math.cos(shot_t * 10) * 2 if speaking else 0)
        c["_hlag"] = (hlx, hly)
        if pose == "walk":
            P = dict(P); w2 = math.sin(shot_t * 7) * 34  # slower, shorter stride: reads as a real walk, not skating
            P["fF"] = (w2, 0); P["fB"] = (-w2, 0); P["hF"] = (-w2 * .6, -176); P["hB"] = (w2 * .6, -176)
            bob = abs(math.sin(shot_t * 7)) * 12
            for k_ in ("hip", "neck", "head"): P[k_] = (P[k_][0], POSES["stand"][k_][1] - bob)  # step bob
        mo = float(mouth) if not isinstance(mouth, bool) else (1.0 if mouth else 0.0)
        mo = clamp((mo - .03) / .16) if speaking else 0.0
        ls = c.get("_ls")
        act = c.get("act"); rx_ = c.get("react"); rt_ = t - c.get("_rt", -99)
        if act and pose in ("stand", "sit", "seat", "seat2") and not c.get("_nogest"):
            # signature body poses (2026-12-01), held until changed: hands relative to the neck / hip
            n_, h_ = P["neck"], P["hip"]; w_ = math.sin(t * 9)
            A_ = {"hips": {"hF": (h_[0] + 46, h_[1] - 12), "hB": (h_[0] - 46, h_[1] - 12)},
                  "cross": {"hF": (n_[0] - 8, n_[1] + 66), "hB": (n_[0] + 24, n_[1] + 60)},
                  "flex": {"hF": (n_[0] + 78, n_[1] - 46), "hB": (n_[0] - 78, n_[1] - 46)},
                  "facepalm": {"hF": (P["head"][0] + 18, P["head"][1] + 4)},
                  "clap": {"hF": (n_[0] + 44 + 16 * w_, n_[1] + 52), "hB": (n_[0] + 30 - 16 * w_, n_[1] + 54)},
                  "shrug": {"hF": (n_[0] + 96, n_[1] + 34), "hB": (n_[0] - 96, n_[1] + 34)},
                  "point": {"hF": (n_[0] + 132, n_[1] + 14)}}.get(act, {})
            for hk_, v_ in A_.items(): P[hk_] = v_
            if act == "shrug": P["head"] = (P["head"][0], P["head"][1] + 8)
        if rx_ and 0 <= rt_ < 1.4:  # reactions to situations (2026-12-01)
            if rx_ == "take":  # double take: glance, back, then a hard snap
                k_ = 18 if .08 < rt_ < .22 else (34 if .45 < rt_ < .75 else 0)
                P["head"] = (P["head"][0] + k_, P["head"][1] - (10 if k_ > 20 else 0))
            elif rx_ == "laugh":  # laughing fit: fast head shake, hands on belly
                P["head"] = (P["head"][0] + math.sin(t * 60) * 4, P["head"][1] + abs(math.sin(t * 18)) * 8)
                P["hF"] = (P["hip"][0] + 30, P["hip"][1] - 60); P["hB"] = (P["hip"][0] - 10, P["hip"][1] - 56)
            elif rx_ == "jawdrop": P["head"] = (P["head"][0] - 6, P["head"][1] - 14 * ease(rt_ / .15))
        if act or (rx_ in ("take", "laugh", "jawdrop", "freeze") and 0 <= rt_ < 1.4): pass
        elif speaking and ls is not None and pose in ("stand", "sit", "seat", "seat2") and not c.get("_nogest"):
            G = GESTURES[(hash_str(c["who"]) + int(c.get("_li", 0))) % len(GESTURES)]
            g = ease(clamp((ls - .06) / .24)); ant = .5 * math.sin(clamp(ls / .12) * math.pi)  # small wind-up first
            for hk_, (dx_, dy_) in G.items():
                tx_, ty_ = P["neck"][0] + dx_, P["neck"][1] + dy_ - mo * 18  # hand bounces with the voice
                bx_, by_ = P[hk_]
                P[hk_] = (bx_ + (tx_ - bx_) * g, by_ + (ty_ - by_) * g + ant * 14)
            P["head"] = (P["head"][0] + 6 * g, P["head"][1] + math.sin(shot_t * 10) * 3 * mo)  # lean into the line
            c["_hlag"] = (c["_hlag"][0] - 7 * (1 - g) * (ls < .5), c["_hlag"][1])  # hair trails the lean-in
        elif not speaking and c.get("_listen"):
            P["head"] = (P["head"][0], P["head"][1] + max(0, math.sin(t * 3.1 + ph0)) * 5)  # listener nods
    elif speaking:
        b = math.sin(shot_t * 10)
        P["head"] = (P["head"][0], P["head"][1] + b * 4)
        if pose == "stand":
            P["hF"] = (86 + b * 12, -262 + b * 30)
    pw, ph = 640, 860
    patch = np.zeros((ph, pw, 3), np.uint8)
    ox, fy = pw // 2, ph - 30
    m = c.get("mood", "neutral")
    if STYLE == "illus" and c.get("react") == "jawdrop" and 0 <= t - c.get("_rt", -99) < 1.4: m = "shock"; mo = 1.0
    if speaking and STYLE != "illus":
        m = "shock" if mouth else "neutral"
    if c.get("prop") == "table":  # cafe table under a sitting character (Paris terrace)
        ty = int(fy + P["hip"][1] * Z * L.get("scale", 1) + 18)
        rect(patch, ox - 12, ty, ox + 12, fy - 6, (95, 100, 110)); rect(patch, ox - 70, fy - 14, ox + 70, fy, (95, 100, 110))
        cv2.ellipse(patch, (ox, ty), (150, 24), 0, 0, 360, (175, 185, 195), -1, cv2.LINE_AA)
        cv2.ellipse(patch, (ox, ty), (150, 24), 0, 0, 360, (110, 115, 125), 4, cv2.LINE_AA)
    if STYLE == "illus":
        hand = E.fig_illus(patch, Cam2(ox, fy, Z * L.get("scale", 1)), 0, 0, P, L, t, m, mo=mo, look=c.get("_look", (0.0, 0.0)), hlag=c.get("_hlag", (0.0, 0.0)))
    else:
        hand = E.fig(patch, Cam2(ox, fy, Z * L.get("scale", 1)), 0, 0, P, L, t, m)
    if pose == "lift":
        hy_ = int(hand[1]); bx0 = int(ox - 240); bx1 = int(ox + 240)
        cv2.line(patch, (bx0, hy_), (bx1, hy_), (150, 150, 158), 11, cv2.LINE_AA)
        for px_ in (bx0 + 10, bx0 + 36, bx1 - 10, bx1 - 36):
            cv2.line(patch, (px_, hy_ - 62), (px_, hy_ + 62), (60, 60, 70), 22, cv2.LINE_AA)
    if pose == "curl":
        hx_, hy_ = int(hand[0]), int(hand[1])
        cv2.line(patch, (hx_ - 40, hy_), (hx_ + 40, hy_), (120, 120, 128), 11, cv2.LINE_AA)
        for px_ in (hx_ - 40, hx_ + 40): cv2.circle(patch, (px_, hy_), 22, (60, 60, 70), -1, cv2.LINE_AA)
    if pose == "game":
        rect(patch, hand[0] - 18, hand[1] - 14, hand[0] + 58, hand[1] + 26, (36, 36, 44))
    if pose == "eat":
        cv2.line(patch, (int(hand[0]), int(hand[1])), (int(hand[0] + 26), int(hand[1] - 38)), (210, 210, 210), 6, cv2.LINE_AA)
    if c["face"] == "l":
        patch = cv2.flip(patch, 1)
    if STYLE == "illus":
        # squash & stretch around the feet: gentle idle breathing, plus a springy pop when a line starts
        ph_ = hash_str(c["who"]) % 7
        sy = 1 + .014 * math.sin(t * 2.6 + ph_)
        ls = c.get("_ls")
        if ls is not None and ls < .6:
            md = c.get("_md") or c.get("mood", "neutral")
            A = {"shock": .16, "angry": .12, "happy": .09}.get(md, .06)
            if md == "shock":  # 2026-12-07 cartoon take: 2-frame squash, tall stretch held while shaking, settle
                sy *= (1 - .14) if ls < .07 else (1 + .13 if ls < .42 else 1 + .13 * math.exp(-(ls - .42) * 14))
            else:
                sy *= 1 - A * math.exp(-ls * 8) * math.cos(ls * 24)
        sx = 1 / sy
        M_ = np.float32([[sx, 0, ox * (1 - sx)], [0, sy, fy * (1 - sy)]])
        patch = cv2.warpAffine(patch, M_, (pw, ph), flags=cv2.INTER_LINEAR)
    g = cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY).astype(np.float32)
    a = np.clip(g / 12, 0, 1)[..., None]
    x0 = int(c["x"] - ox); y0 = int(FLOOR - fy)
    lsj = c.get("_ls")
    if STYLE == "illus" and c.get("mood") in ("shock", "scared") and lsj is not None and lsj < .7:
        x0 += int(math.sin(t * 95) * 4 * (1 - lsj / .7))  # shiver on a shock line
    xa, xb = max(0, x0), min(W, x0 + pw); ya, yb = max(0, y0), min(H, y0 + ph)
    if c.get("_alpha", 1) <= 0: return
    if STYLE == "illus":
        ov_ = canvas.copy()
        cv2.ellipse(ov_, (int(c["x"]), int(FLOOR - 4)), (int(95 * Z * L.get("scale", 1)), int(16 * Z)), 0, 0, 360, (20, 20, 30), -1, cv2.LINE_AA)
        cv2.addWeighted(ov_, .38, canvas, .62, 0, canvas)
    if STYLE == "anime":
        m = (a[..., 0] > .45).astype(np.uint8)
        sh_ = m & ((1 - np.roll(m, -14, axis=1)) | (1 - np.roll(m, -12, axis=0)))
        patch = patch.copy(); patch[sh_ > 0] = (patch[sh_ > 0] * np.array((.62, .5, .55))).astype(np.uint8)
        ring = cv2.dilate(m, np.ones((12, 12), np.uint8)) - m
        patch[ring > 0] = (14, 12, 18); a = np.maximum(a, ring[..., None].astype(np.float32))
    sub = canvas[ya:yb, xa:xb].astype(np.float32); pa = patch[ya - y0:yb - y0, xa - x0:xb - x0].astype(np.float32)
    al = a[ya - y0:yb - y0, xa - x0:xb - x0]
    canvas[ya:yb, xa:xb] = np.clip(sub * (1 - al) + pa * al, 0, 255).astype(np.uint8)
    mood_ = c.get("mood", "neutral")
    if STYLE == "illus" and (c.get("react") == "cry" or mood_ == "cry"):  # tears streaming
        zz = Z * L.get("scale", 1); d_ = 1 if c["face"] == "r" else -1
        hx = c["x"] + P["head"][0] * zz * d_; hy = FLOOR - 30 + P["head"][1] * zz
        for k_, ex_ in enumerate((8, 36)):
            x_ = hx + (ex_ + 4) * 1.22 * zz * d_; y0_ = hy - 30 * zz
            for j in range(4):
                yy_ = y0_ + ((t * 160 + j * 22 + k_ * 11) % 90) * zz
                circle(canvas, (x_ + (j % 2) * 3 * zz, yy_), 5 * zz, (240, 200, 120))
    if STYLE in ("anime", "illus") and mood_ in ("shock", "angry", "happy", "smug"):
        zz = Z * L.get("scale", 1); d_ = 1 if c["face"] == "r" else -1
        hx = c["x"] + P["head"][0] * zz * d_; hy = FLOOR - 30 + P["head"][1] * zz
        ink = (16, 14, 20)
        if mood_ == "shock":
            b = math.sin(shot_t * 6) * 4; cx_, cy_ = hx + 60 * zz * d_, hy - 34 * zz + b
            pts = np.array([(cx_, cy_ - 30 * zz), (cx_ + 13 * zz, cy_), (cx_, cy_ + 15 * zz), (cx_ - 13 * zz, cy_)], np.int32)
            cv2.fillConvexPoly(canvas, pts, (250, 215, 140), cv2.LINE_AA); cv2.polylines(canvas, [pts], True, ink, 4, cv2.LINE_AA)
            circle(canvas, (cx_ - 3 * zz, cy_ - 2 * zz), 3 * zz, (255, 255, 255))
        elif mood_ == "angry":
            cx_, cy_ = hx - 44 * zz * d_, hy - 52 * zz
            for a_ in (0, 90, 180, 270):
                cv2.ellipse(canvas, (int(cx_), int(cy_)), (int(13 * zz), int(13 * zz)), a_, 200, 300, (40, 40, 235), 7, cv2.LINE_AA)
        else:
            for k_ in range(3):
                x_ = hx + (8 + k_ * 9) * zz * d_; y_ = hy + 14 * zz
                cv2.line(canvas, (int(x_), int(y_)), (int(x_ - 6 * zz * d_), int(y_ + 9 * zz)), (150, 130, 245), 4, cv2.LINE_AA)

def duration(tx): return .65 + len(tx) / 16.0


BUBBLE_COLORS = [(250, 250, 252), (205, 240, 255), (215, 245, 215), (250, 225, 215), (245, 215, 245), (190, 235, 255), (225, 225, 255)]
SET_LANG = {"tokyo": "ja", "paris": "fr", "pariscafe": "fr", "dubai": "ar"}
_DJ = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
LANG_FONT = {"ja": (_CJK, 0), "ko": (_CJK, 1), "zh": (_CJK, 2)}
RTL = {"ar", "he", "fa", "ur"}
_tr_cache = {}

def tr_mask(tx, lang, size=44, maxw=660):
    """Render a translated line to a mask, wrapped to the bubble."""
    from PIL import Image, ImageDraw, ImageFont
    key = (tx, lang, size)
    if key in _tr_cache: return _tr_cache[key]
    path, idx = LANG_FONT.get(lang, (_DJ, 0))
    font = ImageFont.truetype(path, size, index=idx, layout_engine=ImageFont.Layout.RAQM)
    kw = dict(direction="rtl", language=lang) if lang in RTL else dict(language=lang)
    words = list(tx) if lang in LANG_FONT else tx.split(" ")
    sep = "" if lang in LANG_FONT else " "
    lines, cur = [], ""
    for w in words:
        t2 = (cur + sep + w) if cur else w
        if font.getlength(t2, **kw) > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = t2
    if cur: lines.append(cur)
    lh = int(size * 1.34); wd = int(max(font.getlength(l, **kw) for l in lines)) + 8; ht = lh * len(lines) + 8
    im = Image.new("L", (wd, ht), 0); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        d.text(((wd - font.getlength(l, **kw)) / 2, i * lh), l, font=font, fill=255, **kw)
    a = np.asarray(im, np.float32) / 255
    _tr_cache[key] = a
    return a

def font_ok(lang):
    return lang not in LANG_FONT or os.path.exists(LANG_FONT[lang][0])

def trap_bed(N, sr, seed):
    """Original dark trap instrumental. Generated fresh per episode; no existing song or melody."""
    r = np.random.default_rng(1000 + seed)
    bpm = 132 + int(r.integers(0, 17)); step = 60 / bpm / 4
    root = 41.2 * 2 ** (int(r.integers(0, 7)) / 12)
    scale = [0, 3, 5, 7, 10]
    out_ = np.zeros(N, np.float32)
    def put(at, x, g=1):
        i = int(at * sr); j = min(N, i + len(x))
        if 0 <= i < N: out_[i:j] += x[:j - i] * g
    def env(d, k):
        u = np.arange(int(d * sr)) / sr; return u, np.exp(-u * k)
    bars = int(N / sr / (step * 16)) + 2
    bass = [int(r.choice(scale)) for _ in range(4)]
    bass[0] = 0
    pat808 = [0, 3, 6, 10, 11, 14]
    bell = [12 + int(r.choice(scale)) for _ in range(8)]
    bell_steps = sorted(int(v) for v in r.choice(32, 8, replace=False))
    for b in range(bars):
        t0 = b * 16 * step
        note = bass[b % 4]
        for st_ in pat808:
            if r.random() < .12: continue
            d = step * 3.4; u, e = env(d, 2.2)
            f = root * 2 ** (note / 12)
            gl = np.cumsum(np.full(len(u), f)) / sr
            w = np.tanh(2.4 * np.sin(2 * np.pi * gl)) * e
            put(t0 + st_ * step, w.astype(np.float32), .85)
        u, e = env(.2, 26)
        nz = r.normal(0, 1, len(u)).astype(np.float32)
        snare = (nz * .8 + np.sin(2 * np.pi * 190 * u) * .5) * e
        put(t0 + 8 * step, snare, .55)
        roll = int(r.integers(0, 4))
        for h in range(16):
            sub = 3 if h in (6, 14) and roll else 1
            for q in range(sub):
                u, e = env(.05, 150)
                hat = r.normal(0, 1, len(u)).astype(np.float32) * e
                hat = np.diff(hat, prepend=0)
                put(t0 + (h + q / sub) * step, hat, .26 if h % 2 == 0 else .15)
        if b % 2 == 0:
            for k, st2 in enumerate(bell_steps):
                u, e = env(.7, 5)
                f = root * 8 * 2 ** (bell[k] / 12)
                w = (np.sin(2 * np.pi * f * u) + .4 * np.sin(2 * np.pi * f * 2.76 * u)) * e
                put(t0 + st2 * step, w.astype(np.float32), .13)
    return out_ / max(1e-6, np.abs(out_).max()) * .8

def night_plate(img, sh):
    """2026-12-07: the night grade for painted backgrounds (before, painted sets stayed in daylight at night)."""
    f_ = img.astype(np.float32) * np.array((.62, .42, .36), np.float32)
    cx_ = np.mean([c_["x"] for c_ in sh["cast"]]) if sh["cast"] else W / 2
    hh_, ww_ = img.shape[:2]
    yy_, xx_ = np.mgrid[0:hh_, 0:ww_].astype(np.float32)
    pool = np.exp(-(((xx_ - cx_ * ww_ / W) / (430 * ww_ / W)) ** 2 + ((yy_ - (FLOOR - 260) * hh_ / H) / (560 * hh_ / H)) ** 2))[..., None]
    f_ = f_ + pool * (img.astype(np.float32) * np.array((.55, .85, 1.25), np.float32) - f_) * .85
    return np.clip(f_, 0, 255).astype(np.uint8)


class Show:
    def __init__(s, ep):
        global CURRENT_EP, STYLE, EP_FITS
        s.e = json.load(open(f"{HERE}/scripts/ep{ep:03d}.json")); s.n = ep; CURRENT_EP = ep; EP_FITS = s.e.get("outfits") or {}
        STYLE = os.environ.get("RB_STYLE") or s.e.get("style") or ("illus" if ep >= S.get("illus_from", 10 ** 9) else S.get("style", "classic"))
        anime = STYLE == "anime"
        F.FONT = HERE + ("/assets/fonts/Bangers-Regular.ttf" if anime else "/assets/fonts/Fredoka-Bold.ttf") if STYLE != "classic" else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
        F.PROP = F.STROKE = STYLE != "classic"; F.text_patch.cache_clear()
        t = 0; s.tl = []; s.ev = []; s.info = {}; s.sp = []
        s.stat_ev = [(0.0, list(s.e.get("status") or []))]  # live status bar: (time, chips)
        s.drops = []  # music cuts (start time) for twists
        s.blackouts = []; s.intros = []  # 2026-12-02 research tools
        s.nametags = []; s._tagged = set()  # 2026-12-06 clarity tools
        s.hushes = []  # 2026-12-07 story-craft tools
        s.floods = []; s.thuds = []; s.glows = []; s.stamps = []  # 2027-01-01 proverb-film tools
        for sh in s.e["shots"]:
            a = t; lines = []; rw = None
            if sh.get("rewind") and s.tl:  # VHS rewind into this shot (replays the previous shot backwards)
                rw = (t, t + .7); t += .7
            sk = None
            if sh.get("skip"):  # 2027-01-01: sun-and-moon time skip over the shot itself ("3 YEARS LATER")
                sk = (t, t + 1.5); t += 1.5
            tc = None
            if sh.get("timecard"):  # 2026-12-02: full-screen time-skip card ("3 HOURS LATER...") before the shot
                tc = (t, t + 1.0); t += 1.0
            for ln in sh["lines"]:
                oh_ = ln[2] if len(ln) > 2 and isinstance(ln[2], dict) else {}
                if oh_.get("hush"):  # 2026-12-07: half a second of dead silence + wide group reaction before the punchline
                    hd_ = .5 if oh_["hush"] is True else float(oh_["hush"]); s.hushes.append((t, t + hd_)); t += hd_
                # silent beat (silent episodes): {"beat": seconds} shows the text as an on-screen action caption, no voice
                bt = ln[2].get("beat") if len(ln) > 2 and isinstance(ln[2], dict) else None
                x = np.zeros(int(float(bt) * 44100), np.float32) if bt else V.say(ln[0], ln[1]); au = len(x) / 44100
                d = au + .16; s.info[t] = (au, V.envelope(x))
                if not bt: s.sp.append((t + .08, x))
                o_ = ln[2] if len(ln) > 2 and isinstance(ln[2], dict) else {}
                if o_.get("status") is not None: s.stat_ev.append((t, list(o_["status"])))
                if o_.get("drop"): s.drops.append(t)
                if o_.get("flood"): s.floods.append((t, t + d, str(o_["flood"]).upper()[:8]))  # 2027-01-01: fantasy flood
                if o_.get("thud"): s.thuds.append(t)
                if o_.get("stamp"): s.stamps.append((t, min(t + 1.4, t + d), str(o_["stamp"]).upper()[:18]))  # 2027-01-01: 1-3 word slam card (Framewise 'OUT OF ARROWS', 'THEY RAN.')
                if o_.get("glow"): s.glows.append((t, t + d, o_["glow"]))  # 2027-01-01: light bloom on a character ("who") at the key moment  # 2027-01-01: music cuts, one heavy hit on this line
                if o_.get("blackout"):  # impact by omission: the hit happens off screen, on a black frame
                    off_ = 0.0 if o_["blackout"] is True else float(o_["blackout"]); s.blackouts.append((t + off_, t + off_ + .45))
                if ln[0] != "vo" and ln[0] not in s._tagged:  # 2026-12-06: who's who for new viewers (first line per character)
                    s._tagged.add(ln[0])
                    if not any(c_.get("intro") for c_ in sh.get("cast", []) if c_["who"] == ln[0]): s.nametags.append((t, ln[0], t + d))
                for c_ in sh.get("cast", []):  # NEW CHARACTER intro on their first line of the episode
                    if c_.get("intro") and c_["who"] == ln[0] and c_["who"] not in {w_ for _, w_, _ in s.intros}:
                        s.intros.append((t, c_["who"], str(c_["intro"])))
                lines.append((t, t + d, ln)); t += d
            card = end = None
            if sh.get("card"):
                x = V.say("cenzo", sh["card"]); d = max(1.6, len(x) / 44100 + .4)
                s.sp.append((t + .2, x)); card = (t, t + d); t += d
            mo = None
            if sh.get("moral"):  # 2027-01-01: two-line meaning card, second line lands after the first
                ml_ = [str(m_).upper() for m_ in sh["moral"]][:2]; mo = (t, t + 1.2 + 1.1 * len(ml_)); t = mo[1]
            if sh.get("end"):
                x = V.say("narrator", sh["end"]); s.next = s.e.get("next", "NEXT EPISODE TOMORROW"); y = V.say("narrator", s.next)
                s.sp.append((t + .15, x)); s.sp.append((t + .25 + len(x) / 44100, y))
                d = max(1.3, (len(x) + len(y)) / 44100 + .25)
                if s.e.get("vote"): d += 1.3  # on-screen vote: time to read the options
                end = (t, t + d); t += d
            s.tl.append(dict(a=a, b=t, sh=sh, lines=lines, card=card, end=end, rw=rw, tc=tc, sk=sk, mo=mo))
        if s.e.get("promo"):
            x = V.say("cenzo", "NEED A VIDEO LIKE THIS FOR YOUR BUSINESS? MESSAGE ME. WE MAKE THEM.")
            s.sp.append((t + .25, x)); d = max(4.5, len(x) / 44100 + 1.0)
            s.tl.append(dict(a=t, b=t + d, sh=dict(set=s.e["shots"][-1]["set"], cast=[], lines=[], promo=True), lines=[], card=None, end=None)); t += d
        if s.e.get("hook"):
            # Loop end: cut back to the opening shot with the hook on screen, so the replay feels seamless
            d = 0.9; sh0 = s.e["shots"][0]
            s.tl.append(dict(a=t, b=t + d, sh=dict(set=sh0["set"], cast=[dict(c) for c in sh0["cast"]], lines=[], loop=True), lines=[], card=None, end=None)); t += d
        s.D = t + .15
        # free edit layer (fx.py): colour grade, grain, transitions, animated captions, extra SFX
        s.fx = ep >= S.get("fx_from", 10 ** 9) and STYLE == "illus"
        # cinematic 2.5D layer (cine.py): parallax, depth of field, rim light, tilt, atmosphere
        s.cine = s.fx and (ep >= S.get("cine_from", 10 ** 9) or os.environ.get("RB_CINE") == "1")
        s.cuts = [(x["a"], "zoom" if x["sh"].get("loop") else ("glitch" if x["sh"].get("mystery") else X.kind_for(k))) for k, x in enumerate(s.tl) if k]  # loop back in with a zoom

    def shot_at(s, t):
        for x in s.tl:
            if x["a"] <= t < x["b"]: return x
        return s.tl[-1]

    def frame(s, t):
        """Split-screen shots (2026-11-30): shot field "split": ["LEFT LABEL", "RIGHT LABEL"] with 2+ cast.
        Each half is a close-up on one of the first two cast members (the bad choice vs the good one), with a
        divider and a label on each side; captions run across the bottom as usual. Rule card, end card and the
        hook frame stay full-screen."""
        x = s.shot_at(t); sh = x["sh"]; sp = sh.get("split")
        if not getattr(s, "_inner", False) and any(a_ <= t < b_ for a_, b_ in getattr(s, "blackouts", [])):
            img = np.zeros((H, W, 3), np.uint8)  # impact by omission: black frame, the sound does the work
            text(img, f"THE RULE BOOK  ·  EP {s.n}  ·  @EXOTICCENZO", 505, 250, 34, track=2, glow=.2)
            return s.rewatch_layer(img, t)
        tc = x.get("tc")
        if tc and tc[0] <= t < tc[1] and not getattr(s, "_inner", False):
            img = s.timecard(str(sh["timecard"]), t - tc[0])
            text(img, f"THE RULE BOOK  ·  EP {s.n}  ·  @EXOTICCENZO", 505, 250, 34, track=2, glow=.2)
            img = s.rewatch_layer(img, t)  # 2026-12-03: the secret frame at 5.0 s also shows when a timecard covers it
            if getattr(s, "fx", False): img = X.transition(img, t, s.cuts)
            return img
        rw = x.get("rw")
        if rw and rw[0] <= t < rw[1] and not getattr(s, "_inner", False):
            k_ = s.tl.index(x); pv_ = s.tl[k_ - 1]; p_ = (t - rw[0]) / (rw[1] - rw[0])
            tp = pv_["b"] - .05 - (p_ ** 1.6) * max(.1, pv_["b"] - pv_["a"] - .1)  # previous shot, backwards, speeding up
            s._inner = True
            try: img = s.frame(tp)
            finally: s._inner = False
            img = X.vhs(img, t, s.n)
            text(img, "<< REWIND", 505, 820, 96, track=6, glow=.3)
            return X.grain(img, t) if getattr(s, "fx", False) and LOOK != "flat" else img
        if (sp and len(sh.get("cast", [])) >= 2 and STYLE == "illus" and not getattr(s, "_inner", False)
                and not (x["card"] and x["card"][0] <= t) and not (x["end"] and x["end"][0] <= t)
                and not (s.e.get("hook") and t < 2.2) and not sh.get("loop")):
            hw = W // 2
            halves = []
            for c_ in sh["cast"][:2]:  # crop each half around where that character's face lands
                fr = s._frame(t, focus=c_["who"], bare=True); c0 = int(clamp(s._fx - hw / 2, 0, W - hw))
                halves.append(fr[:, c0:c0 + hw])
            img = np.ascontiguousarray(np.hstack(halves))
            cv2.rectangle(img, (hw - 4, 0), (hw + 4, H), (250, 250, 250), -1)
            for i_, (lb, colr) in enumerate(zip(sp[:2], ((40, 40, 215), (70, 170, 60)))):
                lt = str(lb).upper()[:12]; cx_ = hw // 2 + i_ * hw; lw = int(len(lt) * 26 + 40)
                cv2.rectangle(img, (cx_ - lw // 2, 340), (cx_ + lw // 2, 404), colr, -1)
                text(img, lt, cx_, 340, 40, track=3, glow=0)
            tag = img[252:312, 130:880].astype(np.float32); img[252:312, 130:880] = (tag * .35).astype(np.uint8)
            text(img, f"THE RULE BOOK  ·  EP {s.n}  ·  @EXOTICCENZO", 505, 250, 34, track=2, glow=.2)
            cur = None
            for a, b, ln in x["lines"]:
                if a <= t < b: cur = (a, b, ln)
            if cur: s.words(img, cur, t)
            if getattr(s, "fx", False): img = X.transition(img, t, s.cuts)
            img = s.rewatch_layer(img, t)
            if getattr(s, "fx", False) and LOOK != "flat": img = X.grain(img, t)
            return img
        img = s._frame(t)
        return img if getattr(s, "_inner", False) else s.film(img, t, x)

    def film(s, img, t, x):
        """Proverb-film tools (2027-01-01, from @lastonestandingani's 133x log story and @saint_creativs' 142x
        12-eggs fable): letterbox bars, sun-and-moon time skip, fantasy flood, two-line meaning card. Overlays
        only: the painted background underneath is never regraded."""
        sh = x["sh"]; A_ = (60, 200, 255)
        mo = x.get("mo")
        if mo and mo[0] <= t < mo[1]:
            u = t - mo[0]; k = ease(u / .25)
            img = (img * (1 - .78 * k)).astype(np.uint8)
            for i_, ml_ in enumerate([str(m_).upper() for m_ in sh["moral"]][:2]):
                ka = ease((u - .15 - 1.1 * i_) / .22)
                if ka <= 0: continue
                body = "\n".join(textwrap.wrap(ml_, 15)[:2]); fs = 84
                text(img, body, 540, 640 + i_ * 250, int(fs * (1 + .25 * (1 - ka))), col=(255, 255, 255) if i_ == 0 else A_, alpha=ka, glow=.25)
            text(img, f"THE RULE BOOK  ·  EP {s.n}  ·  @EXOTICCENZO", 505, 250, 34, track=2, glow=.2)
            return img
        sk = x.get("sk")
        if sk and sk[0] <= t < sk[1]:
            u = (t - sk[0]) / (sk[1] - sk[0])
            ov_ = img.copy(); ov_[:] = (40, 20, 30); img = cv2.addWeighted(img, .72, ov_, .28, 0)
            cx, cy, r = 540, 980, 620
            for j_, (col, moon) in enumerate((((60, 215, 255), False), ((235, 235, 225), True))):
                a_ = math.pi * (1 + ((u * 2.2 + j_ * .5) % 1.0))  # each crosses the sky twice: days going by
                px_, py_ = int(cx + r * math.cos(a_)), int(cy + r * math.sin(a_) * .9)
                if py_ > 900: continue
                if not moon:
                    gl_ = img.copy(); cv2.circle(gl_, (px_, py_), 95, col, -1, cv2.LINE_AA); img = cv2.addWeighted(img, .75, gl_, .25, 0)
                cv2.circle(img, (px_, py_), 58, col, -1, cv2.LINE_AA)
                if moon: cv2.circle(img, (px_ + 24, py_ - 14), 50, (60, 40, 50), -1, cv2.LINE_AA)
            ka = ease((u - .05) / .15) * (1 - ease((u - .88) / .12))
            text(img, str(sh["skip"]).upper()[:20], 540, 1080, 92, col=(60, 225, 255), alpha=ka, glow=.3)
        for a_, b_, ft_ in getattr(s, "floods", []):
            if a_ <= t < b_:
                rg_ = np.random.default_rng(int(a_ * 100)); n_ = int(min(36, 2 + (t - a_) * 16))
                pts = rg_.uniform((90, 330), (990, 1200), (36, 2)); szs = rg_.integers(56, 110, 36)
                for i_ in range(n_):
                    ki = ease((t - a_ - i_ / 16) / .15)
                    text(img, ft_, int(pts[i_][0]), int(pts[i_][1]), max(8, int(szs[i_] * X.bounce(t - a_ - i_ / 16, .25))), col=(80, 220, 110), alpha=ki * .95, glow=.2)
        ins_ = sh.get("insert")
        if ins_ in ("grip", "fistbump"):  # 2027-01-01: macro close-up of the contact moment (Framewise: hands gripping in the storm)
            u_ = t - x["a"]; k_ = ease(u_ / .25)
            dk_ = np.zeros_like(img); dk_[:] = (46, 30, 24)
            img = cv2.addWeighted(img, 1 - .95 * k_, dk_, .95 * k_, 0)
            cy_ = 900; meet_ = ease(u_ / .5)
            for sd_ in (-1, 1):
                x0_ = 540 + sd_ * 700; x1_ = 540 + sd_ * int(40 + 600 * (1 - meet_))
                y0_ = cy_ + (260 if sd_ < 0 else -260) if ins_ == "grip" else cy_
                cv2.line(img, (x0_, y0_), (x1_, cy_), (28, 24, 24), 92, cv2.LINE_AA); cv2.line(img, (x0_, y0_), (x1_, cy_), (250, 250, 252), 70, cv2.LINE_AA)
                cv2.circle(img, (x1_, cy_), 66, (28, 24, 24), -1, cv2.LINE_AA); cv2.circle(img, (x1_, cy_), 54, (252, 252, 254), -1, cv2.LINE_AA)
            if meet_ > .95:
                gl_ = np.zeros_like(img); cv2.circle(gl_, (540, cy_), 150, (255, 245, 230), -1, cv2.LINE_AA)
                img = np.clip(img.astype(np.int16) + (cv2.GaussianBlur(gl_, (0, 0), 70) * .8).astype(np.int16), 0, 255).astype(np.uint8)
                for j_ in range(2):
                    rr_ = int(80 + 320 * (((u_ - .5) * 1.1 + j_ * .5) % 1.0))
                    cv2.circle(img, (540, cy_), rr_, (255, 248, 235), 3, cv2.LINE_AA)
                rg_ = np.random.default_rng(int(u_ * 8))
                for p_ in rg_.uniform((140, 500), (940, 1300), (26, 2)): cv2.circle(img, (int(p_[0]), int(p_[1])), 3, (255, 240, 210), -1, cv2.LINE_AA)
            text(img, f"THE RULE BOOK  ·  EP {s.n}  ·  @EXOTICCENZO", 505, 250, 34, track=2, glow=.2)  # the watermark stays on every frame
        for a_, b_, st_ in getattr(s, "stamps", []):
            if a_ <= t < b_:
                u_ = t - a_; ka_ = ease(u_ / .12) * (1 - ease((u_ - (b_ - a_) + .2) / .2))
                text(img, st_, 540, 470, int(min(112, 1500 // max(1, len(st_))) * (1 + .35 * max(0, 1 - u_ / .14))), col=(255, 255, 255), alpha=ka_, glow=.35)
        wx_ = sh.get("weather")
        if wx_ in ("snow", "rain", "blizzard"):  # 2027-01-01: falling snow or rain drawn over the shot (the painting itself is untouched)
            rg_ = np.random.default_rng(7); n_ = 160 if wx_ == "blizzard" else 90
            P_ = rg_.uniform((0, 0), (W, H), (n_, 2)); sp_ = rg_.uniform(.6, 1.4, n_)
            ov_ = img.copy()
            for i_ in range(n_):
                if wx_ == "rain":
                    y_ = (P_[i_, 1] + t * 1900 * sp_[i_]) % H; x_ = (P_[i_, 0] + t * 120) % W
                    cv2.line(ov_, (int(x_), int(y_)), (int(x_ + 10), int(y_ + 46)), (235, 225, 215), 2, cv2.LINE_AA)
                else:
                    dx_ = 900 if wx_ == "blizzard" else 60
                    y_ = (P_[i_, 1] + t * 420 * sp_[i_]) % H; x_ = (P_[i_, 0] - t * dx_ * sp_[i_] + 40 * math.sin(t * 2 + i_)) % W
                    if wx_ == "blizzard": cv2.line(ov_, (int(x_), int(y_)), (int(x_ + 34), int(y_ - 8)), (250, 245, 240), 3, cv2.LINE_AA)
                    else: cv2.circle(ov_, (int(x_), int(y_)), int(3 + 3 * sp_[i_]), (250, 248, 245), -1, cv2.LINE_AA)
            img = cv2.addWeighted(ov_, .75, img, .25, 0)
        for a_, b_, gw_ in getattr(s, "glows", []):
            if a_ <= t < b_:
                cs_ = {c_["who"]: c_ for c_ in sh.get("cast", [])}
                if gw_ in cs_:
                    k_ = ease((t - a_) / .3) * (1 - ease((t - b_ + .3) / .3))
                    px_, py_ = float(cs_[gw_]["x"]), float(FLOOR - 330 * Z)
                    M_ = getattr(s, "_M", None)
                    if M_ is not None: px_, py_ = M_[0, 0] * px_ + M_[0, 2], M_[1, 1] * py_ + M_[1, 2]  # follow the camera (close-ups)
                    gx_, gy_ = int(px_), int(py_)
                    gl_ = np.zeros_like(img); cv2.circle(gl_, (gx_, gy_), 120, (255, 250, 240), -1, cv2.LINE_AA)
                    gl_ = cv2.GaussianBlur(gl_, (0, 0), 60)
                    img = np.clip(img.astype(np.int16) + (gl_ * .9 * k_).astype(np.int16), 0, 255).astype(np.uint8)
                    rr_ = int(90 + 140 * ((t - a_) % .9) / .9)
                    cv2.circle(img, (gx_, gy_), rr_, (255, 250, 240), 2, cv2.LINE_AA)
        if sh.get("letterbox"):
            h_ = int(150 * ease((t - x["a"]) / .45))
            if h_ > 0: img[:h_] = 0; img[H - h_:] = 0
        return img

    _RAYS = None
    def timecard(s, txt, u):
        """Time-skip card (2026-12-02, from Savage Mum / 30-day series research): purple sunburst that turns slowly,
        the text slams in big and yellow with a 3D extrusion, then holds. Our own design, no borrowed show assets."""
        if Show._RAYS is None:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            Show._RAYS = (np.arctan2(yy - H * .45, xx - W / 2), np.hypot(yy - H * .45, xx - W / 2) / H)
        ang, rad = Show._RAYS
        ray = (np.sin(ang * 14 + u * .9) > 0).astype(np.float32)
        base = np.array((70, 22, 60), np.float32); lit = np.array((120, 40, 105), np.float32)
        img = base + (lit - base) * (ray * .55 + .45 * (1 - np.clip(rad * 1.6, 0, 1)))[..., None]
        img = img.astype(np.uint8)
        txt = txt.upper().strip()
        lines_ = textwrap.wrap(txt, 12)[:3]; body = "\n".join(lines_)
        fs = 128 if max(len(l_) for l_ in lines_) <= 9 else 104
        sc = X.bounce(u, .32); fz = int(fs * sc / 2) * 2
        y0 = 700 - (len(lines_) - 1) * fs // 2
        for dz in range(10, 0, -1):
            text(img, body, 540 + dz, y0 + dz, fz, col=(30 + dz * 3, 20 + dz * 2, 60 + dz * 5), glow=0)
        text(img, body, 540, y0, fz, col=(60, 225, 255), glow=.3)
        return img

    def _frame(s, t, focus=None, bare=False):
        x = s.shot_at(t); sh = x["sh"]; st = t - x["a"]
        back, front = get_set(sh["set"])
        cur = None
        for a, b, ln in x["lines"]:
            if a <= t < b: cur = (a, b, ln)
        vo_ = cur if (cur and cur[2][0] not in {c_["who"] for c_ in sh["cast"]}) else None  # narration (voice-over) line
        if vo_: cur = None
        # poses change as lines land
        cast = {c["who"]: dict(c) for c in sh["cast"]}
        for a, b, ln in x["lines"]:
            if a <= t and len(ln) > 2:
                who_ = ln[0] if ln[0] in cast else ln[2].get("on")
                if who_ in cast:
                    cast[who_].update({k_: v_ for k_, v_ in ln[2].items() if k_ != "on"})
                    if ln[2].get("react"): cast[who_]["_rt"] = a + ln[2].get("react_at", 0)
        REACT.clear()
        if cur and cur[2][0] in cast:
            md0 = (cur[2][2].get("mood") if len(cur[2]) > 2 else None) or cast[cur[2][0]].get("mood")
            if md0 in ("shock", "angry"): REACT.update(t=cur[0], x=cast[cur[2][0]]["x"])
            cast[cur[2][0]]["_ls"] = t - cur[0]; cast[cur[2][0]]["_li"] = int(cur[0] * 10)
            cast[cur[2][0]]["_md"] = (cur[2][2].get("mood") if len(cur[2]) > 2 else None)
        img = back.copy()
        closeup_ = STYLE == "illus" and cur is not None and not (x["card"] and x["card"][0] <= t)
        painted_ = sh["set"] in PAINTED_BG
        if painted_ and not sh.get("promo"):
            # painted location (2026-12-01): background people and the pun sign live INSIDE the painting:
            # smaller, further back, softened and coloured by the painting's light. Indoors the painting's own
            # seats and furniture do the job, so no code-drawn crowd there.
            lay = np.zeros_like(img)
            if not closeup_: pun_sign(lay, sh["set"], s.n)
            if sh["set"] in OUTDOOR_SETS: extras(lay, sh, t, s.n)
            m = (lay.max(axis=2) > 6).astype(np.float32)
            if m.any():
                amb = cv2.GaussianBlur(img, (0, 0), 25).astype(np.float32)
                # 2026-12-07: background people blend into the painting: half the colour, the painting's light,
                # softer edges (never see-through: no ghosts), so they read as far-off people, not stickers
                gl_ = lay.astype(np.float32).mean(2, keepdims=True)
                lay = lay.astype(np.float32) * .5 + gl_ * .5
                lay = lay * .4 + amb * .6
                lay = cv2.GaussianBlur(lay, (0, 0), 2.6); m = cv2.GaussianBlur(m, (0, 0), 1.5)[..., None] * .97
                img = np.clip(img.astype(np.float32) * (1 - m) + lay * m, 0, 255).astype(np.uint8)
        elif STYLE == "illus" and not sh.get("promo") and not closeup_: pun_sign(img, sh["set"], s.n)
        if not sh.get("promo") and not painted_:
            if STYLE in ("anime", "illus"):
                lay = np.zeros_like(img); extras(lay, sh, t, s.n)
                m = (lay.max(axis=2) > 6).astype(np.uint8); ring = cv2.dilate(m, np.ones((5, 5), np.uint8)) - m
                if STYLE == "illus":
                    # background people: muted and softer so they never compete with the leads
                    gl = cv2.cvtColor(cv2.cvtColor(lay, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
                    lay = cv2.addWeighted(cv2.addWeighted(lay, .6, gl, .4, 0), .78, np.full_like(lay, 150), .22, 0)
                img[m > 0] = lay[m > 0]; img[ring > 0] = (16, 14, 20)
            else:
                extras(img, sh, t, s.n)
        draw_props(img, sh, t, s.n)
        if sh.get("night") and STYLE == "illus":  # night scene (2026-12-01): cold dark set, warm pool of light on the cast
            f_ = img.astype(np.float32) * np.array((.62, .42, .36), np.float32)
            cx_ = np.mean([c_["x"] for c_ in sh["cast"]]) if sh["cast"] else W / 2
            yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32)
            pool = np.exp(-(((xx_ - cx_) / 430) ** 2 + ((yy_ - (FLOOR - 260)) / 560) ** 2))[..., None]
            f_ = f_ + pool * (img.astype(np.float32) * np.array((.55, .85, 1.25), np.float32) - f_) * .85
            img = np.clip(f_, 0, 255).astype(np.uint8)
        cine_ = getattr(s, "cine", False) and not sh.get("promo")
        if cine_:
            bg0 = img.copy()  # background layer (set, sign, crowd) before the leads are drawn
        spk = cur[2][0] if cur else None
        fspk = spk  # who the camera frames (2026-12-07: reaction cutaways, a cut every ~1.8 s like breakout cartoons)
        if cur and spk in cast and len(cast) > 1 and not (x["card"] and x["card"][0] <= t):
            oc_ = cur[2][2] if len(cur[2]) > 2 and isinstance(cur[2][2], dict) else {}
            cu_ = oc_.get("cut", True); L_ = cur[1] - cur[0]
            if cu_ is not False and (L_ >= 2.6 or isinstance(cu_, (str, dict))):
                ca_ = cur[0] + max(1.0, L_ * .5)
                if ca_ <= t < ca_ + .7:
                    lw_ = cu_.get("who") if isinstance(cu_, dict) else (cu_ if isinstance(cu_, str) else None)
                    if lw_ not in cast or lw_ == spk:
                        oth_ = [c_ for c_ in cast if c_ != spk]; lw_ = min(oth_, key=lambda w_: abs(cast[w_]["x"] - cast[spk]["x"]))
                    fspk = lw_
                    if isinstance(cu_, dict) and cu_.get("mood"): cast[lw_]["mood"] = cu_["mood"]
                    elif cast[lw_].get("mood") in (None, "neutral"): cast[lw_]["mood"] = "sideeye"
        order = list(cast.values())
        for c in order:  # eye-lines: look at the speaker (or the nearest other person); glance away now and then
            others = [o_ for o_ in order if o_ is not c]
            tgt = cast[spk] if spk and spk in cast and spk != c["who"] else (min(others, key=lambda o_: abs(o_["x"] - c["x"])) if others else None)
            if tgt is None: c["_look"] = (0.0, 0.0)
            else:
                fd = 1 if c.get("face", "r") == "r" else -1
                lx_ = .9 if (tgt["x"] - c["x"]) * fd >= 0 else -.7
                st_me = c.get("pose") in ("stand", "walk"); st_tg = tgt.get("pose") in ("stand", "walk")
                ly_ = .35 if (st_me and not st_tg) else (-.35 if (st_tg and not st_me) else 0.0)
                if ((t + hash_str(c["who"]) % 5) % 3.3) < .35 and c["who"] != spk: lx_, ly_ = -.2, -.5  # glance
                c["_look"] = (lx_, ly_)
            c["_listen"] = bool(spk) and c["who"] != spk
            c["_nogest"] = c["who"] == "clyde" and sh.get("prop") in ("phone", "book")
        for c in order:
            talk = bool(cur) and c["who"] == spk and t - cur[0] < s.info[cur[0]][0] + .08
            mouth = False
            if talk:
                env = s.info[cur[0]][1]; k = int(clamp(t - cur[0] - .08, 0, 999) * 30)
                mouth = float(env[k]) if k < len(env) else 0.0
            draw_char(img, c, t, talk, st, mouth)
            if c.get("label") and not (s.e.get("hook") and (t < 2.2 or sh.get("loop"))) and not (cur and len(cur[2]) > 2 and isinstance(cur[2][2], dict) and cur[2][2].get("callout") and t - cur[0] > .1) and not (x["card"] and x["card"][0] <= t) and not (x["end"] and x["end"][0] <= t):  # labelled concept stickman (2026-11-30; 2027-01-01 every labelled character keeps its white pill, the speaker's is bigger, like the TALENT vs DISCIPLINE race reel)
                seated_ = c.get("pose") not in ("stand", "walk")
                sc_ = glowup(c["who"], CAST[c["who"]]).get("scale", 1)
                big_ = c["who"] == spk; fs_ = 46 if big_ else 30
                lt = str(c["label"]).upper()[:12]; lw = int(len(lt) * fs_ * .66 + fs_ * 1.1); lh = int(fs_ * 1.45)
                ly = int(FLOOR - ((480 if seated_ else 560) + 16) * Z * sc_) - lh; lx = int(c["x"])
                myst_ = "?" in lt
                if myst_ and int(t * FPS) % 9 < 2: lx += int(((t * 997) % 1 - .5) * 30)  # glitchy jitter for a mystery label
                bg_ = (150, 40, 130) if myst_ else (246, 246, 246); fg_ = (255, 255, 255) if myst_ else (22, 22, 26)
                x0_, x1_ = lx - lw // 2, lx + lw // 2; r_ = lh // 2
                cv2.rectangle(img, (x0_ + r_, ly), (x1_ - r_, ly + lh), bg_, -1, cv2.LINE_AA)
                cv2.circle(img, (x0_ + r_, ly + r_), r_, bg_, -1, cv2.LINE_AA); cv2.circle(img, (x1_ - r_, ly + r_), r_, bg_, -1, cv2.LINE_AA)
                text(img, lt, lx, ly + int(fs_ * .12), fs_, col=fg_, track=2, glow=0)
        if front is not None:
            a = front[..., 3:].astype(np.float32) / 255
            img = np.clip(img * (1 - a) + front[..., :3] * a, 0, 255).astype(np.uint8)
        if sh.get("prop") == "book":
            f = cast["clyde"]; bx = int(f["x"]) - 120; by = FLOOR - 330
            rect(img, bx, by, bx + 150, by + 100, (40, 80, 140)); rect(img, bx + 12, by + 8, bx + 140, by + 92, (70, 130, 200))
            rect(img, bx + 60, by + 34, bx + 95, by + 62, (120, 220, 255))
        if sh.get("prop") == "phone" and "clyde" in cast:  # Clyde holding up his phone (social post gag); optional shot field phone_text
            f = cast["clyde"]; d = 1 if f.get("face", "r") == "r" else -1
            bx = int(f["x"]) + d * 70 - 45; by = FLOOR - 400
            rect(img, bx - 6, by - 6, bx + 96, by + 176, (30, 30, 36)); rect(img, bx, by + 8, bx + 90, by + 160, (245, 235, 225))
            rect(img, bx + 8, by + 18, bx + 82, by + 92, (150, 190, 220))
            circle(img, (bx + 45, by + 50), 18, (60, 90, 130))
            label(img, sh.get("phone_text", "4K LIKES")[:11], bx + 6, by + 128, .5, (40, 40, 200))
        # slow push in
        pv, i_, pr = W / 2, 0, clamp(st / max(.1, x["b"] - x["a"]))
        tx = 0.
        if cur:
            i_ = [q[0] for q in x["lines"]].index(cur[0]); pv = cast[spk]["x"]
            pr = clamp((t - cur[0]) / max(.1, cur[1] - cur[0]))
            if cast[spk].get("mood") == "shock" and t - cur[0] < .3:
                tx = math.sin(t * 70) * 11
        z = 1.05 + .09 * (i_ % 2) + .025 * pr
        ty = 0.
        if STYLE == "anime":
            if cur:
                dt = t - cur[0]; z += .12 * math.exp(-dt / .07) - .03 * math.exp(-dt / .25) * math.sin(dt * 30)
                if cast[spk].get("mood") in ("shock", "angry") and dt < .45:
                    tx = math.sin(t * 83) * 16 * (1 - dt / .45); ty = math.cos(t * 71) * 12 * (1 - dt / .45)
            if x["card"] and x["card"][0] <= t < x["card"][0] + .5:
                dt = t - x["card"][0]; z += .2 * math.exp(-dt / .1); ty += math.sin(t * 90) * 14 * (1 - dt / .5)
        s._z = z
        M = np.array([[z, 0, (1 - z) * pv + tx], [0, z, (1 - z) * FLOOR + ty]], np.float32)
        if STYLE == "illus" and cast:  # 2026-12-01: group framing fills the screen with the cast, not the road
            cxs_ = [c_["x"] for c_ in cast.values()]; cx_ = (min(cxs_) + max(cxs_)) / 2
            zz_ = clamp(1.5 - (max(cxs_) - min(cxs_)) / 1400, 1.2, 1.5) + .03 * pr; hy_ = FLOOR - 520 * Z
            M = np.array([[zz_, 0, clamp(W / 2 - zz_ * cx_, W - zz_ * W, 0) + tx], [0, zz_, clamp(760 - zz_ * hy_, H - zz_ * H, 0) + ty]], np.float32)
            s._z = zz_
        wide_ = False; tilt_ = 0.0
        if focus and focus in cast:  # split-screen half: steady close-up on one character
            c_ = cast[focus]; zc = 1.62
            hy = FLOOR - (480 if c_.get("pose") not in ("stand", "walk") else 560) * Z * glowup(focus, CAST[focus]).get("scale", 1)
            ox_ = clamp(W / 2 - zc * c_["x"], W - zc * W, 0); s._fx = zc * c_["x"] + ox_  # where the face lands on screen
            M = np.array([[zc, 0, ox_], [0, zc, clamp(700 - zc * hy, H - zc * H, 0)]], np.float32); s._z = zc
        elif STYLE == "illus" and cur and not (x["card"] and x["card"][0] <= t):
            # TikTok cartoon framing: hard cut to a close-up on whoever talks
            prev = x["lines"][i_ - 1][2][0] if i_ else None
            zc = (1.38 if prev == spk else 1.78) + .04 * pr
            gi_ = sum(len(y_["lines"]) for y_ in s.tl if y_["a"] < x["a"]) + i_  # line number across the whole episode
            wide_ = (fspk == spk and gi_ % 4 == 3 and len(cast) > 1 and cast[spk].get("mood") not in ("shock", "angry", "happy"))
            seated = cast[fspk]["pose"] not in ("stand", "walk")
            hy = FLOOR - (480 if seated else 560) * Z * glowup(fspk, CAST[fspk]).get("scale", 1)
            fxc = cast[fspk]["x"]
            if wide_:  # wide two-shot: everyone in frame, breaks the face-after-face rhythm
                xs_ = [c_["x"] for c_ in cast.values()]; fxc = (min(xs_) + max(xs_)) / 2
                zc = clamp(1.5 - (max(xs_) - min(xs_)) / 1400, 1.2, 1.5) + .03 * pr; hy += 90
            ox_ = clamp(W / 2 - zc * fxc, W - zc * W, 0)
            oy_ = clamp((800 if wide_ else 690) - zc * hy, H - zc * H, 0)  # 2026-12-02: face sits above the caption band
            dt = t - cur[0]; md_ = cast[fspk].get("mood") if fspk == spk else None
            if md_ in ("shock", "angry", "happy"):
                # punch-in on reactions/punchlines: snap ~14% tighter, hold, then ease back out
                k_ = 1.0 if dt < .9 else max(0.0, 1 - (dt - .9) / .3)
                zc2 = zc * (1 + .14 * k_)
                fx_ = cast[fspk]["x"]; fy_ = hy + 120
                ox_ = clamp(ox_ - (zc2 - zc) * fx_, W - zc2 * W, 0); oy_ = clamp(oy_ - (zc2 - zc) * fy_, H - zc2 * H, 0); zc = zc2
            if md_ in ("shock", "angry") and dt < .6:  # dutch tilt: short camera roll on shock/angry lines
                tilt_ = 2.5 * (1 - dt / .6) ** 2 * (1 if (i_ + s.n) % 2 else -1)
            if md_ in ("shock", "angry") and dt < .3:
                d_ = 1 - dt / .3
                ox_ += math.sin(t * 83) * 22 * d_; oy_ += math.cos(t * 71) * 14 * d_
            M = np.array([[zc, 0, ox_], [0, zc, oy_]], np.float32); s._z = zc
        s._M = M
        if cine_:
            close_ = bool(focus) or (STYLE == "illus" and cur is not None and not (x["card"] and x["card"][0] <= t) and not wide_)
            walk_ = bool(cast) and all(c_.get("pose") == "walk" for c_ in cast.values())
            dirw = (1 if next(iter(cast.values())).get("face", "r") == "r" else -1) if walk_ else 0
            s._M = M
            img = C.compose(img, bg0, M, "_painted" if sh["set"] in PAINTED_BG else sh["set"], t, plate=(night_plate(back, sh) if sh.get("night") else back) if sh["set"] in PAINTED_BG else None, realset=sh["set"], close=close_, wide=wide_, tilt=tilt_, travel=-dirw * 170 * st, flat=LOOK == "flat" and sh["set"] not in PAINTED_BG)
        else:
            img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR)
        if getattr(s, "fx", False): img = X.grade(img, flat=LOOK == "flat")
        if STYLE != "illus": img = (img.astype(np.float32) * F.vignette()).astype(np.uint8)
        if STYLE == "anime": img = palette(img)
        A = (50, 190, 255)
        shade = np.ones((H, 1, 1), np.float32); shade[:300] = np.linspace(.85 if STYLE == "illus" else .38, 1, 300, dtype=np.float32)[..., None, None]
        img = (img.astype(np.float32) * shade).astype(np.uint8)
        if bare: return img
        hk = s.e.get("hook")
        # Series tag (2026-11-30 decluttered): only on the hook frame, the loop frame and the end card, where it tells
        # a new viewer this is a numbered series; no handle, TikTok already shows it
        if True:  # watermark on every frame (Vincenzo, 2026-12-01)
            tag = img[252:312, 130:880].astype(np.float32); img[252:312, 130:880] = (tag * .35).astype(np.uint8)
            text(img, f"THE RULE BOOK  ·  EP {s.n}  ·  @EXOTICCENZO", 505, 250, 34, track=2, glow=.2)
        bd_ = s.e.get("badge")
        if bd_ and t >= 2.05 and not sh.get("loop") and not (x["end"] and x["end"][0] <= t) and not (x.get("mo") and x["mo"][0] <= t < x["mo"][1]):  # 2027-01-02: 'That one friend who...' premise badge for the whole episode (@humoranimations0, 2.7M followers)
            ka_ = ease((t - 2.05) / .25); bt_ = str(bd_)[:40]; bfs_ = min(36, int(960 / (max(1, len(bt_)) * .84))); bw_ = min(1040, int(len(bt_) * bfs_ * .84 + 70))  # 2027-01-02: shrink long badges so they never spill off the frame
            ov_ = img.copy(); cv2.rectangle(ov_, (540 - bw_ // 2, 392), (540 + bw_ // 2, 452), (250, 250, 250), -1)
            img = cv2.addWeighted(ov_, .96 * ka_, img, 1 - .96 * ka_, 0)
            text(img, bt_, 540, 398 + (36 - bfs_) // 2, bfs_, col=(20, 20, 24), alpha=ka_, track=1, glow=0)
        if hk and (t < 2.2 or sh.get("loop")):
            hk_a = 1 if sh.get("loop") else 1 - ease((t - 2.05) / .15)
            # 80-day countdown badge (eps 21-100 = DAY 1-80, the Collector's deadline): progress hook like 'Day 1 to Day 30'
            # 2026-11-30: the DAY N/80 badge moved to the end card, so the first frame is only the hook
            st_ = s.e.get("strap", S.get("strap"))  # 2026-12-06: one-line premise for viewers who land on a late episode
            if st_ and not sh.get("loop"):
                dm_ = re.search(r"\d+", str((s.e.get("status") or [""])[0])); st_ = str(st_).replace("{days}", dm_.group() if dm_ else "?").upper()
                sw_ = int(len(st_) * 17 + 50)
                ov_ = img.copy(); cv2.rectangle(ov_, (505 - sw_ // 2, 318), (505 + sw_ // 2, 366), (24, 22, 30), -1)
                img = cv2.addWeighted(ov_, .85 * hk_a, img, 1 - .85 * hk_a, 0)
                text(img, st_, 505, 322, 30, col=(140, 255, 170), alpha=hk_a, track=1, glow=0)
            dy_ = 52 if (st_ and not sh.get("loop")) else 0
            vr = s.e.get("voted")  # vote result as a number on frame one, e.g. "87% OF YOU SAID LIE" (max 24 chars)
            if vr:
                vt = str(vr).upper()[:24]; vw = int(len(vt) * 25 + 50)
                ov_ = img.copy(); cv2.rectangle(ov_, (505 - vw // 2, 330 + dy_), (505 + vw // 2, 392 + dy_), (40, 200, 255), -1)
                img = cv2.addWeighted(ov_, .95 * hk_a, img, 1 - .95 * hk_a, 0)
                text(img, vt, 505, 330 + dy_, 38, col=(20, 20, 24), alpha=hk_a, track=2, glow=0)
            for dz in range(9, 0, -1):  # 3D extrusion: stacked dark copies down-right
                text(img, hk, 505 + dz, (410 if vr else 390) + dy_ + dz, 108, col=(40 + dz * 4, 30 + dz * 3, 70 + dz * 6), alpha=hk_a, glow=0)
            text(img, hk, 505, (410 if vr else 390) + dy_, 108, alpha=hk_a)
        # live status bar (2026-11-30): up to 3 stakes chips under the series tag that can change mid-episode
        # (line option {"status": [...]}): a changed chip pops and flashes; a chip starting with "!" is a red danger chip;
        # in a "mystery" shot the numbers glitch to "?"
        cur_st, chg_t, chg = [], -9.0, set(); old_st = []
        for i_e, (te, ch_) in enumerate(s.stat_ev):
            if te <= t:
                prev_ = cur_st; cur_st = ch_
                if i_e: chg = {j for j, c_ in enumerate(ch_) if j >= len(prev_) or prev_[j] != c_}; chg_t = te; old_st = prev_
        if cur_st and not (hk and (t < 2.2 or sh.get("loop"))) and not (x["end"] and x["end"][0] <= t) and not (x["card"] and x["card"][0] <= t):
            chips = []
            for jj_, c_ in enumerate(cur_st[:2]):
                c_ = str(c_).upper(); red_ = c_.startswith("!"); c_ = c_.lstrip("!")[:14]
                if jj_ in chg and t - chg_t < .6 and jj_ < len(old_st):  # 2026-12-02: numbers count up/down to the new value
                    n_new = re.search(r"\d+", c_); n_old = re.search(r"\d+", str(old_st[jj_]))
                    if n_new and n_old:
                        v_ = round(int(n_old.group()) + (int(n_new.group()) - int(n_old.group())) * ease((t - chg_t) / .6))
                        c_ = c_[:n_new.start()] + str(v_) + c_[n_new.end():]
                if sh.get("mystery") and int(t * 12) % 3: c_ = "".join("?" if ch.isdigit() else ch for ch in c_)
                chips.append((c_, red_))
            ws_ = [len(c_) * 19 + 34 for c_, _ in chips]
            gx = 505 - (sum(ws_) + 14 * (len(ws_) - 1)) // 2
            for j, ((c_, red_), w_) in enumerate(zip(chips, ws_)):
                dtc = t - chg_t; pop_ = j in chg and dtc < .45
                bgc = (40, 40, 200) if red_ or (pop_ and dtc < .25) else ((90, 30, 110) if sh.get("mystery") else (24, 22, 30))
                sc_ = X.bounce(dtc, .3) if pop_ else 1.0
                ov_ = img.copy(); pad = int(6 * (sc_ - 1) * 4)
                cv2.rectangle(ov_, (gx - pad, 326 - pad), (gx + w_ + pad, 372 + pad), bgc, -1)
                img = cv2.addWeighted(ov_, .85, img, .15, 0)
                text(img, c_, gx + w_ // 2, 322 - pad, int(30 * sc_), col=(255, 255, 255) if red_ or pop_ else (90, 230, 255), track=2, glow=0)
                if "%" in c_:  # progress meter: a bar fills along the chip's bottom edge
                    try: pc_ = clamp(float("".join(ch for ch in c_.split("%")[0][-3:] if ch.isdigit())) / 100)
                    except ValueError: pc_ = 0
                    cv2.rectangle(img, (gx + 6, 364), (gx + w_ - 6, 370), (60, 60, 70), -1)
                    cv2.rectangle(img, (gx + 6, 364), (gx + 6 + int((w_ - 12) * pc_), 370), (80, 220, 120), -1)
                gx += w_ + 14
        # callout pop-up above the speaker (line option {"callout": "LIED!"}, add "good": true for a green one)
        if cur and len(cur[2]) > 2 and isinstance(cur[2][2], dict) and cur[2][2].get("callout") and cur[2][0] in cast and not (x["card"] and x["card"][0] <= t):
            o_ = cur[2][2]; dtc = t - cur[0] - .15
            if dtc > 0:
                Mm = getattr(s, "_M", None); wx = cast[cur[2][0]]["x"]
                sx_ = int(clamp(Mm[0, 0] * wx + Mm[0, 2], 250, 830)) if Mm is not None else 505
                good_ = o_.get("good"); ct = str(o_["callout"]).upper()[:14]
                sc_ = X.bounce(dtc, .25); fs_ = int((58 if len(ct) <= 9 else 46) * sc_); cw_ = int(len(ct) * fs_ * .74 + 56)
                cy_ = 560
                ov_ = img.copy()
                cv2.rectangle(ov_, (sx_ - cw_ // 2, cy_), (sx_ + cw_ // 2, cy_ + int(84 * sc_)), (60, 160, 40) if good_ else (36, 36, 220), -1)
                img = cv2.addWeighted(ov_, .95, img, .05, 0)
                cv2.rectangle(img, (sx_ - cw_ // 2, cy_), (sx_ + cw_ // 2, cy_ + int(84 * sc_)), (250, 250, 250), 5)
                text(img, ct, sx_, cy_ + 4, fs_, track=3, glow=0)
        # 2026-12-02 research tools (see DAILY.md): gloss / fact pills, phone notification, fan idea credit, NEW CHARACTER intro
        lnc_ = cur or vo_
        o_ = lnc_[2][2] if lnc_ and len(lnc_[2]) > 2 and isinstance(lnc_[2][2], dict) else {}
        busy_ = (x["card"] and x["card"][0] <= t) or (x["end"] and x["end"][0] <= t) or (s.e.get("hook") and t < 2.2)
        if o_ and not busy_:
            dl_ = t - lnc_[0]; py_ = 396
            if o_.get("gloss"):  # Shona/slang word explained, e.g. "IWE = HEY YOU"
                gt_ = str(o_["gloss"]).upper()[:24]; gw_ = int(len(gt_) * 19 + 44); sc_ = X.bounce(dl_, .22)
                ov_ = img.copy(); cv2.rectangle(ov_, (540 - gw_ // 2, py_), (540 + gw_ // 2, py_ + 54), (235, 246, 250), -1)
                img = cv2.addWeighted(ov_, .95, img, .05, 0); cv2.rectangle(img, (540 - gw_ // 2, py_), (540 + gw_ // 2, py_ + 54), (24, 22, 30), 3)
                text(img, gt_, 540, py_ + 4, int(32 * sc_), col=(24, 22, 30), track=2, glow=0); py_ += 70
            if o_.get("fact"):  # a REAL fact that makes the joke land, e.g. "REAL: THE FALLS ARE 108 M TALL"
                ft_ = str(o_["fact"]).upper(); ft_ = ft_ if ft_.startswith("REAL") else "REAL: " + ft_
                fl_ = textwrap.wrap(ft_, 30)[:2]; fh_ = 50 + 40 * (len(fl_) - 1); fw_ = int(max(len(l_) for l_ in fl_) * 18 + 50)
                ov_ = img.copy(); cv2.rectangle(ov_, (540 - fw_ // 2, py_), (540 + fw_ // 2, py_ + fh_), (40, 110, 30), -1)
                img = cv2.addWeighted(ov_, .9 * ease(dl_ / .2), img, 1 - .9 * ease(dl_ / .2), 0)
                text(img, "\n".join(fl_), 540, py_ + 4, 30, alpha=ease(dl_ / .2), track=1, glow=0)
            nf_ = o_.get("notif")
            if nf_:  # phone push notification dropping from the top (texts, DMs, bank alerts, posts)
                nf_ = nf_ if isinstance(nf_, dict) else {"from": "MESSAGE", "text": str(nf_)}
                yv_ = int(-170 + (420 + 170) * X.bounce(dl_, .3) if dl_ < .3 else 420)
                if lnc_[1] - t < .2: yv_ = int(420 - (1 - (lnc_[1] - t) / .2) * 590)
                if yv_ > -160:
                    ov_ = img.copy(); cv2.rectangle(ov_, (70, yv_), (1010, yv_ + 150), (248, 246, 244), -1)
                    for cx_ in (70, 1010):
                        for cy_ in (yv_, yv_ + 150): cv2.circle(ov_, (cx_, cy_), 2, (248, 246, 244), -1)
                    img = cv2.addWeighted(ov_, .97, img, .03, 0)
                    cv2.circle(img, (140, yv_ + 75), 38, (90, 200, 70), -1, cv2.LINE_AA)
                if yv_ > 24:  # text only once the banner is on screen (text() can't draw above the frame)
                    text(img, str(nf_.get("from", "M")).upper()[:1], 140, yv_ + 46, 46, glow=0)
                    text(img, str(nf_.get("from", "MESSAGE")).upper()[:22] + "  ·  NOW", 560, yv_ + 18, 30, col=(90, 90, 100), track=1, glow=0)
                    text(img, "\n".join(textwrap.wrap('"%s"' % str(nf_.get("text", "")).upper(), 28)[:2]), 560, yv_ + 62, 36, col=(24, 22, 30), glow=0)
            cr_ = o_.get("credit")
            if cr_ and dl_ > .1:  # fan idea credit (only real commenters): "IDEA BY @USER"
                cr_ = cr_ if isinstance(cr_, dict) else {"user": str(cr_)}
                ct_ = ("%s BY @%s" % (str(cr_.get("what", "IDEA")).upper()[:14], str(cr_["user"]).lstrip("@").upper()[:20]))
                cw_ = int(len(ct_) * 19 + 110); yb_ = 1448 + int(70 * (1 - min(1, (dl_ - .1) / .25)) ** 2)
                ov_ = img.copy(); cv2.rectangle(ov_, (540 - cw_ // 2, yb_), (540 + cw_ // 2, yb_ + 62), (24, 22, 30), -1)
                img = cv2.addWeighted(ov_, .88, img, .12, 0)
                cv2.circle(img, (540 - cw_ // 2 + 38, yb_ + 27), 15, (60, 220, 255), -1, cv2.LINE_AA)
                cv2.rectangle(img, (540 - cw_ // 2 + 32, yb_ + 40), (540 - cw_ // 2 + 44, yb_ + 50), (200, 200, 200), -1)
                text(img, ct_, 540 + 25, yb_ + 8, 32, col=(140, 255, 170), track=2, glow=0)
        for ti_, who_, sub_ in s.intros:
            if ti_ <= t < ti_ + 2.0 and who_ in cast and not busy_:
                di_ = t - ti_; ki_ = ease(di_ / .2) * (1 - ease((di_ - 1.75) / .25))
                ov_ = img.copy(); cv2.rectangle(ov_, (300, 400), (780, 462), (40, 190, 250), -1)
                img = cv2.addWeighted(ov_, .95 * ki_, img, 1 - .95 * ki_, 0)
                text(img, "NEW CHARACTER", 540, 404, 40, col=(20, 20, 24), alpha=ki_, track=4, glow=0)
                nm_ = str(CAST.get(who_, {}).get("name", who_)).upper(); xo_ = int(-500 * (1 - ease(di_ / .25)))
                nw_ = int(len(nm_) * 34 + 60); sw_ = int(len(sub_) * 17 + 50)
                ov_ = img.copy(); cv2.rectangle(ov_, (540 - nw_ // 2 + xo_, 476), (540 + nw_ // 2 + xo_, 556), (40, 190, 250), -1)
                cv2.rectangle(ov_, (540 - sw_ // 2 + xo_, 556), (540 + sw_ // 2 + xo_, 608), (24, 22, 30), -1)
                img = cv2.addWeighted(ov_, .95 * ki_, img, 1 - .95 * ki_, 0)
                text(img, nm_, 540 + xo_, 480, 60, col=(20, 20, 24), alpha=ki_, track=3, glow=0)
                text(img, sub_.lower()[:40], 540 + xo_, 562, 32, alpha=ki_, track=1, glow=0)
        q_end_ = -9.0
        for tn_, who_, te_ in s.nametags:  # name + role tag on a character's first line: "CLYDE · HIS BEST FRIEND"
            t0_ = max(tn_, 2.25 if s.e.get("hook") else 0, q_end_)
            if t0_ > te_ - .3: continue  # 2026-12-27: a tag pushed past its speaker's line (by the hook) would label the next speaker; skip it
            q_end_ = t0_ + 1.5  # queued, never two at once
            if t0_ <= t < t0_ + 1.5 and who_ in cast and not busy_:
                kt_ = ease((t - t0_) / .15) * (1 - ease((t - t0_ - 1.3) / .2))
                nm_ = str(CAST.get(who_, {}).get("name", who_)).upper(); rl_ = str(CAST.get(who_, {}).get("tag", "")).upper()
                tt_ = nm_ + ("  ·  " + rl_ if rl_ else ""); tw_ = int(len(tt_) * 17 + 50)
                ov_ = img.copy(); cv2.rectangle(ov_, (540 - tw_ // 2, 1226), (540 + tw_ // 2, 1272), (24, 22, 30), -1)
                img = cv2.addWeighted(ov_, .85 * kt_, img, 1 - .85 * kt_, 0)
                text(img, tt_, 540, 1229, 30, col=(60, 225, 255), alpha=kt_, track=1, glow=0)
        # WHAT IF shot (2026-12-01): the losing vote option played out, framed like a phone screen with a banner
        if sh.get("whatif") and not (x["end"] and x["end"][0] <= t) and not (s.e.get("hook") and t < 2.2):
            g_ = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR); img = cv2.addWeighted(img, .6, g_, .4, 0)
            cv2.rectangle(img, (34, 200), (W - 34, H - 260), (245, 245, 245), 14, cv2.LINE_AA)
            ov_ = img.copy(); cv2.rectangle(ov_, (330, 404), (750, 478), (40, 200, 255), -1); img = cv2.addWeighted(ov_, .95, img, .05, 0)
            text(img, "WHAT IF...", 540, 404, 56, col=(20, 20, 24), track=4, glow=0)
        # mystery shot: purple light and a glitch flicker on the whole frame
        if sh.get("mystery") and not (x["end"] and x["end"][0] <= t):
            ov_ = np.full_like(img, (150, 40, 120)); img = cv2.addWeighted(img, .82, ov_, .18, 0)
            if int(t * FPS) % 17 in (0, 1): img = X.glitch(img, .5, int(t * FPS))
        if cur or vo_:
            if STYLE == "illus":
                s.words(img, cur or vo_, t)
                if cur and s.has_tr(cur, t) and not (s.e.get("hook") and t < 2.2): s.subline(img, cur, t)
            else: s.bubble(img, cur, t, cast, A)
        if STYLE == "anime" and cur and cast.get(spk, {}).get("mood") == "shock" and t - cur[0] < .7:
            img = speed_lines(img, t, .8)
        if x["card"] and x["card"][0] <= t < x["card"][1]:
            k = window(t, x["card"][0], x["card"][1], .1, .15)
            img = (img * (1 - .5 * k)).astype(np.uint8)
            if STYLE == "anime":
                img = speed_lines(img, t, 1.3, 7)
                fl = 1 - clamp((t - x["card"][0]) / .12)
                if fl > 0: img = cv2.addWeighted(img, 1 - .7 * fl, np.full_like(img, 255), .7 * fl, 0)
            text(img, sh["card"], 505, 640, 104, col=A, alpha=k)
        if x["end"] and x["end"][0] <= t:
            k = ease((t - x["end"][0]) / .2)
            img = (img * (1 - .6 * k)).astype(np.uint8)
            # 2026-11-30: DAY N/80 badge and handle removed from the end card (the status bar carries the countdown)
            ef_ = 96 if len(sh["end"]) <= 13 else max(58, int(96 * 13 / len(sh["end"])))  # long questions shrink to fit the width
            text(img, sh["end"], 505, 540 + (96 - ef_) // 2, ef_, alpha=k, n=typed(sh["end"], t, x["end"][0] + .05, 30))
            tf_ = s.e.get("tagfriend")  # 2026-12-29: tag-a-friend line above the end question (@mimovisuals' 22M-view 'tag your bro' pattern)
            if tf_ and t > x["end"][0] + .6:
                kt_ = ease((t - x["end"][0] - .6) / .25)
                tf_ = str(tf_).upper()[:30]; fs_ = 52 if len(tf_) <= 22 else 42
                ov_ = img.copy(); cv2.rectangle(ov_, (100, 362), (980, 462), (248, 246, 244), -1)
                img = cv2.addWeighted(ov_, .95 * kt_, img, 1 - .95 * kt_, 0)
                text(img, tf_, 535, 398 - fs_ // 2, fs_, col=(30, 28, 36), alpha=kt_, track=2, glow=0)
            vote = s.e.get("vote")
            if vote and t > x["end"][0] + 1.0:  # viewer vote shown on screen (TikTok polls can't be made via API)
                kv = ease((t - x["end"][0] - 1.0) / .2); nv = len(vote[:3])
                py0 = 800 + int(260 * (1 - X.bounce(t - x["end"][0] - 1.0, .35))); ph = 70 + nv * 108 + 80
                ov_ = img.copy(); cv2.rectangle(ov_, (90, py0), (990, py0 + ph), (22, 20, 28), -1)
                img = cv2.addWeighted(ov_, .88 * kv, img, 1 - .88 * kv, 0)
                cv2.rectangle(img, (90, py0), (990, py0 + ph), tuple(int(c_ * kv) for c_ in A), 5)
                for i, o in enumerate(vote[:3]):
                    text(img, "%s  %s" % ("ABC"[i], o.upper()), 540, py0 + 40 + i * 108, 66, alpha=ease((t - x["end"][0] - 1.1 - .15 * i) / .2), track=2, glow=.2)
                lets = ", ".join("ABC"[:nv][:-1]) + " OR " + "ABC"[nv - 1]
                text(img, "TOP COMMENT PICKS: " + lets, 540, py0 + 50 + nv * 108, 44, col=A, alpha=ease((t - x["end"][0] - 1.5) / .2), track=3, glow=.2)
                bl_ = s.e.get("blank")  # 2026-12-02: fill-in-the-blank comment bar, e.g. "MTORIRO SHOULD ___"
                if bl_ and t > x["end"][0] + 1.6:
                    kb_ = ease((t - x["end"][0] - 1.6) / .2); by_ = py0 + ph + 34
                    ov_ = img.copy(); cv2.rectangle(ov_, (110, by_), (970, by_ + 96), (248, 246, 244), -1)
                    img = cv2.addWeighted(ov_, .96 * kb_, img, 1 - .96 * kb_, 0)
                    cv2.circle(img, (172, by_ + 48), 24, tuple(int(c_ * kb_) for c_ in (90, 200, 70)), -1, cv2.LINE_AA)
                    text(img, str(bl_).upper()[:26], 565, by_ + 22, 44, col=(60, 60, 70), alpha=kb_, track=1, glow=0)

        if sh.get("promo"):
            k = ease(st / .2)
            img = (img * (1 - .84 * k)).astype(np.uint8)
            text(img, "NEED A VIDEO\nLIKE THIS FOR\nYOUR BUSINESS?", 505, 420, 84, alpha=k)
            text(img, "ANIMATED ADS AND EXPLAINERS", 505, 800, 38, col=A, alpha=k, track=2, glow=.25)
            text(img, "WITH CHARACTER VOICES", 505, 860, 38, col=A, alpha=k, track=2, glow=.25)
            text(img, "MESSAGE " + S["handle"], 505, 985, 52, alpha=k, track=3)
        if STYLE != "illus": text(img, "@exoticcenzo", 505, 1385, 38, alpha=.62, track=3, glow=.2)
        so = s.e.get("shoutout")
        if so and sh.get("outro"):  # COMMENT OF THE DAY: a real viewer comment on screen during the outro (seen fans comment more)
            k = ease(st / .25)
            ov_ = img.copy(); cv2.rectangle(ov_, (110, 330), (970, 560), (24, 20, 30), -1)
            img = cv2.addWeighted(ov_, .78 * k, img, 1 - .78 * k, 0)
            text(img, "COMMENT OF THE DAY", 540, 346, 36, col=(50, 190, 255), alpha=k, track=4, glow=.2)
            body = "\n".join(textwrap.wrap('"%s"' % so["text"].upper(), 26)[:2])
            text(img, body, 540, 400, 46, alpha=k, track=1, glow=.2)
            text(img, "@" + so["user"].lstrip("@").upper()[:24], 540, 505 if "\n" in body else 465, 34, col=(140, 255, 170), alpha=k, track=3, glow=.2)
        if getattr(s, "fx", False):
            img = X.transition(img, t, s.cuts)
        else:
            dd = min(abs(t - b["a"]) for b in s.tl[1:]) if len(s.tl) > 1 else 9
            if dd < .07: img = (img * (dd / .07)).astype(np.uint8)
        if STYLE == "illus" and not getattr(s, "_inner", False):
            img = s.rewatch_layer(img, t)
            if getattr(s, "fx", False) and LOOK != "flat": img = X.grain(img, t)
        return img

    def rewatch_layer(s, img, t):
        """Rewatch bait. (1) Planted punchline: 2-frame ghost flashes of the cliffhanger card early in the video,
        so a second watch reveals it was coming. (2) Secret frame: one frame at a fixed spot (frame 150 = 5.0 s)
        with a hidden message, for pause-hunters. Both are invisible at normal speed."""
        endx = None  # 2026-11-30: ghost flashes removed; on a phone they looked like a second video bleeding through
        if endx is not None:
            for ft in (3.2, 10.4):
                if ft <= t < ft + 2 / FPS and t < endx["end"][0] - 1:
                    s._inner = True
                    try: ghost = s.frame(endx["end"][0] + 1.4)
                    finally: s._inner = False
                    img = cv2.addWeighted(img, .88, ghost, .12, 0)
        if 5.0 <= t < 5.0 + 1 / FPS:
            msg = s.e.get("secret") or f"YOU FOUND THE\nSECRET FRAME\nCOMMENT 'PAGE {s.n + 1}'"
            ov = img.copy(); cv2.rectangle(ov, (120, 760), (960, 1120), (20, 18, 24), -1)
            img = cv2.addWeighted(ov, .82, img, .18, 0)
            text(img, msg, 505, 800, 64, col=(90, 230, 255), track=2, glow=.3)
        return img

    def subline(s, img, cur, t):
        """Abroad: the local-language line as a small subtitle on a dark pill, above the speaker's head."""
        ln = cur[2]; tr = ln[2]["tr"]; sh_ = s.shot_at(t)["sh"]; lang = sh_.get("lang") or SET_LANG.get(sh_["set"])
        m_ = tr_mask(tr, lang, size=34, maxw=820)
        mh, mw = m_.shape; x0 = int(505 - mw / 2); y0 = int(700 - mh / 2)
        k = clamp((t - cur[0]) / .15)
        if x0 < 0 or y0 < 0: return
        roi = img[y0 - 10:y0 + mh + 10, x0 - 22:x0 + mw + 22].astype(np.float32)
        img[y0 - 10:y0 + mh + 10, x0 - 22:x0 + mw + 22] = (roi * (1 - .55 * k)).astype(np.uint8)
        al = m_[..., None] * k; roi = img[y0:y0 + mh, x0:x0 + mw].astype(np.float32)
        img[y0:y0 + mh, x0:x0 + mw] = (roi * (1 - al) + 240 * al).astype(np.uint8)

    def has_tr(s, cur, t):
        ln = cur[2]; tr = (ln[2] if len(ln) > 2 else {}).get("tr")
        sh_ = s.shot_at(t)["sh"]; lang = sh_.get("lang") or SET_LANG.get(sh_["set"])
        return bool(tr and lang and font_ok(lang))

    WORD_COLS = [(255, 255, 255), (90, 230, 255), (255, 235, 120), (190, 160, 255), (140, 255, 170)]
    def words(s, img, cur, t):
        """Trending 2-3 word caption chunks; the word being spoken is coloured and pops."""
        a, b, ln = cur
        beat = len(ln) > 2 and isinstance(ln[2], dict) and ln[2].get("beat")
        txt = ln[1].replace("(", "").replace(")", "").strip() if beat else ln[1]  # silent action lines: no brackets on screen
        ws = txt.split(); au = s.info.get(a, (b - a - .16, None))[0]
        wt = [len(w_) + 2 for w_ in ws]; tot = sum(wt); acc = .08; k = 0
        for k, w_ in enumerate(wt):
            acc += au * w_ / tot
            if t - a < acc: break
        p = clamp((t - a - (acc - au * wt[k] / tot)) / .09)
        # each speaker keeps one caption colour (their accent, lifted for readability)
        acc_ = CAST.get(ln[0], {}).get("accent")
        if acc_ is not None:
            col = tuple(int(v * .55 + 255 * .45) for v in px(acc_))
        else:
            col = s.WORD_COLS[(hash_str(ln[1]) + s.n) % len(s.WORD_COLS)]
        if max(col) - min(col) < 25: col = s.WORD_COLS[1]
        if beat: col = (235, 235, 235)  # action captions are neutral white, not a speaker's colour
        # group words into chunks of up to 3 words / 16 characters
        chunks, cu = [], []
        for i_, w_ in enumerate(ws):
            if cu and (len(cu) == 3 or len(" ".join(ws[j] for j in cu + [i_])) > 16): chunks.append(cu); cu = []
            cu.append(i_)
        if cu: chunks.append(cu)
        ch = next(c_ for c_ in chunks if k in c_)
        fxon = getattr(s, "fx", False)
        if fxon:
            # chunk bounces in when it first appears; keywords/numbers are bigger and flash yellow when spoken
            st_ = .08 + au * sum(wt[:ch[0]]) / tot
            sc_ = X.bounce(t - a - st_); yb_ = int(30 * (1 - min(1, (t - a - st_) / .2)) ** 2) if t - a - st_ < .2 else 0
            if a < .01 and ch[0] == 0: sc_, yb_ = 1.0, 0  # frame 1 is the thumbnail: no half-bounced caption
        from PIL import ImageFont
        size = 92; fsz = int(size * 1.12) if F.PROP else size
        font = ImageFont.truetype(F.FONT, fsz); sp = font.getlength(" ") + 22
        pop = 22 * (1 - out(p))
        if fxon:
            def wsz(i_):
                z_ = size * (1.16 if X.is_key(ws[i_]) else 1) + (pop if i_ == k else 0)
                return int(round(z_ * sc_ / 4) * 4)
            wl = [(font.getlength(ws[i_].upper()) + 3 * len(ws[i_])) * wsz(i_) / size for i_ in ch]
            tw_ = sum(wl) + sp * sc_ * (len(ch) - 1)
            if tw_ > 960:  # keep long chunks on screen
                f_ = 960 / tw_; wl = [w_ * f_ for w_ in wl]; tw_ = 960
            else: f_ = 1
            x = 505 - tw_ / 2
            for i_, w_ in zip(ch, wl):
                on = i_ == k; key = X.is_key(ws[i_])
                c_ = ((90, 235, 255) if key else col) if on else (255, 255, 255)
                text(img, ws[i_].upper(), x + w_ / 2, 1300 + yb_, int(wsz(i_) * f_ / 2) * 2, col=c_)
                x += w_ + sp * sc_ * f_
            return
        wl = [(font.getlength(ws[i_].upper()) + 3 * len(ws[i_])) * ((size + pop) / size if i_ == k else 1) for i_ in ch]
        x = 505 - (sum(wl) + sp * (len(ch) - 1)) / 2
        for i_, w_ in zip(ch, wl):
            on = i_ == k
            text(img, ws[i_].upper(), x + w_ / 2, 1300, int(size + (pop if on else 0)), col=col if on else (255, 255, 255))
            x += w_ + sp

    def bubble(s, img, cur, t, cast, A):
        a, b, ln = cur
        who, tx = ln[0], ln[1]
        c = cast[who]; L = CAST[who]
        opts = ln[2] if len(ln) > 2 else {}
        tr = opts.get("tr"); shot_set = s.shot_at(t)["sh"]["set"]
        lang = s.shot_at(t)["sh"].get("lang") or SET_LANG.get(shot_set)
        if tr and not (lang and font_ok(lang)): tr = None
        # English is the main line (global audience); the local-language translation sits smaller underneath
        fs = 44 if tr else 50; cw = 27 if tr else 30.5
        lines = textwrap.wrap(tx, 22 if tr else 17)
        n = len(lines); lh = int(fs * 1.2)
        trm = tr_mask(tr, lang) if tr else None
        if trm is not None:
            trm = cv2.resize(trm, (max(1, int(trm.shape[1] * .62)), max(1, int(trm.shape[0] * .62))), interpolation=cv2.INTER_AREA)
        trh = (trm.shape[0] + 12) if tr else 0
        wd = max(int(max(len(l) for l in lines) * cw), trm.shape[1] if tr else 0) + 96; ht = lh * n + 92 + trh
        seated = c["pose"] != "stand" and c["pose"] != "walk"
        hy = FLOOR - (360 if seated else 412) * Z * glowup(who, CAST[who]).get("scale", 1) - 88
        hy = FLOOR - (FLOOR - hy) * getattr(s, "_z", 1)
        cx = clamp(c["x"], wd / 2 + 56, 930 - wd / 2)
        bot = min(hy, 980); y0 = int(bot - ht); x0 = int(cx - wd / 2)
        below = bool(s.e.get("hook")) and t < 2.2  # hook is on screen: put the bubble under the feet, not over the hook
        if below: y0 = int(1250 - ht)  # under the characters, clear of the hook and TikTok UI
        else: y0 = max(y0, 372)  # never cover the series tag or title
        y0 = int(min(y0, 1250 - ht))  # keep clear of TikTok's caption/button zone
        p = out((t - a) / .12)
        ov = img.copy()
        col = BUBBLE_COLORS[(hash_str(tx) + s.n) % len(BUBBLE_COLORS)]
        cv2.rectangle(ov, (x0 + 26, y0), (x0 + wd - 26, y0 + ht), col, -1, cv2.LINE_AA)
        cv2.rectangle(ov, (x0, y0 + 26), (x0 + wd, y0 + ht - 26), col, -1, cv2.LINE_AA)
        for q in ((x0 + 26, y0 + 26), (x0 + wd - 26, y0 + 26), (x0 + 26, y0 + ht - 26), (x0 + wd - 26, y0 + ht - 26)):
            cv2.circle(ov, q, 26, col, -1, cv2.LINE_AA)
        tipx = int(clamp(c["x"] + (24 if c["face"] == "r" else -24), x0 + 40, x0 + wd - 40))
        tri = np.array([(tipx - 26, y0 + ht - 3), (tipx + 26, y0 + ht - 3), (tipx, int(min(hy + 46, y0 + ht + 62)))], np.int32)
        if not below: cv2.fillConvexPoly(ov, tri, col, cv2.LINE_AA)
        name = L["name"]; nw = int(len(name) * 21 + 34)
        nx = x0 + 22
        cv2.rectangle(ov, (nx, y0 - 26), (nx + nw, y0 + 30), px(L["accent"]), -1, cv2.LINE_AA)
        img[:] = cv2.addWeighted(ov, p, img, 1 - p, 0)
        if p < .5: return
        text(img, name, nx + nw / 2, y0 - 22, 30, col=(20, 20, 24), glow=0, track=2)
        if tr:
            text(img, "\n".join(lines), cx, y0 + 40, fs, col=(24, 22, 28), track=0, glow=0)
            mh, mw = trm.shape; px0 = int(cx - mw / 2); py0 = int(y0 + 40 + lh * n + 6)
            al = trm[..., None]; roi = img[py0:py0 + mh, px0:px0 + mw].astype(np.float32)
            img[py0:py0 + mh, px0:px0 + mw] = (roi * (1 - al) + np.array((95, 95, 105), np.float32) * al).astype(np.uint8)
            return
        chars = "".join(lines); typed_n = (t - a - .08) / max(.3, s.info[a][0]) * len(chars) * 1.15
        text(img, "\n".join(lines), cx, y0 + 42, fs, col=(24, 22, 28), n=clamp(typed_n, 0, len(chars)), track=0, glow=0)

    def audio(s, path):
        sr = 44100; N = int(s.D * sr); t = np.arange(N) / sr
        rng = np.random.default_rng(s.n)
        m = np.zeros(N, np.float32); fx = np.zeros(N, np.float32)
        def add(b, a, x, g=1):
            i = int(a * sr); j = min(N, i + len(x))
            if 0 <= i < N: b[i:j] += x[:j - i] * g
        def kick(d=.3):
            q = np.arange(int(d * sr)) / sr
            return np.sin(2 * np.pi * (46 * q + 7 * (1 - np.exp(-q * 34)))) * np.exp(-q * 13)
        m += trap_bed(N, sr, s.n)
        if STYLE in ("anime", "illus"):
            def env(d, k): q = np.arange(int(d * sr)) / sr; return q, np.exp(-q * k)
            def whoosh():
                q, _ = env(.32, 1); nz = rng.normal(0, 1, len(q)).astype(np.float32)
                sh = np.sin(np.pi * q / q[-1]) ** 2; f = np.cumsum(nz) ; f = nz - np.convolve(nz, np.ones(int(30 - 25 * 0.5)) / 18, "same")
                return (f * sh * .6).astype(np.float32)
            def pop():
                q, e_ = env(.09, 45); return (np.sin(2 * np.pi * (500 * q + 4000 * q * q)) * e_).astype(np.float32)
            def boing():
                q, e_ = env(.5, 6); f = 180 * (1 + .35 * np.sin(2 * np.pi * 11 * q) * np.exp(-q * 4)) * (1 - q * .6)
                return (np.sin(2 * np.pi * np.cumsum(f) / sr) * e_).astype(np.float32)
            def ding():
                q, e_ = env(1.2, 3.5)
                return ((np.sin(2 * np.pi * 1320 * q) + .5 * np.sin(2 * np.pi * 1980 * q) + .3 * np.sin(2 * np.pi * 2640 * q)) * e_ * .5).astype(np.float32)
            def bonk():
                q, e_ = env(.18, 30); return (np.sin(2 * np.pi * (220 * q - 300 * q * q)) * e_ + rng.normal(0, .3, len(q)) * np.exp(-q * 90)).astype(np.float32)
            add(fx, .02, ding(), .8); add(fx, .0, whoosh(), 1.0)  # series sting on frame 1
            fxon = getattr(s, "fx", False); kinds = dict(s.cuts) if fxon else {}; nshock = 0
            for k_, x in enumerate(s.tl):
                if k_:
                    if fxon and kinds.get(x["a"]) == "glitch": add(fx, x["a"] - .1, X.zap(rng), .9)
                    else: add(fx, x["a"] - .12, whoosh(), 1.1)
                if fxon and x["sh"].get("prop") == "phone": add(fx, x["a"] + .1, X.notify(), .8)
                for a_, b_, ln in x["lines"]:
                    add(fx, a_ + .02, pop(), .35)
                    md = ln[2].get("mood") if len(ln) > 2 else None
                    md = md or next((c_["mood"] for c_ in x["sh"]["cast"] if c_["who"] == ln[0]), None)
                    if md == "shock":
                        if fxon and nshock % 2: add(fx, a_ + .03, X.scratch(rng), .7)
                        else: add(fx, a_ + .05, boing(), .55)
                        nshock += 1
                    if md == "angry": add(fx, a_ + .05, bonk(), .7)
                    if fxon and md == "happy": add(fx, a_ + .03, X.boom(), .45)
                if x["card"]:
                    add(fx, x["card"][0] + .02, ding(), .9)
                    if fxon: add(fx, x["card"][0], X.boom(), .8)
                if x["end"]:
                    add(fx, x["end"][0], whoosh(), 1.2)
                    if fxon:
                        add(fx, x["end"][0] - 1.0, X.riser(1.0, rng), .55)
                        for j_ in range(len(x["sh"]["end"])):  # typewriter clicks while the question types on
                            if x["sh"]["end"][j_] != " ": add(fx, x["end"][0] + .05 + j_ / 30, X.click(rng), .5)
        # 2026-11-30 edit layer sounds: music cut + BRAAM on twists and the cliffhanger, UI ticks, callout buzz/chime,
        # tape rewind, follow-button tap
        mg = np.ones(N, np.float32); mutes = []
        if STYLE == "illus":
            for i_e, (te, _) in enumerate(s.stat_ev):
                if i_e: add(fx, te + .02, X.tick(), 1.0); add(fx, te + .09, X.tick(), .7)
            for x in s.tl:
                if x.get("rw"): add(fx, x["rw"][0], X.tape(x["rw"][1] - x["rw"][0], rng), 1.0)
                for a_, b_, ln in x["lines"]:
                    o_ = ln[2] if len(ln) > 2 and isinstance(ln[2], dict) else {}
                    if o_.get("callout"): add(fx, a_ + .15, X.chime() if o_.get("good") else X.buzz(), .9)
                    if o_.get("notif"): add(fx, a_ + .05, X.notify(), 1.0)
                    if o_.get("credit"): add(fx, a_ + .1, X.chime(), .5)
                    if o_.get("gloss") or o_.get("fact"): add(fx, a_ + .02, X.tick(), .8)
                if x.get("tc"): add(fx, x["tc"][0], X.boom(), 1.0); add(fx, x["tc"][0] + .05, X.chime(), .4)
                if x["sh"].get("mystery"): add(fx, x["a"], X.braam(), 1.3); mutes.append((x["a"], x["b"]))
                if getattr(s, "cine", False):
                    if x["end"]: add(fx, x["end"][0], X.braam(), 1.4); mutes.append((x["end"][0], x["end"][1]))
            for i_, _, _ in s.intros: add(fx, i_ + .05, X.chime(), .7)
            for a_, b_ in s.blackouts: add(fx, a_, X.slam(rng), 1.5); mutes.append((a_, b_ + .15))
            for a_, b_ in s.hushes: mutes.append((a_, b_ + .25))  # music drops out for the beat of silence
            for a_, b_, _ in s.stamps: add(fx, a_, X.slam(rng), 1.1)
            for x in s.tl:
                if x["sh"].get("insert") in ("grip", "fistbump"): add(fx, x["a"] + .5, X.boom(), 1.2)
            for a_ in s.thuds: add(fx, a_, X.slam(rng), 1.6); mutes.append((max(0, a_ - .6), a_ + 1.0))
            for a_, b_, _ in s.floods:
                for i_ in range(int(min(36, (b_ - a_) * 16))): add(fx, a_ + i_ / 16, X.tick(), .45)
            for x in s.tl:
                if x.get("sk"):
                    add(fx, x["sk"][0], X.tape(x["sk"][1] - x["sk"][0], rng), .6)
                    for i_ in range(9): add(fx, x["sk"][0] + i_ * .16, X.tick(), .6)
                if x.get("mo"):
                    for i_ in range(len(x["sh"]["moral"][:2])): add(fx, x["mo"][0] + .15 + 1.1 * i_, X.boom(), .9)
            for d_ in s.drops:
                xx = s.shot_at(d_); add(fx, d_, X.braam(), 1.4); mutes.append((d_, min(xx["b"], d_ + 3.0)))
            for a_, b_ in mutes:
                i, j = int(a_ * sr), int(b_ * sr); f_ = int(.03 * sr)
                mg[i:j] = 0
                mg[max(0, i - f_):i] = np.minimum(mg[max(0, i - f_):i], np.linspace(1, 0, i - max(0, i - f_)))
                if j < N: mg[j:j + int(.4 * sr)] = np.minimum(mg[j:j + int(.4 * sr)], np.linspace(0, 1, len(mg[j:j + int(.4 * sr)])))
        m = m * mg
        for x in s.tl:
            if x["card"]: add(fx, x["card"][0], kick(.9), 1)
            if x["end"]: add(fx, x["end"][0], kick(1.0), 1)
            add(fx, x["a"], kick(.4), .4)
        sp = np.zeros(N, np.float32)
        for a, y in s.sp: add(sp, a, y)
        # duck the music ~8 dB while anyone speaks (fast attack, ~300 ms release)
        hop = 441; env_ = np.abs(sp[:N // hop * hop]).reshape(-1, hop).max(1)
        g = np.empty_like(env_); lv = 0.0
        for i_ in range(len(env_)):
            tgt = 1.0 if (env_[max(0, i_ - 30):i_ + 1] > .02).any() else 0.0
            lv = tgt if tgt > lv else lv + (tgt - lv) * .07
            g[i_] = lv
        duck = np.ones(N, np.float32); duck[:len(g) * hop] = np.repeat(1 - .6 * g, hop)
        z = m * .15 * duck + fx * .16 + sp; z *= np.minimum(1, (s.D - t) / .3)
        z = np.tanh(z * 1.05) / np.tanh(1.05) * .94
        pcm = (np.stack([z, z], 1) * 32767).astype(np.int16)
        with wave.open(path, "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())

from film import window, typed
import voices as V
import fx as X
import cine as C

def render(ep):
    s = Show(ep); b = f"{OUT}/ep{ep:03d}"
    v, a, tmp, fin = b + ".v.mp4", b + ".wav", b + ".tmp.mp4", b + ".mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21" if s.fx else "18", "-maxrate", "8M" if s.fx else "40M", "-bufsize", "16M" if s.fx else "80M", "-pix_fmt", "yuv420p", v], stdin=subprocess.PIPE)
    for f in range(int(s.D * FPS)):
        p.stdin.write(s.frame(f / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0
    s.audio(a)
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", v, "-i", a, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", tmp])
    os.replace(tmp, fin); os.remove(v); os.remove(a); print(fin, round(s.D, 1), "s", flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "still":
        s = Show(int(sys.argv[2]))
        for ts in sys.argv[3:]:
            cv2.imwrite(f"{OUT}/v{sys.argv[2]}_{ts}.jpg", s.frame(float(ts)), [cv2.IMWRITE_JPEG_QUALITY, 90])
    elif sys.argv[1] == "duration":
        print(Show(int(sys.argv[2])).D)
    else:
        render(int(sys.argv[2]))
