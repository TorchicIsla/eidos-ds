# Readers for the DS graphics files, mirroring eidos engine/g2d/resources.c.
import struct
def u16(d,o): return struct.unpack_from('<H',d,o)[0]
def s16(d,o): return struct.unpack_from('<h',d,o)[0]
def u32(d,o): return struct.unpack_from('<I',d,o)[0]
def s32(d,o): return struct.unpack_from('<i',d,o)[0]
def blocks(d):
    """the generic Nitro file: 16-byte header, then blocks (magic, size)"""
    magic=d[:4]; hsize=u16(d,12); n=u16(d,14); o=hsize; out={}
    for _ in range(n):
        m=d[o:o+4]; sz=u32(d,o+4); out[m]=(o+8, sz-8); o+=sz
    return magic,out
def lz_decompress(d):
    t=d[0]; size=d[1]|(d[2]<<8)|(d[3]<<16); o=4; out=bytearray()
    if t==0x10:
        while len(out)<size:
            flags=d[o]; o+=1
            for b in range(8):
                if len(out)>=size: break
                if flags&(0x80>>b):
                    x=(d[o]<<8)|d[o+1]; o+=2; n=(x>>12)+3; disp=(x&0xFFF)+1
                    for _ in range(n): out.append(out[-disp])
                else: out.append(d[o]); o+=1
        return bytes(out)
    if t==0x11:
        while len(out)<size:
            flags=d[o]; o+=1
            for b in range(8):
                if len(out)>=size: break
                if flags&(0x80>>b):
                    a=d[o]; ind=a>>4
                    if ind==0: n=(((a&0xF)<<4)|(d[o+1]>>4))+0x11; disp=(((d[o+1]&0xF)<<8)|d[o+2])+1; o+=3
                    elif ind==1: n=(((a&0xF)<<12)|(d[o+1]<<4)|(d[o+2]>>4))+0x111; disp=(((d[o+2]&0xF)<<8)|d[o+3])+1; o+=4
                    else: n=ind+1; disp=(((a&0xF)<<8)|d[o+1])+1; o+=2
                    for _ in range(n): out.append(out[-disp])
                else: out.append(d[o]); o+=1
        return bytes(out)
    raise ValueError('compression %x'%t)
def load(path):
    d=open(path,'rb').read()
    if d[:1] in (b'\x10',b'\x11') and d[1:4]!=b'\x00\x00\x00': d=lz_decompress(d)
    return d
OBJW=[[8,16,32,64],[16,32,32,64],[8,8,16,32]]
OBJH=[[8,16,32,64],[8,8,16,32],[16,32,32,64]]
def ncer(d):
    _,b=blocks(d); o,sz=b[b'KBEC']; body=d[o:o+sz]
    n=u16(body,0); typ=u16(body,2); cofs=u32(body,4); mapping=u32(body,8)
    stride=16 if typ==1 else 8; oarr=cofs+n*stride; cells=[]
    for i in range(n):
        c=cofs+i*stride; no=u16(body,c); attr=u16(body,c+2); oo=u32(body,c+4)
        bbox=struct.unpack_from('<4h',body,c+8) if typ==1 else None
        oams=[]
        for j in range(no):
            a0,a1,a2=struct.unpack_from('<3H',body,oarr+oo+6*j)
            y=a0&0xFF; y=y-256 if y>=128 else y; x=a1&0x1FF; x=x-512 if x>=256 else x
            sh=(a0>>14)&3; si=(a1>>14)&3
            oams.append(dict(x=x,y=y,w=OBJW[sh][si],h=OBJH[sh][si],tile=a2&0x3FF,pal=(a2>>12)&0xF,a0=a0,a1=a1,a2=a2))
        cells.append(dict(attr=attr,bbox=bbox,oams=oams))
    return dict(typ=typ,mapping=mapping,cells=cells,body=body,extra=[k for k in b if k!=b'KBEC'])
def abnk(d,magic):
    _,b=blocks(d); o,sz=b[b'KNBA']; body=d[o:o+sz]
    ns=u16(body,0); nf=u16(body,2); so=u32(body,4); fo=u32(body,8); fdo=u32(body,12); seqs=[]
    for i in range(ns):
        p=so+16*i; n=u16(body,p); ls=u16(body,p+2); at=u32(body,p+4); pm=u32(body,p+8); fofs=u32(body,p+12)
        frames=[]
        for f in range(n):
            e=fo+fofs+8*f; dofs=u32(body,e); dur=u16(body,e+4); base=fdo+dofs; et=at&0xFF
            if et==0: fr=dict(idx=u16(body,base))
            elif et==1: fr=dict(idx=u16(body,base),rot=u16(body,base+2),sx=s32(body,base+4),sy=s32(body,base+8),px=s16(body,base+12),py=s16(body,base+14))
            else: fr=dict(idx=u16(body,base),px=s16(body,base+4),py=s16(body,base+6))
            fr['dur']=dur; frames.append(fr)
        seqs.append(dict(loop=ls,atype=at,mode=pm,frames=frames))
    return dict(seqs=seqs,nframes=nf,body=body,blocks=list(b))
def nmcr(d):
    _,b=blocks(d); o,sz=b[b'KBCM']; body=d[o:o+sz]
    n=u16(body,0); sig=u16(body,2); mc=u32(body,4); na=u32(body,8); groups=[]
    for i in range(n):
        dsc=mc+8*i; nn=u16(body,dsc); nca=u16(body,dsc+2); off=u32(body,dsc+4); nodes=[]
        for j in range(nn):
            p=na+off+8*j; nodes.append(dict(seq=u16(body,p),x=s16(body,p+2),y=s16(body,p+4),attr=body[p+6],slot=body[p+7]))
        groups.append(dict(ncellanims=nca,nodes=nodes))
    return dict(sig=sig,groups=groups,body=body)
def nclr(d):
    _,b=blocks(d); o,sz=b[b'TTLP']; body=d[o:o+sz]
    depth=u32(body,0); dsz=u32(body,8); dofs=u32(body,12); pal=[]
    for i in range(dsz//2):
        c=u16(body,dofs+2*i); pal.append(((c&31)*255//31,((c>>5)&31)*255//31,((c>>10)&31)*255//31))
    return dict(depth=depth,pal=pal,raw=body)
def ncgr(d):
    _,b=blocks(d); o,sz=b[b'RAHC']; body=d[o:o+sz]
    h=u16(body,0); w=u16(body,2); depth=u32(body,4); mapping=u32(body,8); tiled=u32(body,12); dsz=u32(body,16); dofs=u32(body,20)
    return dict(h=h,w=w,depth=depth,mapping=mapping,tiled=tiled,data=body[dofs:dofs+dsz],hdr=body[:24],blocks=list(b))
