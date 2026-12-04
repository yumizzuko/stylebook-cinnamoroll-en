import os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(ROOT,'tools'))
import patch_art, ndspy.rom
rom=ndspy.rom.NintendoDSRom(open(os.path.join(ROOT,'Style Book - Cinnamoroll (Japan).nds'),'rb').read())
lut={n.lower():i for i,n in enumerate(rom.filenames.files)}
sp=patch_art.SpriteSet(bytes(rom.files[lut['i_10.ncer']]),bytes(rom.files[lut['i_10.ncgr']]),bytes(rom.files[lut['i_10.nclr']]))
for ci,bg in ((0,7),(1,8),(2,7),(3,8)):
    w,h,idx,ref=sp.canvas(ci, front_first=(ci>=2))
    cx,cy=w//2,h//2
    specks=[]
    for y in range(h):
        for x in range(w):
            rr=(x-cx)**2+(y-cy)**2
            if rr<=900 or rr>1089: continue
            v=idx[y][x]
            if v in (0,bg): continue
            if all(idx[y+dy][x+dx]!=v for dy,dx in ((1,0),(-1,0),(0,1),(0,-1))):
                specks.append((x,y,v))
    print('cell',ci,'isolated dots in ring band:',len(specks), specks[:12])
