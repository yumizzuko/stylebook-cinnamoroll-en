import os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(ROOT,'tools'))
import patch_art, ndspy.rom
from PIL import Image
rom=ndspy.rom.NintendoDSRom(open(os.path.join(ROOT,'stylebook_en_demo.nds'),'rb').read())
lut={n.lower():i for i,n in enumerate(rom.filenames.files)}
sp=patch_art.SpriteSet(bytes(rom.files[lut['i_10.ncer']]),bytes(rom.files[lut['i_10.ncgr']]),bytes(rom.files[lut['i_10.nclr']]))
for ci in (0,1,2,3):
    objs=sp.objects(ci)
    print('cell',ci,'pals',[o['pal'] for o in objs])
    pal=objs[0]['pal'] if objs[0]['pal'] else objs[1]['pal']
    cols=sp.nclr.palette(pal,sp.bpp)
    im=Image.new('RGBA',(80,80),(255,255,255,255)); px=im.load()
    minx=min(o['x'] for o in objs); miny=min(o['y'] for o in objs)
    for j in range(len(objs)-1,-1,-1):
        o=objs[j]; tw=o['w']//8
        for ty in range(o['h']//8):
            for tx in range(tw):
                tile=sp.tiles[o['tile']+ty*tw+tx]
                for yy in range(8):
                    for xx in range(8):
                        sx=7-xx if o['fx'] else xx; sy=7-yy if o['fy'] else yy
                        v=tile[sy*8+sx]
                        if v: px[o['x']-minx+tx*8+xx,o['y']-miny+ty*8+yy]=cols[v]+(255,)
    im.resize((640,640),Image.NEAREST).save(os.path.join(HERE,'strings_report','views',f'pal_i10_c{ci}.png'))
