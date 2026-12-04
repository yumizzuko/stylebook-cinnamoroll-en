import sys, os
HERE=os.path.abspath('work'); sys.path.insert(0,HERE); sys.path.insert(0,os.path.abspath('tools'))
import ndspy.rom
from nitro2d import NCGR, NCLR, NSCR
from PIL import Image, ImageDraw
rom=ndspy.rom.NintendoDSRom(open("Style Book - Cinnamoroll (Japan).nds",'rb').read())
lut={}
for i,n in enumerate(rom.filenames.files): lut.setdefault(n.lower(),i)
def render(base,pal=0,scale=1):
    k=base.lower()
    g=NCGR(bytes(rom.files[lut[k+'.ncgr']])); cols=NCLR(bytes(rom.files[lut[k+'.nclr']])).palette(pal,g.bpp)
    m=NSCR(bytes(rom.files[lut[k+'.nscr']]))
    W,H=m.width,m.height
    im=Image.new('RGB',(W,H),(255,0,255)); px=im.load()
    for ty in range(H//8):
        for tx in range(W//8):
            i=ty*(W//8)+tx
            if i>=len(m.entries): continue
            e=m.entries[i]; tid=e&0x3FF; fx,fy=(e>>10)&1,(e>>11)&1; ep=(e>>12)&0xF
            if tid>=len(g.tiles): continue
            tile=g.tiles[tid]
            for y in range(8):
                for x in range(8):
                    v=tile[y*8+x]
                    if v==0: continue
                    sx=7-x if fx else x; sy=7-y if fy else y
                    px[tx*8+x,ty*8+y]=cols[v]
    return im
names=[f"pennyu{i:02d}" for i in range(1,25)]+["nyu_bg"]
ims=[(n,render(n).resize((128,128),Image.NEAREST)) for n in names]
cols_=5; cw,chh=140,148
sheet=Image.new('RGB',(cols_*cw,((len(ims)+cols_-1)//cols_)*chh),(20,20,20)); d=ImageDraw.Draw(sheet)
for i,(n,im) in enumerate(ims):
    x=(i%cols_)*cw; y=(i//cols_)*chh
    sheet.paste(im,(x+2,y+14)); d.text((x+2,y+2),n,fill=(255,255,0))
sheet.save("work/strings_report/views/pen_screens.png")
print("saved", sheet.size)
