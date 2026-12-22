"""
convert.py -- the Holon dragon's sprites into the game's own files, in
Kyurem's place (species 646, a/0/0/4 members 646*20 .. +19), and its party
icon (a/0/0/7 member 7 + 2*646), plus the idle animation's frames for the
port to play (eidos/sprites/646_front.tex, 646_back.tex).

The battle sprite is one cell: the whole 153 x 119 frame, its feet on the
sprite's origin (mcss.c places a sprite by the ground point).  The port
writes the frame of the idle into the sprite's texture each draw (the
renderer reads the texture again every frame), so the 32-frame idle plays
as drawn; everywhere else the game shows frame 0 from the texture file.

Each member mirrors the layout of Kyurem's own file (headers, block order,
compression), with the content replaced.

Usage: python3 convert.py <kyurem members dir> <a007 members dir> <art dir> <out mod dir>
"""
import os, sys, struct
from PIL import Image
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nitro import load, blocks, ncgr, nclr, lz_decompress

KY, A7, ART, OUT = sys.argv[1:5]
SPECIES = 646
BASE = SPECIES * 20
FW, FH = 153, 119              # one frame of the idle
ORIGIN_X, FEET_Y = 76, 118     # the frame's pixel that sits on the sprite's origin (y: the feet's lowest row)
TEX_W, TEX_H = 256, 128

# ------------------------------------------------------------------ helpers
def lz11_literal(data):
    """LZ11 with literals only: every decoder of the format reads it."""
    out = bytearray([0x11, len(data) & 0xFF, (len(data) >> 8) & 0xFF, (len(data) >> 16) & 0xFF])
    for i in range(0, len(data), 8):
        out.append(0)
        out += data[i:i + 8]
    while len(out) % 4:
        out.append(0)
    return bytes(out)

def nitro_file(magic, version, blks):
    """A Nitro file: the 16-byte header, then (magic, body) blocks."""
    body = b''.join(m + struct.pack('<I', len(b) + 8) + b for m, b in blks)
    size = 16 + len(body)
    return magic + struct.pack('<HHIHH', 0xFEFF, version, size, 16, len(blks)) + body

def version_of(path):
    d = load(path)
    return struct.unpack_from('<H', d, 6)[0]

def bgr555(c):
    r, g, b = (v >> 3 for v in c)
    return r | (g << 5) | (b << 10)

def kyu(n, ext=''):
    for f in os.listdir(KY):
        if f.startswith(str(BASE + n) + '.') and (ext == '' or f.endswith(ext)):
            return os.path.join(KY, f)
    raise FileNotFoundError(n)

# ------------------------------------------------------------------ the art
def frames(path):
    sh = Image.open(path).convert('RGBA')
    n = sh.size[0] // FW
    return [np.array(sh.crop((i * FW, 0, i * FW + FW, FH))) for i in range(n)]

front = frames(os.path.join(ART, 'front_sheet_153x119x32.png'))
back = frames(os.path.join(ART, 'back_sheet_153x119x32.png'))

# one palette for both (the game has one per species: members +18 and +19)
def colours(fs):
    out = {}
    for f in fs:
        o = f[..., 3] > 0
        for c, n in zip(*np.unique(f[o][:, :3], axis=0, return_counts=True)):
            out[tuple(int(v) for v in c)] = out.get(tuple(int(v) for v in c), 0) + int(n)
    return out
cnt = colours(front)
for c, n in colours(back).items():
    cnt[c] = cnt.get(c, 0) + n
EYE = (255, 206, 71)
PROTECT = {EYE, (8, 8, 10), (248, 247, 249), (125, 188, 241), (163, 212, 251)}
live = set(cnt); mp = {c: c for c in cnt}
d2 = lambda a, b: sum((int(x) - int(y)) ** 2 for x, y in zip(a, b))
while len(live) > 15:
    best = None
    for x in live:
        if x in PROTECT:
            continue
        for y in live:
            if y != x:
                cost = cnt[x] * d2(x, y)
                if best is None or cost < best[0]:
                    best = (cost, x, y)
    _, lo, hi = best
    live.discard(lo); cnt[hi] += cnt[lo]
    for c in mp:
        if mp[c] == lo:
            mp[c] = hi
PAL = [(0, 0, 0)] + sorted(live, key=lambda c: (sum(c), c))       # index 0: transparent
IDX = {c: i for i, c in enumerate(PAL) if i > 0}
print('palette', PAL[1:])

def indexed(f):
    out = np.zeros(f.shape[:2], np.uint8)
    o = f[..., 3] > 0
    for y, x in zip(*np.nonzero(o)):
        out[y, x] = IDX[mp[tuple(int(v) for v in f[y, x, :3])]]
    return out

FRONT = [indexed(f) for f in front]
BACK = [indexed(f) for f in back]

def texture_bytes(ix):
    """a 256 x 128 4bpp linear texture, the frame at its top left (even x low nibble)"""
    t = np.zeros((TEX_H, TEX_W), np.uint8)
    t[:FH, :FW] = ix
    lo, hi = t[:, 0::2], t[:, 1::2]
    return (lo | (hi << 4)).astype(np.uint8).tobytes()

# ------------------------------------------------------------------ files
def make_texture_ncgr(ix, kyu_path):
    k = load(kyu_path)
    _, b = blocks(k)
    o, sz = b[b'RAHC']
    hdr = bytearray(k[o:o + 0x18])
    data = texture_bytes(ix)
    struct.pack_into('<I', hdr, 16, len(data))
    sopc = k[b[b'SOPC'][0]:b[b'SOPC'][0] + b[b'SOPC'][1]]
    f = nitro_file(b'RGCN', version_of(kyu_path), [(b'RAHC', bytes(hdr) + data), (b'SOPC', sopc)])
    return lz11_literal(f)

CHUNKS = [(0, 0, 64, 64), (64, 0, 32, 64), (0, 64, 64, 32), (64, 64, 32, 32)]
def still(ix):
    """the 96 x 96 still (pokegra's static sprite), frame 0 made smaller:
    each target pixel takes the most common colour of its source block,
    dark colours first (an outline survives), as the old 96 previews did"""
    s = 96.0 / FW
    th = int(round(FH * s))
    out = np.zeros((96, 96), np.uint8)
    top = 88 - th                       # its feet near the box's foot, as the game's stills
    for y in range(th):
        for x in range(96):
            y0, y1 = int(y / s), max(int(y / s) + 1, int((y + 1) / s))
            x0, x1 = int(x / s), max(int(x / s) + 1, int((x + 1) / s))
            blk = ix[y0:y1, x0:x1].ravel()
            op = blk[blk > 0]
            if len(op) * 2 < len(blk):
                continue
            dark = [v for v in op if sum(PAL[v]) < 150]
            pool = dark if len(dark) * 3 >= len(op) else list(op)
            vals, counts = np.unique(pool, return_counts=True)
            out[top + y, x] = vals[counts.argmax()]
    return out

def still_ncgr(ix, kyu_path):
    k = load(kyu_path)
    _, b = blocks(k)
    o, sz = b[b'RAHC']
    hdr = k[o:o + 0x18]
    data = bytearray()
    for (x0, y0, w, h) in CHUNKS:
        for ty in range(h // 8):
            for tx in range(w // 8):
                for r in range(8):
                    for c in range(0, 8, 2):
                        lo = ix[y0 + ty * 8 + r, x0 + tx * 8 + c]
                        hi = ix[y0 + ty * 8 + r, x0 + tx * 8 + c + 1]
                        data.append(int(lo) | (int(hi) << 4))
    assert len(data) == 0x1200
    return lz11_literal(nitro_file(b'RGCN', version_of(kyu_path), [(b'RAHC', bytes(hdr) + bytes(data))])), out_img(ix)

def out_img(ix):
    im = Image.new('RGBA', (ix.shape[1], ix.shape[0]))
    px = im.load()
    for y in range(ix.shape[0]):
        for x in range(ix.shape[1]):
            if ix[y, x]:
                px[x, y] = PAL[ix[y, x]] + (255,)
    return im

# the one cell's hardware-sprite pieces (for the 2D cell bank; the 3D draw
# reads the NCEC), covering the 160 x 128 texture area the frame is in
PIECES = [(0, 0, 0, 3), (64, 0, 0, 3), (128, 0, 2, 3), (0, 64, 0, 3), (64, 64, 0, 3), (128, 64, 2, 3)]   # (s, t, shape, size)
OBJW = [[8, 16, 32, 64], [16, 32, 32, 64], [8, 8, 16, 32]]
def ncer(kyu_path):
    k = load(kyu_path)
    _, b = blocks(k)
    o, sz = b[b'KBEC']
    kb = k[o:o + sz]
    cofs = struct.unpack_from('<I', kb, 4)[0]
    head = bytearray(kb[:cofs])                       # Kyurem's body header, as it is
    struct.pack_into('<HH', head, 0, 1, 0)            # one cell, plain records
    cell = struct.pack('<HHI', len(PIECES), 31, 0)
    oams = b''
    for s, t, shape, size in PIECES:
        x = (s - ORIGIN_X) & 0x1FF
        y = (t - FEET_Y) & 0xFF
        tile = (t // 8) * 32 + s // 8                 # 2D: 32 tiles a row, as Kyurem's
        oams += struct.pack('<HHH', y | (shape << 14), x | (size << 14), tile)
    body = bytes(head) + cell + oams
    while len(body) % 4:
        body += b'\0'
    return nitro_file(b'RECN', version_of(kyu_path), [(b'KBEC', body)])

def abnk_file(kyu_path, magic, atype, content, duration):
    """one sequence of one frame (the frame's content given)"""
    k = load(kyu_path)
    _, b = blocks(k)
    o, sz = b[b'KNBA']
    kb = k[o:o + sz]
    seq_ofs = struct.unpack_from('<I', kb, 4)[0]
    head = bytearray(kb[:seq_ofs])                    # Kyurem's body header
    seq = struct.pack('<HHIII', 1, 0, atype, 2, 0)    # 1 frame, loop from 0, loop play
    frame_ofs = seq_ofs + len(seq)
    frame = struct.pack('<IHH', 0, duration, 0xBEEF)
    data_ofs = frame_ofs + len(frame)
    struct.pack_into('<HHIII', head, 0, 1, 1, seq_ofs, frame_ofs, data_ofs)
    body = bytes(head) + seq + frame + content
    while len(body) % 4:
        body += b'\0'
    return nitro_file(magic, version_of(kyu_path), [(b'KNBA', body)])

def nmcr(kyu_path):
    k = load(kyu_path)
    _, b = blocks(k)
    o, sz = b[b'KBCM']
    kb = k[o:o + sz]
    mc = struct.unpack_from('<I', kb, 4)[0]
    head = bytearray(kb[:mc])
    desc = struct.pack('<HHI', 1, 1, 0)
    node_abs = mc + len(desc)
    struct.pack_into('<HHII', head, 0, 1, 0xBEEF, mc, node_abs)
    node = struct.pack('<HhhBB', 0, 0, 0, 0x20, 0)    # sequence 0 at the origin, as Kyurem's nodes (attr 0x20)
    body = bytes(head) + desc + node
    while len(body) % 4:
        body += b'\0'
    return nitro_file(b'RCMN', version_of(kyu_path), [(b'KBCM', body)])

def ncec():
    """mcss.c's McssCellHeader: count, size, offset, then the cell's body and
    eye quads (x, y in 1/256 px, y up from the origin; w, h, s, t in 1/4096 px)"""
    hdr = struct.pack('<IHHhh', 1, FW, FH, 0, 0)
    body = struct.pack('<6i', -ORIGIN_X * 256, FEET_Y * 256, FW << 12, FH << 12, 0, 0)
    eye = struct.pack('<6i', 0, 0, 0, 0, 0, 0)       # no blink cell: the idle draws its own blink
    d = hdr + body + eye
    stop_at = (0x30 * 1 + 0xC) & ~3
    d = d[:stop_at] + b'\0' * (stop_at - len(d)) if len(d) < stop_at else d[:stop_at]
    return d + b'\0' * 4                               # the stop-cell table (Kyurem's is zeros)

def nclr_file(kyu_path, pal):
    k = load(kyu_path)
    _, b = blocks(k)
    o, sz = b[b'TTLP']
    kb = bytearray(k[o:o + sz])
    dofs = struct.unpack_from('<I', kb, 12)[0]
    for i, c in enumerate(pal):
        struct.pack_into('<H', kb, dofs + 2 * i, bgr555(c))
    return nitro_file(b'RLCN', version_of(kyu_path), [(b'TTLP', bytes(kb))])

def shiny(c):
    """gold where the normal one is ice blue; the rest a touch darker"""
    r, g, b = c
    if b - r > 40:
        t = (sum(c) / 3) / 255
        return (min(255, int(200 + 55 * t)), min(255, int(150 + 80 * t)), int(40 + 60 * t))
    if c == EYE:
        return (125, 188, 241)
    return tuple(max(0, int(v * 0.9)) for v in c)

# ------------------------------------------------------------------ write
A4 = os.path.join(OUT, 'a', '0', '0', '4')
A7O = os.path.join(OUT, 'a', '0', '0', '7')
SPR = os.path.join(OUT, 'eidos', 'sprites')
for d in (A4, A7O, SPR):
    os.makedirs(d, exist_ok=True)
def put(n, data):
    open(os.path.join(A4, str(BASE + n)), 'wb').write(data)

stills = {}
for side, F, off in (('front', FRONT, 0), ('back', BACK, 9)):
    s_ix = still(F[0])
    f, img = still_ncgr(s_ix, kyu(off, 'NCGR'))
    put(off + 0, f); stills[side] = img
    put(off + 2, make_texture_ncgr(F[0], kyu(off + 2, 'NCGR')))
    put(off + 4, ncer(kyu(off + 4, 'NCER')))
    put(off + 5, lz11_literal(abnk_file(kyu(off + 5, 'NANR'), b'RNAN', 0x10000, struct.pack('<HH', 0, 0), 1)))
    put(off + 6, nmcr(kyu(off + 6, 'NMCR')))
    put(off + 7, abnk_file(kyu(off + 7, 'NMAR'), b'RAMN', 0x20000, struct.pack('<HH', 0, 0), 60))
    put(off + 8, ncec())
    open(os.path.join(SPR, '%d_%s.tex' % (SPECIES, side)), 'wb').write(b''.join(texture_bytes(ix) for ix in F))
put(18, nclr_file(kyu(18, 'NCLR'), PAL))
put(19, nclr_file(kyu(19, 'NCLR'), [PAL[0]] + [shiny(c) for c in PAL[1:]]))

# ------------------------------------------------------------------ the icon
ipal = nclr(load(os.path.join(A7, '0000.NCLR')))['pal']
icon = np.array(Image.open(os.path.join(ART, 'icon_32x64.png')).convert('RGBA'))
best = None
for p in range(3):
    pp = ipal[16 * p:16 * p + 16]
    err = 0
    for px in icon[icon[..., 3] > 0][:, :3]:
        err += min(d2(tuple(px), pp[i]) for i in range(1, 16))
    if best is None or err < best[0]:
        best = (err, p)
print('closest by numbers: palette', best[1])
p = 0       # chosen by eye: palette 0 is the only one with the ice blue (164,197,255); 1 and 2 turn the tips lavender
pp = ipal[16 * p:16 * p + 16]
iix = np.zeros(icon.shape[:2], np.uint8)
for y, x in zip(*np.nonzero(icon[..., 3] > 0)):
    c = tuple(int(v) for v in icon[y, x, :3])
    iix[y, x] = min(range(1, 16), key=lambda i: d2(c, pp[i]))
k = load(os.path.join(A7, '1299.NCGR'))
_, b = blocks(k)
o, sz = b[b'RAHC']
hdr = k[o:o + 0x18]
data = bytearray()
for fr in range(2):
    for ty in range(4):
        for tx in range(4):
            for r in range(8):
                for c in range(0, 8, 2):
                    y, x = fr * 32 + ty * 8 + r, tx * 8 + c
                    data.append(int(iix[y, x]) | (int(iix[y, x + 1]) << 4))
open(os.path.join(A7O, str(7 + 2 * SPECIES)), 'wb').write(nitro_file(b'RGCN', version_of(os.path.join(A7, '1299.NCGR')), [(b'RAHC', bytes(hdr) + bytes(data))]))
os.makedirs(os.path.join(OUT, 'eidos', 'tables'), exist_ok=True)
print('icon palette', p, 'error', best[0])
iconimg = Image.new('RGBA', (32, 64))
for y, x in zip(*np.nonzero(iix)):
    iconimg.putpixel((int(x), int(y)), pp[iix[y, x]] + (255,))
iconimg.save(os.path.join(os.path.dirname(OUT.rstrip('/')), 'icon_ingame.png'))
for side, img in stills.items():
    img.save(os.path.join(os.path.dirname(OUT.rstrip('/')), 'still_%s.png' % side))
open(os.path.join(os.path.dirname(OUT.rstrip('/')), 'icon_palette_row.txt'), 'w').write('%d = %d\n' % (SPECIES, p))
print('ok')
