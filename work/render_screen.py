import struct, sys
from PIL import Image

def palette(path):
    d=open(path,'rb').read()
    depth=struct.unpack_from('<H',d,0x18)[0]
    n=256 if depth==3 else 256
    out=[]
    for i in range(n):
        try: c,=struct.unpack_from('<H',d,0x28+2*i)
        except: out.append((0,0,0)); continue
        out.append((((c&0x1F)<<3)|((c&0x1F)>>2), (((c>>5)&0x1F)<<3)|(((c>>5)&0x1F)>>2), (((c>>10)&0x1F)<<3)|(((c>>10)&0x1F)>>2)))
    return out

def tiles(path):
    d=open(path,'rb').read()
    return d[0x28:]

def screen(ncgr, nclr, nscr, out, scale=2):
    cols=palette(nclr); tg=tiles(ncgr); tm=open(nscr,'rb').read()
    W,H=256,192
    im=Image.new("RGB",(W,H),(255,0,255)); px=im.load()
    for ty in range(24):
        for tx in range(32):
            e,=struct.unpack_from('<H',tm,0x24+2*(ty*32+tx))
            tid=e&0x3FF; fx=(e>>10)&1; fy=(e>>11)&1; pal=(e>>12)&0xF
            base=tid*32
            if base+32>len(tg): continue
            for y in range(8):
                for x in range(8):
                    b=tg[base+(y*8+x)//2]
                    v=(b&0xF) if x%2==0 else (b>>4)
                    cx = 7-x if fx else x
                    cy = 7-y if fy else y
                    px[tx*8+cx, ty*8+cy] = cols[pal*16+v]
    im=im.resize((W*scale,H*scale),Image.NEAREST)
    im.save(out)
    return out

if __name__=="__main__":
    print(screen(*sys.argv[1:5], scale=int(sys.argv[5]) if len(sys.argv)>5 else 2))
