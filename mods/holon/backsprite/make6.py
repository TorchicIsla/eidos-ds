# Holon's back sprite, the BW way: the whole dragon from behind and to its
# left, at native size (the game doubles a back).  Like Kyurem's and
# Reshiram's backs: the haunch and tail nearest (bottom left), the back
# running away into the picture, the shoulders and spread wings above it,
# the neck rising on the right, the head in profile toward the foe.
#
# Art parts (head, wings, legs, tail) come from the idle frame itself, so
# they keep its animation; the body as seen from behind (the armored back
# and haunch, the white mane down the spine) is drawn here in clean
# clusters, at 4x and brought down by majority.
import sys, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

SRC = '/home/claude/holon-mod/art/back_sheet_153x119x32.png'
frame = int(sys.argv[1]) if len(sys.argv) > 1 else 0
out_path = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/backv/back6.png'
B = Image.open(SRC).crop((153 * frame, 0, 153 * frame + 153, 119))
# the breath of the idle: the body rises and settles with the frame
breath = [0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0][frame % 32]

OUT = (8, 8, 10); D1 = (38, 39, 51); D2 = (51, 52, 66); D3 = (65, 66, 83)
G1 = (115, 116, 135); G2 = (154, 156, 175); G3 = (178, 180, 197); G4 = (208, 209, 223)
WH = (248, 247, 249); BL1 = (125, 188, 241); BL2 = (163, 212, 251); YE = (255, 206, 71)
PAL = np.array([OUT, D1, D2, D3, G1, G2, G3, G4, WH, BL1, BL2, YE])
LW, LH = 96, 96
S = 4

def nearest_idx(rgb):
    return ((rgb[..., None, :].astype(int) - PAL[None, None].astype(int)) ** 2).sum(-1).argmin(-1)

def down(img, k=S, accent=True):
    a = np.array(img).astype(int)
    idx = nearest_idx(a[..., :3]); op = a[..., 3] > 100
    h2, w2 = a.shape[0] // k, a.shape[1] // k
    q = np.zeros((h2, w2, 4), np.uint8)
    blk = idx[:h2 * k, :w2 * k].reshape(h2, k, w2, k).transpose(0, 2, 1, 3).reshape(h2, w2, k * k)
    opb = op[:h2 * k, :w2 * k].reshape(h2, k, w2, k).transpose(0, 2, 1, 3).reshape(h2, w2, k * k)
    for y in range(h2):
        for x in range(w2):
            m = opb[y, x]
            if m.mean() < 0.45:
                continue
            cnt = np.bincount(blk[y, x][m], minlength=len(PAL))
            best = cnt.argmax()
            if accent and cnt[11] > 0:
                best = 11
            q[y, x, :3] = PAL[best]; q[y, x, 3] = 255
    return q

def P(x, y):
    return (round(x * S), round(y * S))

def canvas():
    c = Image.new('RGBA', (LW * S, LH * S))
    return c, ImageDraw.Draw(c)

# one leg each, cut out of the frame by outline (the frame's legs overlap)
LEG_HIND = [(52, 60), (79, 60), (77, 90), (69, 97), (71, 119), (46, 119), (47, 95), (53, 88)]
LEG_FORE = [(78, 82), (98, 82), (103, 96), (112, 103), (112, 119), (83, 119), (79, 100)]
LEG_FORE2 = [(104, 84), (122, 84), (127, 96), (141, 103), (141, 117), (117, 117), (109, 100)]

def art(box, f, at, rot=0, flip=False, poly=None):
    """a part of the frame at f of its art size, its top left at `at` (sprite pixels);
    `poly` (frame coordinates) keeps only what is inside it"""
    src = B
    if poly is not None:
        m = Image.new('L', B.size, 0); ImageDraw.Draw(m).polygon(poly, fill=255)
        src = Image.new('RGBA', B.size); src.paste(B, (0, 0), m)
    p = src.crop(box)
    if box == (14, 0, 80, 56):
        # the wing's crop takes in the tail's top feathers below its left half
        p.paste((0, 0, 0, 0), (0, 42, 30, 56))
    if flip:
        p = p.transpose(Image.FLIP_LEFT_RIGHT)
    p = p.resize((round(p.width * f * S), round(p.height * f * S)), Image.NEAREST)
    if rot:
        p = p.rotate(rot, resample=Image.NEAREST, expand=True)
    c, _ = canvas(); c.alpha_composite(p, P(*at))
    return down(c)

def shade(q):
    """one step darker on the palette, for the far side"""
    step = {tuple(WH): G4, tuple(G4): G3, tuple(G3): G2, tuple(G2): G1, tuple(G1): D3, tuple(D3): D2,
            tuple(D2): D1, tuple(BL2): BL1, tuple(BL1): G1}
    out = q.copy()
    for y in range(q.shape[0]):
        for x in range(q.shape[1]):
            if q[y, x, 3]:
                c = tuple(int(v) for v in q[y, x, :3])
                if c in step:
                    out[y, x, :3] = step[c]
    return out

def tuft(d, base, ang, length, width, tip=None):
    a = math.radians(ang); ux, uy = math.cos(a), math.sin(a); nx, ny = -uy, ux
    bx, by = base
    tp = (bx + ux * length, by + uy * length)
    mid = lambda s, w: (bx + ux * length * s + nx * w, by + uy * length * s + ny * w)
    left = [mid(0, width), mid(0.55, width * 0.8), tp]
    right = [tp, mid(0.55, -width * 0.8), mid(0, -width)]
    d.polygon([P(*p) for p in left + right], fill=WH)
    d.polygon([P(*mid(0, -width * 0.25)), P(*mid(0.55, -width * 0.3)), P(*tp)] + [P(*p) for p in right[1:]], fill=G4)
    d.line([P(bx, by), P(*mid(0.35, 0))], fill=G3, width=S)
    if tip is not None:
        d.polygon([P(*mid(0.72, width * 0.42)), P(*tp), P(*mid(0.72, -width * 0.42))], fill=tip)
    d.line([P(*p) for p in right], fill=G2, width=S)

def spike(d, base, ang, length, width):
    """a white fur spike, as the front has along its flanks and belly"""
    a = math.radians(ang); ux, uy = math.cos(a), math.sin(a); nx, ny = -uy, ux
    bx, by_ = base
    tp = (bx + ux * length, by_ + uy * length)
    l = (bx + nx * width, by_ + ny * width); r = (bx - nx * width, by_ - ny * width)
    d.polygon([P(*l), P(*tp), P(*r)], fill=WH)
    d.polygon([P(bx, by_), P(*tp), P(*r)], fill=G4)
    d.line([P(*r), P(*tp)], fill=G2, width=S)

def body():
    """the torso from behind and to the left, built like the front's: angular
    armor plates with dark seams, lit from the upper right, white fur spikes
    along the belly and over the hip"""
    c, d = canvas()
    by = breath
    def plate(pts, fill, lit=None):
        q = [P(x, y - by) for x, y in pts]
        d.polygon(q, fill=fill)
        if lit is not None:
            d.polygon([P(x, y - by) for x, y in lit[0]], fill=lit[1])
        d.line(q + [q[0]], fill=D1, width=round(S * 1.5))
    # the belly, in shadow, under everything
    plate([(18, 58), (30, 54), (46, 50), (60, 46), (66, 50), (58, 56), (44, 60), (30, 66), (20, 66)], D1)
    # the hip, nearest: one big plate, its top right catching the light
    plate([(15, 53), (22, 46), (34, 44), (41, 50), (38, 61), (26, 66), (17, 62)], D2,
          ([(25, 46), (34, 45), (40, 50), (34, 55), (25, 51)], G1))
    # the flank: two plates toward the shoulder, the second higher and lighter
    plate([(37, 47), (47, 42), (52, 48), (48, 55), (39, 58)], D3,
          ([(39, 46), (47, 43), (51, 48), (43, 51)], G1))
    plate([(47, 42), (56, 37), (61, 43), (58, 51), (50, 53)], D3,
          ([(50, 41), (56, 38), (60, 43), (53, 46)], G2))
    # the shoulder, farthest and highest
    plate([(55, 36), (64, 34), (69, 40), (67, 50), (59, 52), (57, 45)], D3,
          ([(58, 36), (64, 35), (68, 40), (62, 43)], G2))
    # the spine: a row of armor plates from the shoulders back over the hips
    spine = [(49, 40), (43, 43), (37, 45), (31, 47), (25, 49)]
    for i, (x, y) in enumerate(spine):
        w = 3.8 - i * 0.15; h = 2.8
        y -= by
        d.polygon([P(x - w, y + 1), P(x - w * 0.6, y - h * 0.6), P(x + w * 0.6, y - h * 0.8),
                   P(x + w, y), P(x + w * 0.7, y + h * 0.7), P(x - w * 0.7, y + h * 0.8)],
                  fill=G1, outline=D1, width=S)
        d.polygon([P(x - w * 0.7, y + h * 0.1), P(x + w * 0.9, y + 0.2), P(x + w * 0.7, y + h * 0.7),
                   P(x - w * 0.7, y + h * 0.8)], fill=D3)
    # the tail's base: dark segments out of the hips, up and out to the left
    for (x, y, r) in [(18, 54, 3.8), (14, 50, 3.4), (11, 46, 3.0), (9, 42, 2.7)]:
        y -= by
        d.ellipse((*P(x - r, y - r), *P(x + r, y + r)), fill=D2, outline=D1, width=S)
        d.arc((*P(x - r, y - r), *P(x + r, y + r)), 200, 290, fill=G1, width=S)
    return down(c, accent=False)

def spikes():
    """white fur off the flank and hip, over the tops of the legs as the front has it"""
    c, d = canvas()
    by = breath
    # fur spikes down the belly and off the hip (the near ones last)
    for base, ang, ln, wd in [((55, 49), 110, 10, 3.6), ((45, 53), 118, 10, 3.8), ((34, 57), 128, 10, 3.8),
                              ((19, 55), 165, 9, 3.4)]:
        spike(d, (base[0], base[1] - by), ang, ln, wd)
    return down(c, accent=False)

def mane():
    """white fur from the back of the neck down the spine to the haunch,
    its tufts pointing back at us; the nearest drawn last"""
    c, d = canvas()
    by = breath
    tufts = [
        ((64, 28), 165, 9, 4.2, None), ((68, 32), 157, 9, 4.2, BL2),
        ((61, 34), 165, 10, 4.6, BL1), ((67, 38), 156, 9, 4.4, None),
        ((55, 37), 166, 10, 4.8, None), ((60, 41), 156, 9, 4.6, BL1), ((65, 44), 145, 7, 3.8, None),
    ]
    for (x, y), ang, ln, wd, tip in tufts:
        tuft(d, (x, y - by), ang, ln, wd, tip)
    return down(c, accent=False)

def over(dst, src):
    m = src[..., 3] > 0
    dst[m] = src[m]

lo = np.zeros((LH, LW, 4), np.uint8)
by = breath
over(lo, art((118, 35, 153, 66), 0.62, (68, 20 - by), rot=40))           # the far wing, past the neck
over(lo, shade(art((104, 84, 141, 117), 0.52, (59, 52), poly=LEG_FORE2, rot=-28)))                # the far fore leg
over(lo, shade(art((46, 60, 79, 119), 0.6, (31, 58), poly=LEG_HIND)))                   # the far hind leg
over(lo, body())
over(lo, art((78, 82, 112, 119), 0.56, (48, 52), poly=LEG_FORE, rot=-22))                         # the near fore leg
over(lo, spikes())
over(lo, art((96, 30, 122, 56), 0.6, (58, 20 - by)))                     # the neck's fur, under the head
over(lo, mane())
over(lo, art((86, 0, 136, 44), 0.62, (58, 2 - by)))                      # the head, in profile to the foe
over(lo, art((14, 0, 80, 56), 0.7, (6, 0 - by), rot=-4))                 # the near wing, spread over the back
over(lo, art((46, 60, 79, 119), 0.64, (12, 56), poly=LEG_HIND))                         # the near hind leg: thigh, tuft, shin, claws
over(lo, art((8, 50, 48, 92), 0.55, (0, 16 - by), rot=40))               # the tail's feathered tip

alpha = lo[..., 3] > 0
lab, n = ndimage.label(alpha)
sizes = ndimage.sum(alpha, lab, range(1, n + 1))
for i, sz in enumerate(sizes):
    if sz < 20:
        alpha[lab == i + 1] = False; lo[lab == i + 1] = 0
pa = np.pad(alpha, 1); o = np.zeros_like(alpha)
for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
    o |= pa[1 + dy:1 + dy + LH, 1 + dx:1 + dx + LW]
lo[o & ~alpha] = (*OUT, 255)
Image.fromarray(lo, 'RGBA').save(out_path)
