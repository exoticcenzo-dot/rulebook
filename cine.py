"""Cinematic 2.5D layer for THE RULE BOOK (2026-11-30). Free, code-only, no credits.
The frame is split into a background layer (set, signs, crowd) and a character layer (leads, props,
foreground), so the camera can treat them like a real multiplane rig:
  - parallax: the background zooms/pans ~55% as much as the characters, so every push-in reads as depth
  - depth of field: the background softens in close-ups (lighter in wide shots)
  - rim light: a warm edge light on the leads lifts them off the set; soft contact shadows ground them
  - dutch tilt: a short 2.5-degree camera roll on shock/angry lines
  - atmosphere per set: mist at the Falls, dust in streets and markets, light shafts indoors
Switched on from series.json "cine_from" (episode number) or RB_CINE=1."""
import math
import numpy as np, cv2
from film import W, H, FPS, clamp

MIST = ("falls", "vicfalls")
DUST = ("harare", "bulawayo", "alley", "station", "bulawayo_station", "dubai", "auction", "tokyo", "paris", "villa")
BEAMS = ("train", "home", "hotel", "mansion", "gameroom", "desk", "plane", "ship", "pariscafe", "gym")

_rng = np.random.default_rng(11)
_mist = None
_beams = None
_dust = _rng.random((70, 5)).astype(np.float32)  # x, y, size, speed, phase

def _get_mist():
    global _mist
    if _mist is None:
        n = _rng.normal(0, 1, (H // 6 * 2, W // 6)).astype(np.float32)
        n = cv2.GaussianBlur(n, (0, 0), 9); n = (n - n.min()) / (n.max() - n.min())
        _mist = np.clip(cv2.resize(n, (W, H * 2), interpolation=cv2.INTER_LINEAR), 0, 1) ** 1.6
    return _mist

def _get_beams():
    global _beams
    if _beams is None:
        b = np.zeros((H, W), np.float32)
        for cx, w in ((260, 120), (560, 70), (820, 150)):
            pts = np.array([[cx - w // 2, -50], [cx + w // 2, -50], [cx + w // 2 + 420, H], [cx - w // 2 + 520, H]], np.int32)
            cv2.fillPoly(b, [pts], 1.0)
        b = cv2.GaussianBlur(b, (0, 0), 38)
        b *= np.linspace(1, .15, H, dtype=np.float32)[:, None]  # fade toward the floor
        _beams = b
    return _beams

def contact_shadows(img, cast, FLOOR, Z):
    """Soft ground shadows under each lead (drawn in world space, before the characters)."""
    ov = np.zeros(img.shape[:2], np.float32)
    for c in cast:
        x = int(c["x"]); cv2.ellipse(ov, (x, int(FLOOR + 4)), (int(105 * Z), int(20 * Z)), 0, 0, 360, 1.0, -1)
    if ov.any():
        ov = cv2.GaussianBlur(ov, (0, 0), 9) * .38
        img[:] = (img.astype(np.float32) * (1 - ov[..., None])).astype(np.uint8)

def layer_alpha(comp, bg0):
    """Character layer alpha: whatever the leads/props/foreground changed, holes closed, edges soft."""
    d = cv2.absdiff(comp, bg0).max(axis=2)
    m = (d > 7).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.0)

def tilt_matrix(angle, scale):
    R = cv2.getRotationMatrix2D((W / 2, H * .45), angle, scale)
    return np.vstack([R, [0, 0, 1]]).astype(np.float32)

_LIGHT = {}
def plate_light(bg):
    """Read a painted plate's lighting once: key-light side, key colour (its brightest areas) and ambient colour."""
    k = id(bg)
    if k not in _LIGHT:
        sm = cv2.resize(bg, (108, 192)).astype(np.float32); up = sm[:130]
        lum = up.mean(2); thr = np.percentile(lum, 94)
        ys, xs = np.nonzero(lum >= thr)
        side = 1.0 if xs.mean() >= 54 else -1.0  # +1: key light from the right
        key = up[lum >= thr].mean(0); amb = sm.mean((0, 1))
        _LIGHT[k] = (side, key / max(key.max(), 1), amb / max(amb.mean(), 1), float(lum.mean()) / 255)
    return _LIGHT[k]

def compose(comp, bg0, M, set_name, t, close, wide, tilt=0.0, travel=0.0, flat=False, plate=None, realset=None):
    """comp: world frame with everything; bg0: same frame before the leads were drawn; M: the 2x3 camera."""
    al = layer_alpha(comp, bg0)
    z = float(M[0, 0]); zb = 1 + (z - 1) * .55
    sx, sy = W / 2, H * .45
    px, py = (sx - M[0, 2]) / z, (sy - M[1, 2]) / M[1, 1]  # world point at screen centre
    Mb = np.array([[zb, 0, sx - zb * px + travel * zb * .55], [0, zb, sy - zb * py]], np.float32)  # travel: ground moves under walkers
    if not travel:  # keep the background camera inside the picture (no smeared edges)
        zb = max(zb, 1.0); Mb[0, 0] = Mb[1, 1] = zb
        Mb[0, 2] = min(0.0, max(W - zb * W, float(Mb[0, 2]))); Mb[1, 2] = min(0.0, max(H - zb * H, float(Mb[1, 2])))
    if tilt:
        T = tilt_matrix(tilt, 1 + .085 * abs(tilt) / 2.5)
        M = (T @ np.vstack([M, [0, 0, 1]]))[:2]; Mb = (T @ np.vstack([Mb, [0, 0, 1]]))[:2]
    bgw = cv2.warpAffine(bg0, Mb, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT if travel else cv2.BORDER_REPLICATE)
    sig = (1.6 if close else 0) if flat else (5.5 if close else (1.4 if wide else 0))  # flat: only a whisper of depth blur
    if sig: bgw = cv2.GaussianBlur(bgw, (0, 0), sig)
    bgw = atmosphere_back(bgw, set_name, t, flat)
    fgw = cv2.warpAffine(comp, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    a = cv2.warpAffine(al, M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
    # match the leads to the scene's light (cool at night, warm indoors): 18% pull toward the set's average colour
    mc = bgw.reshape(-1, 3).mean(0) + 1; tint = mc / mc.mean()
    if plate is not None:  # painted location: relight the cast to sit inside the painting
        side, keyc, ambc, bright = plate_light(plate)
        a2 = a[..., 0]; ys_, xs_ = np.nonzero(a2 > .5)
        f = fgw.astype(np.float32)
        if len(xs_):
            x0, x1 = xs_.min(), xs_.max() + 1; y0, y1 = ys_.min(), ys_.max() + 1
            gx = np.linspace(-1, 1, W, dtype=np.float32)[None, :] * side   # +1 on the side facing the light
            gy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
            yrel = np.clip((gy * H - y0) / max(1, y1 - y0), 0, 1)
            shade = (1 + .10 * gx) * (1.04 - .2 * yrel)                     # lit side brighter, feet darker
            f = f * shade[..., None]
            f = f * (1 + .30 * (ambc - 1))                                  # ambient colour of the place
            f = f * (.82 + .3 * bright)                                     # overall exposure of the painting
        lw = cv2.GaussianBlur(bgw, (0, 0), 9).astype(np.float32)             # light wrap: the painting glows round the edges
        edge = np.clip(cv2.GaussianBlur(a2, (0, 0), 3) - cv2.erode(a2, np.ones((7, 7), np.uint8)), 0, 1)[..., None]
        f = f * (1 - .2 * edge) + lw * .2 * edge
        fgw = np.clip(f, 0, 255).astype(np.uint8)
        fgw = cv2.GaussianBlur(fgw, (0, 0), .55)                             # match the painting's softness
    elif not flat: fgw = np.clip(fgw.astype(np.float32) * (1 + .18 * (tint - 1)), 0, 255).astype(np.uint8)
    bgf = bgw.astype(np.float32)
    if plate is not None:  # 2026-12-07: soft cast shadow thrown across the ground, away from the painting's light
        ys0 = np.nonzero(a[..., 0].max(1) > .5)[0]
        if len(ys0) and ys0.max() < H - 8:  # feet are in frame
            yf = float(ys0.max()); kx = -.9 * plate_light(plate)[0]
            S_ = np.float32([[1, -kx, kx * yf], [0, -.34, 1.34 * yf]])
            shd = cv2.warpAffine(a[..., 0], S_, (W, H), flags=cv2.INTER_LINEAR)
            shd = cv2.GaussianBlur(shd, (0, 0), 7 * max(1.0, z * .7))
            fade = np.clip(1 - (np.arange(H, dtype=np.float32) - yf) / max(40.0, 260 * z), 0, 1)[:, None]
            shd = (shd * fade)[..., None] * .55
            bgf = bgf * (1 - shd) + bgf * np.array([.42, .38, .45], np.float32) * shd
    out = bgf * (1 - a) + fgw.astype(np.float32) * a
    # rim light: warm edge on the side facing the key light (upper right)
    m = (a[..., 0] > .5).astype(np.float32)
    k = max(4, int(3.2 * z))
    sh = np.zeros_like(m)
    if plate is not None and plate_light(plate)[0] < 0: sh[k:, k:] = m[:-k, :-k]  # key light from the left
    else: sh[k:, :-k] = m[:-k, k:]  # mask moved toward the light
    rim = cv2.GaussianBlur(np.clip(m - sh, 0, 1), (0, 0), 2.2 if plate is not None else 1.4)[..., None] * (.0 if flat else (.85 if plate is not None else .7))
    rimc = (np.clip(plate_light(plate)[1] * 255 * 1.15, 0, 255) if plate is not None else np.array([175, 225, 255], np.float32))
    out = out * (1 - rim) + rimc * rim
    # 3D toon shading: a soft core shadow on the side away from the light, so heads and bodies read as round
    sh2 = np.zeros_like(m); sh2[:-k * 3, k * 3:] = m[k * 3:, :-k * 3]  # mask moved away from the light
    core = cv2.GaussianBlur(np.clip(m - sh2, 0, 1), (0, 0), 4.0 * max(1, z * .8))[..., None] * m[..., None] * (.0 if flat else .32)
    out = out * (1 - core) + out * core * np.array([.55, .45, .5], np.float32)
    if plate is not None:
        # painted location: real cel-shaded volume, per shape. Inside every inked shape, the band next to the
        # outline on the side AWAY from the painting's key light falls into a cool toon shadow; the band next to
        # the outline on the lit side catches the key colour. Read from the cast's own ink lines.
        side = plate_light(plate)[0]; d = max(8, int(16 * z)); hd = d // 2
        lum = out.mean(2); ink = ((lum < 60) & (m > .5)).astype(np.float32)
        def band(dx, dy):  # pixels that have ink within d px in direction (dx, dy)
            acc = np.zeros_like(ink)
            for k_ in range(2, d + 1, 2):
                acc = np.maximum(acc, np.roll(np.roll(ink, -int(dx * k_), 1), -int(dy * k_), 0))
            return acc
        inside = (m > .5) & (ink < .5) & (lum > 70)
        dark = band(-side, .5) * inside       # ink on the far side -> shadow
        litb = band(side, -.6) * inside       # ink on the near (lit) side -> highlight
        dark = cv2.GaussianBlur(dark, (0, 0), 1.2)[..., None]
        shadow = np.array([.60, .56, .70], np.float32) * (plate_light(plate)[2] ** .5)
        out = out * (1 - .5 * dark) + out * shadow * .5 * dark
        hd = d // 2; sx = int(-side * d)
        litb = cv2.GaussianBlur(litb, (0, 0), 1.2)[..., None] * .16
        out = out * (1 - litb) + np.clip(plate_light(plate)[1] * 255 * 1.1, 0, 255) * litb
    # ambient occlusion: darken where the leads meet the ground
    ao = np.zeros_like(m); ao[:-int(12 * z)] = m[int(12 * z):]
    ao = cv2.GaussianBlur(np.clip(ao - m, 0, 1), (0, 0), 6)[..., None] * .25
    out = out * (1 - ao)
    out = np.clip(out, 0, 255).astype(np.uint8)
    if plate is not None:  # one shared film grain over painting and cast so they read as one picture
        g = np.random.default_rng(int(t * 24)).normal(0, 3.2, (H // 2, W // 2)).astype(np.float32)
        out = np.clip(out.astype(np.float32) + cv2.resize(g, (W, H))[..., None], 0, 255).astype(np.uint8)
    if plate is not None and realset in ("falls", "vicfalls"):  # spray drifts in FRONT of the cast too
        ms = _get_mist(); off = int((t * 75 + 400) % H)
        mm = ms[H - off:2 * H - off][..., None] * .14
        out = np.clip(out.astype(np.float32) * (1 - mm) + 245 * mm, 0, 255).astype(np.uint8)
    if plate is not None and not close:  # aerial perspective: a breath of the painting's air over the cast in wide shots
        amb_ = cv2.resize(cv2.resize(bgw, (16, 28)), (W, H)).astype(np.float32)
        out = np.clip(out.astype(np.float32) * .95 + amb_ * .05, 0, 255).astype(np.uint8)
    return out if flat else atmosphere_front(out, set_name, t)

def atmosphere_back(img, set_name, t, flat=False):
    f = img.astype(np.float32)
    if set_name in MIST:
        ms = _get_mist(); off = int((t * 60) % H)
        mm = ms[H - off:2 * H - off][..., None] * (.28 if flat else .42) + (0 if flat else .06)  # drifting spray (+ haze in the painted look)
        f = f * (1 - mm) + 245 * mm
    if set_name == "falls":  # the wall of water actually falls: bright streaks racing down the gorge
        ov = np.zeros(img.shape[:2], np.float32)
        for k in range(150):
            x = 300 + (k * 53.7) % 700; ln = 60 + (k * 37) % 120
            y = 470 + ((t * (900 + (k % 7) * 60) + k * 97) % 720)
            cv2.line(ov, (int(x), int(y)), (int(x), int(min(y + ln, 1190))), 1.0, 3 + k % 3, cv2.LINE_AA)
        ov = cv2.GaussianBlur(ov, (0, 0), 1.6)[..., None] * .5
        f = f * (1 - ov) + 250 * ov
    if set_name in BEAMS:
        b = _get_beams()[..., None] * ((.07 if flat else .16) + .03 * math.sin(t * 1.3))
        f = f + b * np.array([150, 210, 255], np.float32)
    return np.clip(f, 0, 255).astype(np.uint8)

def atmosphere_front(img, set_name, t):
    if set_name not in DUST and set_name not in MIST: return img
    ov = img.copy()
    col = (235, 245, 255) if set_name in MIST else (170, 215, 245)
    for x, y, s_, v, ph in _dust:
        yy = (y * H - t * (40 + 70 * v) * (1 if set_name in DUST else 1.8)) % H
        xx = (x * W + 25 * math.sin(t * .8 + ph * 6)) % W
        r = int(2 + 6 * s_ ** 3)
        cv2.circle(ov, (int(xx), int(yy)), r, col, -1, cv2.LINE_AA)
    return cv2.addWeighted(ov, .45, img, .55, 0)
