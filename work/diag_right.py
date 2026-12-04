import os, sys, collections
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(ROOT,'tools'))
import patch_art, ndspy.rom
rom=ndspy.rom.NintendoDSRom(open(os.path.join(ROOT,'stylebook_en_demo.nds'),'rb').read())
lut={n.lower():i for i,n in enumerate(rom.filenames.files)}
sp=patch_art.SpriteSet(bytes(rom.files[lut['i_10.ncer']]),bytes(rom.files[lut['i_10.ncgr']]),bytes(rom.files[lut['i_10.nclr']]))
cols=sp.nclr.palette(0,sp.bpp)
print('objs cell2:', sp.objects(2))
w,h,idx,ref=sp.canvas(2, front_first=True)
cx,cy=w//2,h//2
for y in range(cy-16,cy+17):
    line=''
    for x in range(cx-32,cx+33):
        v=idx[y][x]
        if v==7: line+='.'
        elif v==0: line+=' '
        else: line+='%X'%v
    print('%2d'%y,line)
print()
cnt=collections.Counter()
lay=collections.Counter()
for y in range(h):
    for x in range(w):
        if (x-cx)**2+(y-cy)**2>32*32: continue
        v=idx[y][x]
        if v in (0,7): continue
        cnt[v]+=1
        tiles=set(t for t,sx,sy in ref[y][x])
        lay[tuple(sorted(tiles))]+=1
print('colours inside r32:',[(k,tuple(cols[k]),n) for k,n in cnt.most_common()])
print('covering tiles:',lay.most_common(6))
