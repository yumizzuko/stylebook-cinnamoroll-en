import sys, os, struct
sys.path.insert(0,'tools'); sys.path.insert(0,'work')
import ndspy.rom, patch_art, paint
from PIL import Image

ORIG="Style Book - Cinnamoroll (Japan).nds"
BUILT="work/out/stylebook_en_demo.nds"
ro=ndspy.rom.NintendoDSRom(open(ORIG,'rb').read())
rb=ndspy.rom.NintendoDSRom(open(BUILT,'rb').read())
def lut(r): 
    d={}
    for i,n in enumerate(r.filenames.files): d.setdefault(n.lower(),i)
    return d
lo,lb=lut(ro),lut(rb)
def sp(r,l,name):
    k=name+'.ncer'
    return patch_art.SpriteSet(bytes(r.files[l[name+'.ncer']]),bytes(r.files[l[name+'.ncgr']]),bytes(r.files[l[name+'.nclr']]))

# ---- i_10 diff on cells 2/3
for cell in (2,3):
    so=sp(ro,lo,'i_10'); sb=sp(rb,lb,'i_10')
    wo,ho,io,_=so.canvas(cell); wb,hb,ib,_=sb.canvas(cell)
    print(f"i_10 cell{cell} canvas {wo}x{ho} vs {wb}x{hb}")
    pairs={}
    diffs=[]
    for y in range(min(ho,hb)):
        for x in range(min(wo,wb)):
            if io[y][x]!=ib[y][x]:
                pairs[(io[y][x],ib[y][x])]=pairs.get((io[y][x],ib[y][x]),0)+1
                diffs.append((x,y))
    print(" index pairs",pairs)
    if diffs:
        xs=[d[0] for d in diffs]; ys=[d[1] for d in diffs]
        print(" diff bbox",min(xs),min(ys),max(xs),max(ys))
    # ascii of built canvas middle band
    cols=so.nclr.palette(0,so.bpp)
    def ch(i):
        r,g,b=cols[i][:3]
        return ' ' if i==0 else ('.' if r+g+b>690 else ('#' if r+g+b<200 else '+'))
    print(" built:")
    for y in range(0,hb,1):
        print('  '+''.join(ch(ib[y][x]) for x in range(wb)))
    print(" orig:")
    for y in range(0,ho,1):
        print('  '+''.join(ch(io[y][x]) for x in range(wo)))
