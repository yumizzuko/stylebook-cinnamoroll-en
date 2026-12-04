import os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(ROOT,'tools'))
import patch_art, ndspy.rom
from PIL import Image
ROM=os.path.join(ROOT,'stylebook_en_demo.nds')
OUT=os.path.join(HERE,'strings_report','views')
rom=ndspy.rom.NintendoDSRom(open(ROM,'rb').read())
lut={n.lower():i for i,n in enumerate(rom.filenames.files)}
def render(base, cells, z=8):
    sp=patch_art.SpriteSet(bytes(rom.files[lut[base+'.ncer']]),bytes(rom.files[lut[base+'.ncgr']]),bytes(rom.files[lut[base+'.nclr']]))
    cols=sp.colours_safe(0)
    for ci in cells:
        objs=sp.objects(ci); minx=min(o['x'] for o in objs); miny=min(o['y'] for o in objs)
        W=max(o['x']+o['w'] for o in objs)-minx; H=max(o['y']+o['h'] for o in objs)-miny
        im=Image.new('RGBA',(W,H),(255,255,255,255)); px=im.load()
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
        im.resize((W*z,H*z),Image.NEAREST).save(os.path.join(OUT,f'built_{base}_c{ci}.png'))
        print(base,ci,W,H)
render('i_10',(0,1,2,3))
render('nyu_01',(4,15),8)
