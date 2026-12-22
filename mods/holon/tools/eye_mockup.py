# Holon's eye, redrawn from the blink frame's dark eye: one pixel wider, a
# light eye with a yellow pupil toward the snout. The blink, as BW's own
# sprites blink: a short shut-eye beat (frames 3-4, once a loop), the eye
# shut to its lower lid line, the rest skin.
#   usage: make_eye.py <sheet in> <sheet out> [mirror]
import sys
import numpy as np
from PIL import Image
YEL = (255, 206, 71); BLK = (8, 8, 10); WH = (248, 247, 249); G4 = (208, 209, 223)
# (dx, dy) from the anchor: the eye's lower-left pixel (front frame 0: x 28, y 27)
OPEN = {(0, 0): BLK, (1, 0): BLK, (2, -1): BLK, (2, -2): BLK,      # the outline, as frame 3 draws it
        (-1, -1): BLK,                                            # one pixel wider toward the snout
        (0, -1): YEL,                                             # the pupil, looking ahead
        (1, -1): G4}                                              # the eye's light
SHUT = {(0, 0): BLK, (1, 0): BLK, (2, -1): BLK,                    # the lower lid line
        (2, -2): WH, (1, -1): WH, (0, -1): WH, (-1, -1): G4}       # the lid: skin
BLINK = (3, 4)
def fix(src, dst, mirror):
    a = np.array(Image.open(src).convert('RGBA'))
    out, ys = [], {}
    fr = [a[:, 153 * i:153 * i + 153].copy() for i in range(32)]
    if mirror:
        fr = [f[:, ::-1].copy() for f in fr]
    for i, f in enumerate(fr):
        y = (f[..., :3] == YEL).all(-1) & (f[..., 3] > 0)
        if y.any():
            yy, xx = np.nonzero(y); ys[i] = (int(xx.min()), int(yy.max()))
    for i, f in enumerate(fr):
        ax, ay = ys.get(i) or ys[max(k for k in ys if k < i)]
        for (dx, dy), c in (SHUT if i in BLINK else OPEN).items():
            f[ay + dy, ax + dx, :3] = c; f[ay + dy, ax + dx, 3] = 255
        out.append(f[:, ::-1] if mirror else f)
    Image.fromarray(np.concatenate(out, 1)).save(dst)
fix(sys.argv[1], sys.argv[2], len(sys.argv) > 3)
