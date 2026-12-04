import struct, sys
from PIL import Image

def load_nclr(data):
    depth = struct.unpack_from('<H', data, 0x18)[0]
    ncol = 16 if depth == 3 else 256
    cols=[]
    for i in range(ncol):
        c, = struct.unpack_from('<H', data, 0x28+2*i)
        r=(c&0x1F)*255//31; g=((c>>5)&0x1F)*255//31; b=((c>>10)&0x1F)*255//31
        cols.append((r,g,b))
    return cols

def load_tiles(data):
    h, w = struct.unpack_from('<HH', data, 0x18)
    depth = data[0x1C]
    return w, h, 0x28, depth

def render(ncgr, nclr, out, per_row=16, scale=4):
    g=open(ncgr,'rb').read(); p=open(nclr,'rb').read()
    cols=load_nclr(p)
    w,h,tofs,depth = load_tiles(g)
    if depth != 3:
        raise SystemExit(f"depth {depth} unsupported")
    ntiles=(len(g)-tofs)//32
    rows=(ntiles+per_row-1)//per_row
    im=Image.new("RGB",(per_row*8,rows*8),(255,0,255))
    px=im.load()
    for t in range(ntiles):
        tx=(t%per_row)*8; ty=(t//per_row)*8
        base=tofs+t*32
        for y in range(8):
            for x in range(8):
                byte=g[base+(y*8+x)//2]
                v=(byte&0xF) if x%2==0 else (byte>>4)
                px[tx+x,ty+y]=cols[v] if v<len(cols) else (255,0,255)
    im=im.resize((im.width*scale,im.height*scale),Image.NEAREST)
    im.save(out)
    return ntiles,(w,h)

if __name__=="__main__":
    print(render(sys.argv[1],sys.argv[2],sys.argv[3],per_row=int(sys.argv[4]) if len(sys.argv)>4 else 16,
                 scale=int(sys.argv[5]) if len(sys.argv)>5 else 4))
