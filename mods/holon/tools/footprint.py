"""
footprint.py -- Holon's Pokedex footprint: a/1/6/7 member species+5 (720),
an LZ-compressed NCGR of 8 tiles (4 bits) whose left 16x16 (tiles 0, 1, 4,
5) is the print. The print below replaces Kyurem's (which Holon borrowed);
the file's other half is kept as it is. The same orientation as Kyurem's:
the pad above, the toes below.

Usage: python3 footprint.py <member file in> <member file out> [preview.png]
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nitro import load, blocks

PRINT = [
    "................",
    ".....######.....",
    "....########....",
    "...##########...",
    "...##########...",
    "....########....",
    ".....######.....",
    "................",
    "..##...##...##..",
    ".###..####..###.",
    ".###..####..###.",
    ".###..####..###.",
    "..##...##...##..",
    "..#....##....#..",
    ".#.....#......#.",
    "................",
]

def lz11_literal(d):
    out = bytearray([0x11, len(d) & 255, (len(d) >> 8) & 255, (len(d) >> 16) & 255])
    for i in range(0, len(d), 8):
        out.append(0); out += d[i:i + 8]
    while len(out) % 4:
        out.append(0)
    return bytes(out)

src, dst = sys.argv[1], sys.argv[2]
d = bytearray(load(src))
_, b = blocks(bytes(d))
o, _ = b[b'RAHC']
dofs = o + struct.unpack_from('<I', d, o + 20)[0]
ink = max(d[dofs + i] & 15 for i in range(32))           # the colour Kyurem's print uses
assert len(PRINT) == 16 and all(len(r) == 16 for r in PRINT)
for ty in range(2):
    for tx in range(2):
        t = (0, 1, 4, 5)[ty * 2 + tx]
        for r in range(8):
            for c in range(0, 8, 2):
                row = PRINT[ty * 8 + r]
                lo = ink if row[tx * 8 + c] == '#' else 0
                hi = ink if row[tx * 8 + c + 1] == '#' else 0
                d[dofs + t * 32 + r * 4 + c // 2] = lo | (hi << 4)
open(dst, 'wb').write(lz11_literal(bytes(d)))
if len(sys.argv) > 3:
    from PIL import Image, ImageDraw
    old = load(src)
    def grid(data):
        return [[(data[dofs + (0, 1, 4, 5)[(y // 8) * 2 + x // 8] * 32 + (y % 8) * 4 + (x % 8) // 2] >> (4 * (x & 1))) & 15
                 for x in range(16)] for y in range(16)]
    im = Image.new('RGB', (2 * 16 + 6, 16 + 4), (232, 224, 200))
    for k, g in enumerate((grid(old), grid(bytes(d)))):
        for y in range(16):
            for x in range(16):
                if g[y][x]: im.putpixel((2 + k * 20 + x, 2 + y), (40, 36, 32))
    im = im.resize((im.width * 12, im.height * 12), Image.NEAREST)
    dr = ImageDraw.Draw(im); dr.text((8, 4), 'Kyurem (now)', fill=(0, 0, 0)); dr.text((248, 4), 'Holon', fill=(0, 0, 0))
    im.save(sys.argv[3])
print('ink', ink, 'ok')
