"""
eye.py -- Holon's eye in the idle frames (eidos/sprites/715_*.tex) and the
frame-0 textures (a/0/0/4 +2 and +11), in the sprite's palette indices.

The eye is the dark eye the blink frames had, one pixel wider toward the
snout, with a yellow pupil and a light pixel. The blink, the BW way: a
short shut-eye beat (frames 3 and 4, once a loop; sprite_frames.txt's
eyes=3,3 holds it while asleep), the eye shut to its lower lid line.

The back is the front mirrored, so its eye is placed mirrored. The anchor
is the old eye's lower-left yellow pixel in each frame (it moves with the
head); the blink frames take the frame before's.

Usage: python3 eye.py <mod folder>
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nitro import load, blocks
import struct

MOD = sys.argv[1]
FW, FH, TW, TH, FB = 153, 119, 256, 128, 16384
BLK, YEL, G4, WH = 1, 10, 14, 15
OPEN = {(0, 0): BLK, (1, 0): BLK, (2, -1): BLK, (2, -2): BLK, (-1, -1): BLK,
        (0, -1): YEL, (1, -1): G4}
SHUT = {(0, 0): BLK, (1, 0): BLK, (2, -1): BLK,
        (2, -2): WH, (1, -1): WH, (0, -1): WH, (-1, -1): G4}
BLINK = (3, 4)

def unpack(b):
    px = bytearray(TW * TH)
    for i, v in enumerate(b):
        px[2 * i] = v & 15; px[2 * i + 1] = v >> 4
    return px

def pack(px):
    return bytes(px[2 * i] | (px[2 * i + 1] << 4) for i in range(len(px) // 2))

def redo(tex_path, mirror):
    data = open(tex_path, 'rb').read()
    frames = [unpack(data[k * FB:(k + 1) * FB]) for k in range(len(data) // FB)]
    X = (lambda x: FW - 1 - x) if mirror else (lambda x: x)
    anchors = {}
    for k, px in enumerate(frames):
        pts = [(X(x), y) for y in range(FH) for x in range(FW) if px[y * TW + x] == YEL]
        if pts:
            anchors[k] = (min(p[0] for p in pts), max(p[1] for p in pts))
    for k, px in enumerate(frames):
        ax, ay = anchors.get(k) or anchors[max(j for j in anchors if j < k)]
        for (dx, dy), v in (SHUT if k in BLINK else OPEN).items():
            px[(ay + dy) * TW + X(ax + dx)] = v
    out = b''.join(pack(px) for px in frames)
    open(tex_path, 'wb').write(out)
    return out[:FB], len(frames), anchors

def lz11_literal(d):
    out = bytearray([0x11, len(d) & 255, (len(d) >> 8) & 255, (len(d) >> 16) & 255])
    for i in range(0, len(d), 8):
        out.append(0); out += d[i:i + 8]
    while len(out) % 4:
        out.append(0)
    return bytes(out)

def set_texture(member, frame0):
    """the member's texture data replaced by frame 0, its headers as they are"""
    d = bytearray(load(member))
    _, b = blocks(bytes(d))
    o, _ = b[b'RAHC']
    dofs = struct.unpack_from('<I', d, o + 20)[0]
    assert struct.unpack_from('<I', d, o + 16)[0] == FB
    d[o + dofs:o + dofs + FB] = frame0
    open(member, 'wb').write(lz11_literal(bytes(d)))

A4 = os.path.join(MOD, 'a', '0', '0', '4')
for side, mirror, tex_member in (('front', False, 14302), ('back', True, 14311)):
    f0, n, anch = redo(os.path.join(MOD, 'eidos', 'sprites', '715_%s.tex' % side), mirror)
    set_texture(os.path.join(A4, str(tex_member)), f0)
    print(side, n, 'frames, eye rows', sorted(set(a[1] for a in anch.values())))
