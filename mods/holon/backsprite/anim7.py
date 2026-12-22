from PIL import Image, ImageDraw
def bg():
    S=Image.new('RGBA',(256,192),(58,40,88,255)); d=ImageDraw.Draw(S)
    for x in range(0,256,40): d.rectangle((x+8,0,x+22,70),fill=(74,54,110,255))
    d.rectangle((0,70,256,192),fill=(66,46,98,255))
    d.ellipse((126,80,250,112),outline=(214,170,70,255)); d.ellipse((-30,140,250,200),outline=(214,170,70,255))
    return S
F=Image.open('/home/claude/holon-mod/art/front_sheet_153x119x32.png')
frames=[]
for i in range(32):
    S=bg()
    f=F.crop((153*i,0,153*i+153,119)); f=f.resize((round(153*0.82),round(119*0.82)),Image.NEAREST)
    S.alpha_composite(f,(190-round(76*0.82),96-round(118*0.82)))
    b=Image.open('f7/b%d.png'%((i+11)%32)).resize((192,192),Image.NEAREST)
    lay=Image.new('RGBA',(656,592)); lay.alpha_composite(b,(200-37,200+27)); S.alpha_composite(lay.crop((200,200,456,392)))
    frames.append(S.resize((768,576),Image.NEAREST).convert('RGB'))
frames[0].save('/home/claude/out/holon_back_v7.png')
frames[0].save('/home/claude/out/holon_back_v7_idle.gif',save_all=True,append_images=frames[1:],duration=67,loop=0)
# the sprite alone, native and 2x, with its silhouette (the guide's test)
import numpy as np
b=Image.open('f7/b0.png'); a=np.array(b); s=np.zeros_like(a); s[...,3]=255; s[a[...,3]>0]=(0,0,0,255); s[a[...,3]==0]=(255,255,255,255)
sheet=Image.new('RGBA',(96*3+96*2+40,96*2+20),(230,230,236,255))
sheet.alpha_composite(Image.fromarray(s).resize((96,96),0),(10,10)); sheet.alpha_composite(b,(10,106))
sheet.alpha_composite(b.resize((192,192),0),(116,10))
sheet.alpha_composite(Image.open('/home/claude/holon-mod/art/front_sheet_153x119x32.png').crop((0,0,153,119)),(318,40))
sheet.resize((sheet.width*2,sheet.height*2),0).convert('RGB').save('/home/claude/out/holon_back_v7_sheet.png')
