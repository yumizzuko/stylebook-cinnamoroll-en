import os, sys, collections
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(ROOT,'tools'))
import patch_art, ndspy.rom
rom=ndspy.rom.NintendoDSRom(open(os.path.join(ROOT,'Style Book - Cinnamoroll (Japan).nds'),'rb').read())
lut={n.lower():i for i,n in enumerate(rom.filenames.files)}
sp=patch_art.SpriteSet(bytes(rom.files[lut['i_10.ncer']]),bytes(rom.files[lut['i_10.ncgr']]),bytes(rom.files[lut['i_10.nclr']]))
cols=sp.nclr.palette(0,sp.bpp)
BG={0:7,1:8}
for ci in (0,1):
    w,h,idx,ref=sp.canvas(ci); cx,cy=w//2,h//2
    bg=BG[ci]
    print('cell',ci,'bg',bg,tuple(cols[bg]))
    for y in range(0,h):
        line=''
        for x in range(0,w):
            v=idx[y][x]
            r=((x-cx)**2+(y-cy)**2)**0.5
            if v==0: line+=' '
            elif v==bg: line+='.'
            elif v==15: line+='W'
            elif round(r)>0 and cols[v][0]-cols[v][1]>25: line+='P'
            else: line+='o'
        print('%2d'%y, line)
    print()
    # modal colour per radius
    for r in range(0,31):
        cnt=collections.Counter()
        for y in range(h):
            for x in range(w):
                if abs(((x-cx)**2+(y-cy)**2)**0.5 - r) < 0.5: cnt[idx[y][x]]+=1
        print(' r=%2d'%r, [(k,n) for k,n in cnt.most_common(3)])
    print('----')
