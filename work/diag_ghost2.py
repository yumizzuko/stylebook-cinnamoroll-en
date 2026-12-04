import os, sys, collections
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(ROOT,'tools'))
import patch_art, ndspy.rom
rom=ndspy.rom.NintendoDSRom(open(os.path.join(ROOT,'Style Book - Cinnamoroll (Japan).nds'),'rb').read())
lut={n.lower():i for i,n in enumerate(rom.filenames.files)}
sp=patch_art.SpriteSet(bytes(rom.files[lut['i_10.ncer']]),bytes(rom.files[lut['i_10.ncgr']]),bytes(rom.files[lut['i_10.nclr']]))
cols=sp.nclr.palette(0,sp.bpp)
for ci in range(4):
    w,h,idx,ref=sp.canvas(ci); cx,cy=w//2,h//2
    hist=collections.Counter()
    for y in range(h):
        for x in range(w):
            if (x-cx)**2+(y-cy)**2<=27*27: hist[idx[y][x]]+=1
    print('cell',ci,{ (k,tuple(cols[k])):n for k,n in hist.most_common()})
    # row-by-row map of indices in the label band
    for y in range(cy-13,cy+14):
        print(str(y).rjust(2), ''.join('%X'%idx[y][x] for x in range(cx-30,cx+31)))
    print()
