import os, sys, collections
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(ROOT,'tools'))
import patch_art, ndspy.rom, paint
for tag, rompath in (('orig', os.path.join(ROOT,'Style Book - Cinnamoroll (Japan).nds')),
                     ('demo', os.path.join(ROOT,'stylebook_en_demo.nds'))):
    rom=ndspy.rom.NintendoDSRom(open(rompath,'rb').read())
    lut={n.lower():i for i,n in enumerate(rom.filenames.files)}
    sp=patch_art.SpriteSet(bytes(rom.files[lut['i_10.ncer']]),bytes(rom.files[lut['i_10.ncgr']]),bytes(rom.files[lut['i_10.nclr']]))
    cols=sp.nclr.palette(0,sp.bpp)
    for ci in range(4):
        w,h,idx,ref=sp.canvas(ci)
        cx,cy=w//2,h//2
        hist=collections.Counter()
        for y in range(max(0,cy-27),min(h,cy+28)):
            for x in range(max(0,cx-27),min(w,cx+28)):
                if (x-cx)**2+(y-cy)**2<=27*27:
                    hist[idx[y][x]]+=1
        print(tag,'cell',ci,(w,h),'tiles',ref)
        for k,n in hist.most_common():
            print('   idx',k,n,tuple(cols[k]))
