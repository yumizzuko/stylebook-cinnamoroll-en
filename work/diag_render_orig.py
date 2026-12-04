import os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(ROOT,'tools'))
import patch_art, ndspy.rom
from PIL import Image
rom=ndspy.rom.NintendoDSRom(open(os.path.join(ROOT,'Style Book - Cinnamoroll (Japan).nds'),'rb').read())
lut={n.lower():i for i,n in enumerate(rom.filenames.files)}
sp=patch_art.SpriteSet(bytes(rom.files[lut['i_10.ncer']]),bytes(rom.files[lut['i_10.ncgr']]),bytes(rom.files[lut['i_10.nclr']]))
for ci in (0,1):
    objs=sp.objects(ci); minx=min(o['x'] for o in objs); miny=min(o['y'] for o in objs)
    W=max(o['x']+o['w'] for o in objs)-minx; H=max(o['y']+o['h'] for o in objs)-miny
    im=Image.new('RGBA',(W,H)); px=im.load()
    for y in range(H):
        for x in range(W): px[x,y]=(255,0,255,255)
    for j in range(len(objs)-1,-1,-1):
        o=objs[j]; tw=o['w']//8
        for ty in range(o['h']//8):
            for tx in range(tw):
                ti=o['tile']+ty*tw+tx
                tile=sp.tiles[ti]
                for yy in range(8):
                    for xx in range(8):
                        sx=7-xx if o['fx'] else xx; sy=7-yy if o['fy'] else yy
                        v=tile[sy*8+sx]
                        if v: px[o['x']-minx+tx*8+xx, o['y']-miny+ty*8+yy]=sp.colours_safe(0)[v]+(255,)
    im.resize((W*8,H*8),Image.NEAREST).save(os.path.join(HERE,'strings_report','views',f'orig_i10_c{ci}.png'))
    print('cell',ci,W,H)
