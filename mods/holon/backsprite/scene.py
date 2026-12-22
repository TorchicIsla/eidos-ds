from PIL import Image, ImageDraw
import sys
def scene(back, back_xy, back_scale, label):
    S=Image.new('RGBA',(256,192),(58,40,88,255)); d=ImageDraw.Draw(S)
    for x in range(0,256,40): d.rectangle((x+8,0,x+22,70),fill=(74,54,110,255))
    d.rectangle((0,70,256,192),fill=(66,46,98,255))
    d.ellipse((126,80,250,112),outline=(214,170,70,255)); d.ellipse((-30,140,250,200),outline=(214,170,70,255))
    f=Image.open('/home/claude/holon-mod/art/front_sheet_153x119x32.png').crop((0,0,153,119))
    f=f.resize((round(153*0.82),round(119*0.82)),Image.NEAREST)
    S.alpha_composite(f,(190-round(76*0.82),96-round(118*0.82)))
    b=back.resize((back.width*back_scale,back.height*back_scale),Image.NEAREST)
    lay=Image.new('RGBA',(256+400,192+400)); lay.alpha_composite(b,(back_xy[0]+200,back_xy[1]+200))
    S.alpha_composite(lay.crop((200,200,456,392)))
    S=S.resize((768,576),Image.NEAREST)
    d=ImageDraw.Draw(S); d.rectangle((0,0,len(label)*7+10,16),fill=(0,0,0,200)); d.text((5,3),label,fill=(255,255,255,255))
    return S
if __name__=='__main__':
    new=Image.open('/home/claude/backv/back_lo.png')
    old=Image.open('/home/claude/holon-mod/art/back_sheet_153x119x32.png').crop((0,0,153,119))
    a=scene(old,(-37+20,192-119+8),1,'Now: flipped front, 1x')
    b=scene(new,(-30,40),2,'Mock-up: back view, BW 2x pixels')
    out=Image.new('RGBA',(768,576*2+12),(20,20,20,255)); out.alpha_composite(a,(0,0)); out.alpha_composite(b,(0,588)); out.convert('RGB').save(sys.argv[1])
