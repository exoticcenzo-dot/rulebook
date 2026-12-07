"""Stitch browser screenshots of a zoomed 1152x2048 painting (top, middle, bottom) into one background.
usage: python3 stitch.py OUT.jpg TOP MID BOT   (paths, or unique parts of file names in the tool-results dir)
The image's left/right edges are found automatically (the browser shows a dark margin and a scrollbar)."""
import sys, glob, os, cv2, numpy as np
D = '/tmp/claude-tool-results/'
def load(k):
    p = k if os.path.exists(k) else glob.glob(D + '**/*' + k + '*', recursive=True)[0]
    return cv2.imread(p)
out, ims = sys.argv[1], [load(k) for k in sys.argv[2:5]]
col = ims[0][100:-100].astype(np.int32).std(axis=0).mean(1) + np.abs(ims[0][100:-100].astype(np.int32) - 14).mean((0, 2))
xs = np.nonzero(col > 12)[0]; x0, x1 = xs.min() + 1, xs.max()
x1 = min(x1, x0 + 1152)
ims = [im[:, x0:x1] for im in ims]
def off(a, b):
    r = cv2.matchTemplate(a, b[0:120], cv2.TM_CCOEFF_NORMED); _, mv, _, ml = cv2.minMaxLoc(r); return ml[1], mv
T, Mi, B = ims
o1, s1 = off(T, Mi); o2, s2 = off(Mi, B)
c = np.zeros((o1 + o2 + B.shape[0], T.shape[1], 3), np.uint8)
c[:T.shape[0]] = T; c[o1:o1 + Mi.shape[0]] = Mi; c[o1 + o2:o1 + o2 + B.shape[0]] = B
cv2.imwrite(out, c, [cv2.IMWRITE_JPEG_QUALITY, 93]); print(out, c.shape, (x0, x1), round(s1, 3), round(s2, 3))
