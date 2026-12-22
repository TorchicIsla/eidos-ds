# Storyboard of Holon's encounter scene, at the DS's 256x192, shown at 3x.
from PIL import Image, ImageDraw, ImageFont
holon = Image.open('ow3_00.png').convert('RGBA')
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 9)
except OSError:
    font = ImageFont.load_default()
def field(with_holon=True, py=120):
    g = Image.new('RGBA', (256, 192), (112, 184, 96, 255)); d = ImageDraw.Draw(g)
    for y in range(0, 192, 16):
        for x in range(0, 256, 16):
            if (x // 16 + y // 16) % 2: d.rectangle((x, y, x + 15, y + 15), fill=(104, 176, 88, 255))
    for x in range(0, 256, 32):                      # trees along the top
        d.ellipse((x - 4, -18, x + 36, 22), fill=(48, 120, 64, 255))
    if with_holon:
        g.alpha_composite(holon, (96, 44))
    d.rectangle((120, py, 135, py + 23), fill=(220, 60, 60, 255), outline=(40, 20, 20, 255))   # the player
    return g
def box(g, text):
    d = ImageDraw.Draw(g)
    d.rounded_rectangle((6, 146, 249, 187), 4, fill=(250, 250, 250, 255), outline=(60, 60, 80, 255), width=2)
    d.multiline_text((14, 152), text, fill=(40, 40, 48, 255), font=font, spacing=3)
    return g
def cap(g, text):
    d = ImageDraw.Draw(g); d.rectangle((0, 0, 256, 12), fill=(0, 0, 0, 170)); d.text((4, 1), text, fill=(255, 255, 255, 255), font=font)
    return g
F = []   # (image, ms)
for py in (150, 140, 130, 120, 112):
    F.append((cap(field(py=py), '1  You walk up to it'), 180))
F.append((cap(box(field(py=112), 'A dragon of white and shadow...\nIt is watching you.'), '2  New intro line (optional)'), 1800))
for k in range(3):
    g = field(py=112); w = Image.new('RGBA', g.size, (255, 255, 255, 255 - k * 80)); g.alpha_composite(w)
    F.append((cap(g, '3  White flash, Holon\'s cry'), 90))
g = field(py=112); off = Image.new('RGBA', g.size); off.alpha_composite(g, (2, 0))
F.append((cap(box(off, 'Gyaaaoooh!'), '3  ...the screen shakes, then its line'), 220))
F.append((cap(box(field(py=112), 'Gyaaaoooh!'), '3  ...the screen shakes, then its line'), 1400))
for k in range(1, 7):
    g = field(py=112); d = ImageDraw.Draw(g); h = k * 16
    d.rectangle((0, 0, 256, h), fill=(0, 0, 0, 255)); d.rectangle((0, 192 - h, 256, 192), fill=(0, 0, 0, 255))
    F.append((cap(g, '4  The legendary battle starts'), 90))
F.append((cap(Image.new('RGBA', (256, 192), (0, 0, 0, 255)), '4  (battle: Holon, level 75)'), 900))
F.append((cap(box(field(False, py=112), 'The Pokemon soared off\ninto the sky.'), '5  If knocked out (caught: nothing said)'), 2000))
frames = [im.resize((768, 576), Image.NEAREST).convert('RGB') for im, _ in F]
frames[0].save('/home/claude/out/holon_scene_storyboard.gif', save_all=True, append_images=frames[1:],
               duration=[ms for _, ms in F], loop=0)
print(len(frames), 'frames')
