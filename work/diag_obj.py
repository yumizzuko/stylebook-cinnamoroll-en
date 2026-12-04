import os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(ROOT,'tools'))
import patch_art, ndspy.rom
from PIL import Image
for tag,path in (('orig','Style Book - Cinnamoroll (Japan).nds'),('demo','stylebook_en_demo.nds')):
    rom=ndspy.rom.NintendoDSRom(open(os.path.join(ROOT,path),'rb').read())
    lut={n.lower():i for i,n in enumerate(rom.filenames.files)}
    sp=patch_art.SpriteSet(bytes(rom.files[lut['i_10.ncer']]),bytes(rom.files[lut['i_10.ncgr']]),bytes(rom.files[lut['i_10.nclr']]))
    cols=sp.colours_safe(0)
    print(tag,'cell0 objs',sp.objects(0))
    for ci in (2,):
        objs=sp.objects(ci)
        for k,o in enumerate(objs[:2]):
            im=Image.new('RGBA',(o['w'],o['h']),(0,0,0,0)); px=im.load(); tw=o['w']//8
            for ty in range(o['h']//8):
                for tx in range(tw):
                    tile=sp.tiles[o['tile']+ty*tw+tx]
                    for yy in range(8):
                        for xx in range(8):
                            sx=7-xx if o['fx'] else xx; sy=7-yy if o['fy'] else yy
                            v=tile[sy*8+sx]
                            if v: px[tx*8+xx,ty*8+yy]=cols[v]+(255,)
            im.resize((o['w']*8,o['h']*8),Image.NEAREST).save(os.path.join(HERE,'strings_report','views',f'{tag}_c2_obj{k}.png'))
            print(' wrote',tag,'obj',k,o['w'],o['h'],'tile',o['tile'])
