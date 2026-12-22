import struct,sys
def members(d):
    assert d[:4]==b'NARC'
    o=16; out=[]
    assert d[o:o+4]==b'BTAF'; sz=struct.unpack_from('<I',d,o+4)[0]; n=struct.unpack_from('<I',d,o+8)[0]
    ents=[struct.unpack_from('<II',d,o+12+8*i) for i in range(n)]
    o+=sz; assert d[o:o+4]==b'BTNF'; o+=struct.unpack_from('<I',d,o+4)[0]
    assert d[o:o+4]==b'GMIF'; base=o+8
    return [d[base+a:base+b] for a,b in ents]
if __name__=='__main__':
    for p in sys.argv[1:]:
        m=members(open(p,'rb').read())
        print(p,len(m),'members')
