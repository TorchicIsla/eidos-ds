# Holon's map sprite facing the player (64x64): one half drawn, the other
# mirrored, so it stands square to the camera like BW's map legendaries.
# Wings come from the side map sprite (ow3_00.png); head, chest and legs
# are drawn here in Holon's palette.
import numpy as np
from PIL import Image
OUT=(8,8,10); D1=(38,39,51); D2=(51,52,66); D3=(65,66,83); G1=(115,116,135); G2=(154,156,175)
G3=(178,180,197); G4=(208,209,223); WH=(248,247,249); BL1=(125,188,241); BL2=(163,212,251); YE=(255,206,71)
W=H=64; C=np.zeros((H,W,4),np.uint8)
def px(x,y,c):
    if 0<=x<W and 0<=y<H: C[y,x,:3]=c; C[y,x,3]=255
def rows(x0,y0,art,pal):
    """draw a block given as strings, one char per pixel ('.' transparent)"""
    for dy,r in enumerate(art):
        for dx,ch in enumerate(r):
            if ch!='.': px(x0+dx,y0+dy,pal[ch])
P={'o':OUT,'1':D1,'2':D2,'3':D3,'g':G1,'h':G2,'i':G3,'j':G4,'w':WH,'b':BL1,'c':BL2,'y':YE}
side=np.array(Image.open('ow3_00.png').convert('RGBA'))
# --- wings: the side sprite's big wing (its upper right), as the right wing; mirrored for the left
ys,xs=np.nonzero(side[...,3]>0)
wing=side[4:30,33:63].copy()
wing[...,3][(wing[...,:3]==OUT).all(-1)]=0      # its outline: redrawn round the whole
def paste(a,x0,y0,flip=False):
    a=a[:,::-1] if flip else a
    for y in range(a.shape[0]):
        for x in range(a.shape[1]):
            if a[y,x,3]: px(x0+x,y0+y,tuple(int(v) for v in a[y,x,:3]))
wim=Image.fromarray(wing).rotate(18,resample=Image.NEAREST,expand=True)
wing_r=np.array(wim); paste(wing_r,33,0); paste(wing_r,1,0,flip=True)
# --- the left half of the body (x 16..31), mirrored after
HALF=[
"............c.wc",   # 6   crest
"...........cb.wb",   # 7
"........w..wcwww",   # 8   mane spikes
".......ww.wwwwww",   # 9
"......wwwwwjwwjw",   # 10
".....w.wwwjj2222",   # 11  the face plate
"....ww.wwj223333",   # 12
"....wwwwj2oo3333",   # 13
"...wwwwjj2oy3333",   # 14  the eye
"....wwjjj22o3333",   # 15
".....wjji2223333",   # 16
"......jii2223333",   # 17
".......i.2222333",   # 18  the snout
"..........222333",   # 19
"..........o22233",   # 20
"...........o2222",   # 21  the jaw
"........w...ooo2",   # 22
".......wwjw.wwww",   # 23  the ruff
"......wwjjwwwwjw",   # 24
"......wjjiiwwjjw",   # 25
".......2iii2wjjw",   # 26
".......22ii22wjw",   # 27  the chest, fur down the middle
".......2233332ww",   # 28
".......2233g332w",   # 29
"......w223gg332w",   # 30
"......ww23333322",   # 31
".....www2333332.",   # 32
".....wwj22233...",   # 33  the haunch fur
".....wj..w22....",   # 34
"......j..w22....",   # 35  the fore leg
".........222....",   # 36
".........223....",   # 37
".........223....",   # 38
"........2233....",   # 39
"........223b....",   # 40  the blue knee mark
"........2233....",   # 41
"........2223....",   # 42
"........2223....",   # 43
"........2223....",   # 44
".......22223....",   # 45
".......2.2.2....",   # 46  claws
".......j.j.j....",   # 47
]
rows(16,10,HALF,P)
# mirror the left half onto the right (the body only: x 16..31 -> 47..32)
for y in range(10,10+len(HALF)):
    for x in range(16,32):
        if C[y,x,3]: C[y,47-(x-16)]=C[y,x]
# the hind legs, behind and wider, one step darker
HIND=[
"..1222.",
"..1222.",
".11222.",
".11223.",
".1122..",
".112...",
"1.1.1..",
"g.g.g..",
]
for dy,r in enumerate(HIND):
    for dx,ch in enumerate(r):
        if ch!='.':
            for x in (17+dx, 46-dx):
                if not C[48+dy,x,3]: px(x,48+dy,P[ch])
# the tail: off to the right behind the leg, its feathered tip
TAIL=[
"......wcw",
".....wbww",
"....wwjw.",
"...wjw...",
"..222....",
".222.....",
"222......",
]
for dy,r in enumerate(TAIL):
    for dx,ch in enumerate(r):
        if ch!='.' and not C[34+dy,46+dx,3]: px(46+dx,34+dy,P[ch])
# one clean outline round the whole
al=C[...,3]>0; pa=np.pad(al,1); o=np.zeros_like(al)
for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)): o|=pa[1+dy:1+dy+H,1+dx:1+dx+W]
C[o&~al]=OUT+(255,)
Image.fromarray(C).save('ow_front.png')
side_im=Image.open('ow3_00.png'); front_im=Image.fromarray(C)
cmp_=Image.new('RGBA',(64*2+12,68),(230,230,236,255)); cmp_.alpha_composite(side_im,(4,2)); cmp_.alpha_composite(front_im,(72,2))
cmp_.resize((cmp_.width*6,cmp_.height*6),Image.NEAREST).convert('RGB').save('/home/claude/out/holon_overworld_front.png')
