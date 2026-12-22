# Holon's map sprite mock-up, v2: the source's own black outline is left out
# of the shrink (it would break into gaps and blobs), stray single pixels are
# cleaned, then one clean 1-pixel outline goes round the shape.
import numpy as np
from PIL import Image, ImageDraw
sheet = Image.open('/home/claude/blink/front_eye.png').convert('RGBA')
OUT = (8, 8, 10); YEL = (255, 206, 71)
def frame(i): return np.array(sheet.crop((153 * i, 0, 153 * i + 153, 119)))
def bbox(a):
    ys, xs = np.nonzero(a[..., 3] > 0); return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
B = [bbox(frame(i)) for i in range(32)]
x0 = min(b[0] for b in B); y0 = min(b[1] for b in B); x1 = max(b[2] for b in B); y1 = max(b[3] for b in B)
W = H = 64
INNER = True
import sys
FRAC = int(sys.argv[1]) if len(sys.argv) > 1 else 35
s = min((W - 2) / (x1 - x0), (H - 4) / (y1 - y0))
def shrink(a):
    a = a[y0:y1, x0:x1]; h, w = a.shape[:2]; oh, ow = int(h * s), int(w * s)
    out = np.zeros((oh, ow, 4), np.uint8)
    for y in range(oh):
        for x in range(ow):
            ya, yb = int(y / s), max(int(y / s) + 1, int((y + 1) / s))
            xa, xb = int(x / s), max(int(x / s) + 1, int((x + 1) / s))
            blk = a[ya:yb, xa:xb].reshape(-1, 4); op = blk[blk[:, 3] > 0]
            if len(op) * 2 < len(blk): continue
            keys = [tuple(int(v) for v in c[:3]) for c in op]
            body = [k for k in keys if k != OUT]            # the outline is redrawn later
            pool = body if body else [(38, 39, 51)]          # all outline: the darkest body tone
            best = max(set(pool), key=pool.count)
            if (len(keys) - len(body)) * 100 >= len(keys) * FRAC and len(body) > 0 and INNER:
                best = OUT                                   # mostly outline: an inner line
            if YEL in keys: best = YEL                       # the eye survives
            out[y, x, :3] = best; out[y, x, 3] = 255
    return out
def clean(c):
    """a pixel unlike all four neighbours takes their commonest colour (not the eye)"""
    h, w = c.shape[:2]; o = c.copy()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if not c[y, x, 3] or tuple(c[y, x, :3]) == YEL: continue
            nb = [tuple(c[y + dy, x + dx]) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)) if c[y + dy, x + dx, 3]]
            if len(nb) == 4 and all(n[:3] != tuple(c[y, x, :3]) for n in nb):
                o[y, x] = max(set(nb), key=nb.count)
    # a lone opaque pixel sticking out (one neighbour or none) goes
    al = o[..., 3] > 0; pa = np.pad(al, 1)
    n = sum(pa[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    o[al & (n <= 1)] = 0
    return o
def thin(c):
    """inner lines one pixel thick: in a 2x2 all of outline, the one with the
    most body around it takes the body colour round it"""
    c = c.copy(); h, w = c.shape[:2]
    dark = lambda y, x: c[y, x, 3] and tuple(c[y, x, :3]) == OUT
    for y in range(h - 1):
        for x in range(w - 1):
            q = [(y, x), (y, x + 1), (y + 1, x), (y + 1, x + 1)]
            if all(dark(*p) for p in q):
                best = None
                for py, px in q:
                    nb = [tuple(c[py + dy, px + dx]) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))
                          if 0 <= py + dy < h and 0 <= px + dx < w and c[py + dy, px + dx, 3] and tuple(c[py + dy, px + dx, :3]) != OUT]
                    if nb and (best is None or len(nb) > best[0]): best = (len(nb), py, px, max(set(nb), key=nb.count))
                if best: c[best[1], best[2]] = best[3]
    return c
def outline(c):
    h, w = c.shape[:2]; al = c[..., 3] > 0; pa = np.pad(al, 1); o = np.zeros_like(al)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        o |= pa[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
    c = c.copy(); c[o & ~al] = OUT + (255,)
    return c
def sprite(i):
    sh = thin(clean(shrink(frame(i)))); oh, ow = sh.shape[:2]
    can = np.zeros((H, W, 4), np.uint8); oy, ox = H - 2 - oh, (W - ow) // 2
    can[oy:oy + oh, ox:ox + ow] = sh
    return outline(can)
idx = [0, 4, 8, 12, 16, 20, 24, 28]
frames = [sprite(i) for i in idx]
for k, f in zip(idx, frames): Image.fromarray(f).save('ow3_%02d.png' % k)
def field():
    g = Image.new('RGBA', (128, 96), (112, 184, 96, 255)); d = ImageDraw.Draw(g)
    for y in range(0, 96, 16):
        for x in range(0, 128, 16):
            if (x // 16 + y // 16) % 2: d.rectangle((x, y, x + 15, y + 15), fill=(104, 176, 88, 255))
    d.rectangle((92, 50, 107, 81), outline=(240, 240, 240, 255)); d.text((89, 84), 'you', fill=(255, 255, 255, 255))
    return g
out = []
for f in frames + frames[::-1][1:-1]:
    g = field(); g.alpha_composite(Image.fromarray(f), (16, 18)); out.append(g.resize((384, 288), Image.NEAREST).convert('RGB'))
out[0].save('/home/claude/out/holon_overworld_mock_v3.gif', save_all=True, append_images=out[1:], duration=133, loop=0)
old = Image.open('ow_00.png'); new = Image.fromarray(frames[0])
cmp_ = Image.new('RGBA', (64 * 2 + 12, 64 + 4), (230, 230, 236, 255)); cmp_.alpha_composite(old, (4, 2)); cmp_.alpha_composite(new, (72, 2))
cmp_ = cmp_.resize((cmp_.width * 6, cmp_.height * 6), Image.NEAREST); d = ImageDraw.Draw(cmp_); d.text((10, 6), 'v1', fill=(0, 0, 0)); d.text((418, 6), 'v3', fill=(0, 0, 0))
cmp_.convert('RGB').save('/home/claude/out/holon_overworld_v1_v3.png')
