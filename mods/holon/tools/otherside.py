# The back from the front, flipped: the dragon seen from its other side.
# It is two-sided alike, so the mirror is a true view of that side; what has
# to be worked out is what is one-sided in the drawing:
#  - the light: the art is lit from the upper left; mirrored it would come
#    from the upper right, so the lit and shadowed edges are swapped back
#  - the wings: on this side the near wing shows its back (upper) surface,
#    in shadow with a rim of light along the top, as BW's backs do
#  - colours: 12, as BW's backs (fewer than the front's 15)
import sys
from PIL import Image
import numpy as np
from scipy import ndimage as nd
OUT=sys.argv[1]; FRONT=len(sys.argv)>2 and sys.argv[2]=='front'
SRC=np.array(Image.open(OUT+'/mascot_native.png').convert('RGBA'))
H,W=SRC.shape[:2]
a=SRC.copy() if FRONT else SRC[:,::-1].copy()
op=a[...,3]>0
RAMP=[(248,247,249),(254,254,254),(242,242,245),(223,224,233),(208,209,223),(195,199,215),(178,180,197),(154,156,175),(134,135,154),(115,116,135),(97,99,118),(83,84,101),(73,74,91),(65,66,83),(51,52,66),(38,39,51),(24,24,32),(14,14,17),(8,8,10)]
RAMP=sorted(set(RAMP),key=sum,reverse=True)
BL=[(163,212,251),(141,201,249),(125,188,241),(98,154,208)]
IDX={c:i for i,c in enumerate(RAMP)}
def step(c,k):
    c=tuple(int(v) for v in c)
    if c in IDX:
        i=IDX[c]
        if i>=len(RAMP)-3: return c                  # outlines stay
        return RAMP[max(0,min(len(RAMP)-4,i+k))]
    if c in BL: return BL[max(0,min(len(BL)-1,BL.index(c)+(1 if k>0 else -1 if k<0 else 0)))]
    return c
# 1) relight: in the mirror the light comes from the right. A pixel whose
#    right neighbour is lighter in the source sat on a lit (left-facing in the
#    original) plane; swap by stepping each interior pixel toward its
#    left/right counterpart: here, a light step where the original was shaded
#    from the left, a dark step where it was lit from the left.
lum=a[...,:3].astype(int).sum(-1)
L=np.roll(lum,1,1); R=np.roll(lum,-1,1)
inside=op&np.roll(op,1,1)&np.roll(op,-1,1)
lit_from_right=inside&(R>lum+60)&(lum>150)      # in the mirror: a lit edge on the right side of a cluster
lit_from_left=inside&(L>lum+60)&(lum>150)
b=a.copy()
if not FRONT:
    for y,x in zip(*np.nonzero(lit_from_right)): b[y,x,:3]=step(a[y,x,:3],1)
    for y,x in zip(*np.nonzero(lit_from_left)):  b[y,x,:3]=step(a[y,x,:3],-1)
a=b
# 2) the near wing's back surface in shadow, the top 2 px of each column lit
def polymask(pts):
    from PIL import ImageDraw
    m=Image.new('L',(W,H),0); ImageDraw.Draw(m).polygon(pts,fill=255); return np.array(m)>0
_wm=polymask([(84,10),(72,20),(75,27),(78,36),(77,40),(75,44),(70,47),(69,52),(69,56),(70,60),(66,63),(63,66),(80,66),(84,60),(98,57),(100,50),(118,46),(145,46),(145,0),(110,0),(88,8)])
wing=(_wm if FRONT else _wm[:,::-1])&op
top=np.zeros_like(wing)
for x in range(W):
    ys=np.nonzero(wing[:,x])[0]
    if len(ys): top[ys[0]:ys[0]+2,x]=True
for y,x in zip(*np.nonzero(wing&~top)): a[y,x,:3]=step(a[y,x,:3],3)
# 3) the body's back in light shadow too (the dark armour one step down)
body=op&~wing&(a[...,:3].astype(int).sum(-1)<330)&(a[...,:3].astype(int).sum(-1)>60)
for y,x in zip(*np.nonzero(body)): a[y,x,:3]=step(a[y,x,:3],1)
Image.fromarray(a).save(OUT+('/front_F_native.png' if FRONT else '/back_D_native.png')); print('ok')
