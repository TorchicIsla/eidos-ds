# Compose an MCSS sprite the way mcss.c draws it (no rotation/scale), from
# its NCEC (cell quads), NMCR (nodes), NANR (frame 0) and texture.
import sys, struct; sys.path.insert(0,'/home/claude/conv')
from nitro import *
from PIL import Image
def texture_img(data,pal,w=256,h=128):
    im=Image.new('RGBA',(w,h))
    px=im.load()
    for y in range(h):
        for x in range(w):
            b=data[(y*w+x)//2]; v=(b>>4) if x&1 else (b&15)
            if v: px[x,y]=pal[v]+(255,)
    return im
def ncec(d):
    cnt,sx,sy,ox,oy=struct.unpack_from('<IHHhh',d,0); cells=[]
    for i in range(cnt):
        v=struct.unpack_from('<12i',d,12+48*i); cells.append(v)
    return dict(size=(sx,sy),ofs=(ox,oy),cells=cells)
def compose(tex,ncec_,nmcr_,nanr_,group=0,frame=0,W=200,H=160):
    """canvas origin (W/2, H/2) = the sprite's origin; y down on screen"""
    can=Image.new('RGBA',(W,H),(0,0,0,0)); ox,oy=W//2,H//2
    for node in nmcr_['groups'][group]['nodes']:
        fr=nanr_['seqs'][node['seq']]['frames'][frame]
        cell=ncec_['cells'][fr['idx']]
        x,y,w,h,s,t=cell[:6]
        px=node['x']+fr.get('px',0)+x/256.0; py=node['y']+fr.get('py',0)-y/256.0   # y up in the quad, down on screen
        part=tex.crop((s>>12,t>>12,(s>>12)+(w>>12),(t>>12)+(h>>12)))
        lay=Image.new('RGBA',(W,H)); lay.paste(part,(int(round(ox+px)),int(round(oy+py))),part); can.alpha_composite(lay)
    return can
if __name__=='__main__':
    D='/home/claude/rom/x/a004_12920-12939/'
    pal=nclr(load(D+'12938.NCLR'))['pal']
    for tag,(t,c,a,m) in {'front':('12922.dec.NCGR','12928.bin','12925.dec.NANR','12926.NMCR'),'back':('12931.dec.NCGR','12937.bin','12934.dec.NANR','12935.NMCR')}.items():
        tex=texture_img(ncgr(load(D+t))['data'],pal)
        im=compose(tex,ncec(open(D+c,'rb').read()),nmcr(load(D+m)),abnk(load(D+a),b'RNAN'))
        d=im.load()
        for i in range(-48,49): d[100+i,80-48]=(255,0,0,255); d[100+i,80+48]=(255,0,0,255); d[100-48,80+i]=(255,0,0,255); d[100+48,80+i]=(255,0,0,255)
        im.resize((600,480),Image.NEAREST).save('kyu_compose_%s.png'%tag)
