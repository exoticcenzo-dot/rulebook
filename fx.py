"""Free edit layer for THE RULE BOOK (replaces CapCut/Canva/Picsart-style polish, no credits, no licences).
All effects are generated in code (OpenCV + NumPy): colour grade, bloom, vignette, film grain,
shot transitions (whip-pan, zoom-blur, glitch) and synthesized sound effects. Switched on from
series.json "fx_from" (episode number); earlier episodes re-render exactly as before."""
import math
import numpy as np, cv2
from film import W, H, FPS, clamp

# ---------- colour grade + texture ----------
def _curve(lift, gamma, gain):
    x = np.arange(256, dtype=np.float32) / 255
    y = np.clip(lift + (gain - lift) * np.power(x, gamma), 0, 1)
    return (y * 255).astype(np.uint8)

# warm cinematic look: slightly lifted blacks, warm highlights, a touch cooler shadows (BGR order)
# 2026-11-30: brighter and punchier (mid-tones lifted, no milky blacks) so it pops on a bright For You feed
_LUT = np.dstack([_curve(0, .86, .97),   # blue: slightly lower gain = gently warm highlights
                  _curve(0, .82, 1.0),     # green
                  _curve(0, .80, 1.0)])    # red
_LUT = _LUT.reshape(1, 256, 3)
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_VIG = (1 - .12 * np.clip(((_xx - W / 2) / (W * .62)) ** 2 + ((_yy - H * .46) / (H * .58)) ** 2, 0, 1.4) ** 1.6)
_VIG = np.clip(_VIG, .86, 1)[..., None].astype(np.float32)
del _yy, _xx
_rng = np.random.default_rng(7)
# soft, clumpy grain at 1/3 res: reads as film texture but stays cheap for the video encoder
_GRAIN = [cv2.GaussianBlur(_rng.normal(0, 1, (H // 3, W // 3)).astype(np.float32), (0, 0), .7) for _ in range(4)]

def grade(img, flat=False):
    """Warm grade + soft bloom on highlights + vignette. Applied to the scene before text overlays."""
    img = cv2.LUT(img, _LUT)
    # contrast/saturation nudge in HSV-free form: blend toward a slightly punchier copy
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    hi = cv2.threshold(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), 200, 255, cv2.THRESH_TOZERO)[1]
    if flat:  # crisp flat cartoon: no bloom, no vignette, just a little extra colour
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32); hsv[..., 1] = np.clip(hsv[..., 1] * 1.12, 0, 255)
        return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    bloom = cv2.GaussianBlur(cv2.bitwise_and(small, small, mask=(hi > 0).astype(np.uint8)), (0, 0), 6)
    bloom = cv2.resize(bloom, (W, H), interpolation=cv2.INTER_LINEAR)
    out = np.clip(img.astype(np.float32) * _VIG + bloom.astype(np.float32) * .12, 0, 255).astype(np.uint8)
    # saturation boost (+40%): flat colours read as crisp cartoon, not muddy
    hsv = cv2.cvtColor(out, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.4, 0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

def grain(img, t, amt=1.6):
    """Light film grain over the whole frame; the pattern changes every 3rd frame (12 fps flicker, like film)."""
    g = _GRAIN[int(t * FPS) // 3 % len(_GRAIN)]
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    return np.clip(img.astype(np.float32) + g[..., None] * amt, 0, 255).astype(np.uint8)

# ---------- transitions ----------
KINDS = ("whip", "zoom", "glitch")
def kind_for(k):
    # 2026-11-30: mostly clean hard cuts and zooms; whips sometimes; glitch only into mystery shots (set by the caller)
    return ("cut", "zoom", "cut", "whip", "cut", "zoom")[(k * 7 + 1) % 6]

def _hblur(img, n):
    n = max(1, int(n)) | 1
    k = np.zeros((1, n), np.float32); k[0, :] = 1 / n
    return cv2.filter2D(img, -1, k)

def whip(img, p, side):
    """p 0..1 strength; side -1 = leaving (moves left), +1 = arriving (comes from the right)."""
    dx = int(-side * p * W * .35) if side < 0 else int(p * W * .35)
    M = np.float32([[1, 0, dx], [0, 1, 0]])
    img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    return _hblur(img, 3 + p * 36)

def zoom(img, p):
    """Clean punch zoom (2026-11-30: the old zoom-blur averaged scaled copies, which stacked the captions and
    the series tag into unreadable echoes on paused frames). One sharp scaled copy, no averaging."""
    z = 1 + p * .10
    M = np.float32([[z, 0, (1 - z) * W / 2], [0, z, (1 - z) * H * .45]])
    return cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)

def glitch(img, p, seed):
    r = np.random.default_rng(seed)
    out = img.copy(); s = int(4 + p * 12)
    out[..., 2] = np.roll(img[..., 2], s, axis=1); out[..., 0] = np.roll(img[..., 0], -s, axis=1)
    for _ in range(int(2 + p * 4)):
        y = int(r.integers(0, H - 40)); h = int(r.integers(10, 70)); dx = int(r.integers(-90, 90) * p)
        out[y:y + h] = np.roll(out[y:y + h], dx, axis=1)
    return out

def transition(img, t, cuts, dur=.08):
    """cuts: list of (time, kind). Effect ramps up before the cut and down after it."""
    for i, (c, kind) in enumerate(cuts):
        d = t - c
        if -dur <= d < dur:
            side = -1 if d < 0 else 1
            p = 1 - abs(d) / dur; p = p * p * (3 - 2 * p)
            if kind == "cut": return img
            if kind == "whip": return whip(img, p, side)
            if kind == "zoom": return zoom(img, p)
            return glitch(img, p, int(t * FPS) + i)
    return img

# ---------- caption animation helpers ----------
KEYWORDS = {"NEVER", "ALWAYS", "SECRET", "FREE", "BROKE", "MONEY", "SORRY", "NO", "YES", "WHY", "WHAT", "WHO",
            "STOP", "RUN", "LIKES", "FOLLOWER", "GOLD", "PAGES", "PAGE", "RULE", "DEAL", "COOKED", "ATE", "LOWKEY"}
def is_key(word):
    w = word.strip(".,!?'\"-—…").upper()
    return w in KEYWORDS or any(ch.isdigit() for ch in w) or word.endswith("!") or word.endswith("?")

def bounce(dt, d=.2):
    """Scale for a caption chunk entering: 0.7 -> 1.1 -> 1.0 over ~d seconds."""
    if dt >= d: return 1.0
    x = clamp(dt / d)
    return .7 + .3 * x + .4 * math.sin(math.pi * x) * (1 - x) * 1.6

# ---------- synthesized sound effects (no samples, no licences) ----------
SR = 44100
def _q(d): return np.arange(int(d * SR)) / SR

def boom(rng=None):
    """Deep cinematic bass hit for punchlines and the rule card."""
    q = _q(1.1)
    f = 38 + 60 * np.exp(-q * 9)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-q * 3.2)
    click = np.random.default_rng(3).normal(0, 1, len(q)) * np.exp(-q * 160) * .5
    return np.tanh((body + click) * 1.6).astype(np.float32)

def scratch(rng):
    """Record-scratch style swipe for shock lines (filtered noise with a fast pitch wobble)."""
    q = _q(.42)
    nz = rng.normal(0, 1, len(q)).astype(np.float32)
    lfo = np.sin(2 * np.pi * (7 * q + 10 * q * q))
    bp = np.convolve(nz, np.ones(9) / 9, "same") - np.convolve(nz, np.ones(60) / 60, "same")
    tone = np.sin(2 * np.pi * np.cumsum(500 + 380 * lfo) / SR)
    e = np.minimum(1, q / .02) * np.exp(-q * 5)
    return ((bp * .8 + tone * .35) * e).astype(np.float32)

def riser(d=1.0, rng=None):
    """Rising noise + tone sweep that builds into the end card."""
    q = _q(d); rng = rng or np.random.default_rng(5)
    nz = rng.normal(0, 1, len(q)).astype(np.float32)
    nz = nz - np.convolve(nz, np.ones(40) / 40, "same")
    tone = np.sin(2 * np.pi * np.cumsum(220 + 900 * (q / d) ** 2) / SR)
    e = (q / d) ** 2.2
    return ((nz * .5 + tone * .35) * e).astype(np.float32)

def notify():
    """Phone notification blip (two short rising tones)."""
    a = _q(.09); b = _q(.14)
    x = np.concatenate([np.sin(2 * np.pi * 1180 * a) * np.exp(-a * 25), np.zeros(int(.03 * SR)),
                        np.sin(2 * np.pi * 1570 * b) * np.exp(-b * 18)])
    return (x * .6).astype(np.float32)

def click(rng):
    q = _q(.025); return (rng.normal(0, 1, len(q)) * np.exp(-q * 400) * .5).astype(np.float32)

def zap(rng):
    """Digital zap for glitch cuts."""
    q = _q(.22)
    f = 1800 * np.exp(-q * 14) + 120
    sq = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR))
    return (sq * np.exp(-q * 12) * .35 + rng.normal(0, .15, len(q)) * np.exp(-q * 30)).astype(np.float32)

# ---------- 2026-11-30 additions: twist hit, UI ticks, callout buzz/chime, tape rewind ----------
def braam():
    """Deep trailer 'BRAAM' for twists and the cliffhanger: detuned low saws, distorted, slow decay."""
    q = _q(2.2)
    e = np.minimum(1, q / .04) * np.exp(-q * 1.6)
    x = sum(np.sign(np.sin(2 * np.pi * f * q + ph)) * .5 + np.sin(2 * np.pi * f * q + ph)
            for f, ph in ((55, 0), (55.6, 1.1), (82.4, 2.0), (41.2, .4)))
    x = np.convolve(x, np.ones(18) / 18, "same")  # soften the saw edges (cheap low-pass)
    return (np.tanh(x * 1.3) * e * .9).astype(np.float32)

def tick():
    """Short digital UI tick for a counter changing."""
    q = _q(.05); return (np.sign(np.sin(2 * np.pi * 2400 * q)) * np.exp(-q * 120) * .35).astype(np.float32)

def buzz():
    """Error buzzer for a red callout."""
    q = _q(.32); x = np.sign(np.sin(2 * np.pi * 140 * q)) * .5 + np.sign(np.sin(2 * np.pi * 147 * q)) * .5
    return (x * np.minimum(1, q / .01) * np.exp(-q * 4) * .35).astype(np.float32)

def chime():
    """Success chime for a green callout (two rising bells)."""
    a = _q(.18); b = _q(.6)
    x = np.concatenate([np.sin(2 * np.pi * 1046 * a) * np.exp(-a * 9), np.sin(2 * np.pi * 1568 * b) * np.exp(-b * 5)])
    return (x * .45).astype(np.float32)

def tape(d=.7, rng=None):
    """VHS rewind: fast squealing pitch sweep over hiss."""
    q = _q(d); rng = rng or np.random.default_rng(9)
    f = 900 + 2600 * (q / d) + 300 * np.sin(2 * np.pi * 23 * q)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * .35 + rng.normal(0, .25, len(q))
    return (x * np.minimum(1, q / .03) * np.minimum(1, (d - q) / .05)).astype(np.float32)

def vhs(img, t, seed=0):
    """VHS rewind look: desaturated, chroma split, scanlines, tracking bands."""
    r = np.random.default_rng(int(t * 60) + seed)
    g = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    out = cv2.addWeighted(img, .45, g, .55, 0)
    out[..., 2] = np.roll(out[..., 2], 9, axis=1); out[..., 0] = np.roll(out[..., 0], -9, axis=1)
    out[::4] = (out[::4] * .72).astype(np.uint8)
    for _ in range(3):
        y = int(r.integers(0, H - 60)); h = int(r.integers(14, 60))
        out[y:y + h] = np.roll(out[y:y + h], int(r.integers(-60, 60)), axis=1)
        out[y:y + h] = cv2.addWeighted(out[y:y + h], .7, np.full_like(out[y:y + h], 230), .3, 0)
    return out

# ---------- 2026-12-02: impact by omission ----------
def slam(rng=None):
    """Off-screen hit for a blackout: noise crack plus a deep thud and a short ring-out."""
    rng = rng or np.random.default_rng(7)
    q = _q(1.0)
    crack = rng.normal(0, 1, len(q)) * np.exp(-q * 55)
    f = 32 + 90 * np.exp(-q * 14)
    thud = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-q * 4)
    ring = np.sin(2 * np.pi * 2093 * q) * np.exp(-q * 6) * .08
    return (np.tanh((crack * .8 + thud * 1.2) * 1.4) * .8 + ring).astype(np.float32)
