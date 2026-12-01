"""Stitch 3 browser screenshots (top, middle, bottom of a zoomed 1152x2048 image) into one background.
usage: python3 stitch.py OUT.jpg TOP_ID MID_ID BOT_ID  (ids = unique parts of the screenshot file names)"""
import sys, glob, cv2, numpy as np
D = '/tmp/claude-tool-results/a2018853-cd1d-5c95-8dcb-19ce530fa261/'
out, ids = sys.argv[1], sys.argv[2:5]
T, Mi, B = [cv2.imread(glob.glob(D + '*' + i + '*')[0])[:, 27:1176] for i in ids]
def off(a, b):
    r = cv2.matchTemplate(a, b[0:120], cv2.TM_CCOEFF_NORMED); _, mv, _, ml = cv2.minMaxLoc(r); return ml[1], mv
o1, s1 = off(T, Mi); o2, s2 = off(Mi, B)
c = np.zeros((o1 + o2 + B.shape[0], T.shape[1], 3), np.uint8)
c[:T.shape[0]] = T; c[o1:o1 + Mi.shape[0]] = Mi; c[o1 + o2:o1 + o2 + B.shape[0]] = B
cv2.imwrite(out, c, [cv2.IMWRITE_JPEG_QUALITY, 93]); print(out, c.shape, round(s1, 3), round(s2, 3))
