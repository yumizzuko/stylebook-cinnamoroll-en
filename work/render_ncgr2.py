import struct, sys
from PIL import Image
def palette(d):
    depth=struct.unpack_from('<H',d,0x18)[0]
    n=256
    out=[]
    for i in range(n):
        try: c,=struct.unpack_from('<H',d,0x28+2*i)
        except: out.append((255,0,255)); continue
        out.append((((c&0x1F)<<3)|((c&0x1F)>>2), (((c>>5)&0x1F)<<3)|(((c>>5)&0x1F)>>2), (((c>>10)&0x1F)<<3)|(((c>>10)&0x1F)>>2)))
    return out
def render(g,c,out):
    gd=open(g,'rb').read(); cd=open(c,'rb').read()
    cols=palette(cd)
    depth=gd[0x1C]
    bpp = 4 if depth==3 else 8
    ntiles=(len(gd)-0x28)//(32 if bpp==4 else 64)
    per_row=24
    rows=(ntiles+per_row-1)//per_row
    im=Image.new("RGB",(per_row*8, rows*8),(255,0,255)); px=im.load()
    for t in range(ntiles):
        tx=(t%per_row)*8; ty=(t//per_row)*8
        if bpp==4:
            base=0x28+t*32
            for y in range(8):
                for x in range(8):
                    b=gd[base+(y*8+x)//2]
                    v=(b&0xF) if x%2==0 else (b>>4)
                    px[tx+x,ty+y]=cols[v]
        else:
            base=0x28+t*64
            for y in range(8):
                for x in range(8):
                    px[tx+x,ty+y]=cols[gd[base+y*8+x]]
    im=im.resize((im.width*2,im.height*2),Image.NEAREST)
    im.save(out); return ntiles,bpp
for n in ("title3","title4","t_i_01","t_i_02","tmicon01","title","title2"):
    print(n, render(f"work/strings_report/files/{n}.NCGR", f"work/strings_report/files/{n}.NCLR", f"work/strings_report/renders/{n}.png"))
