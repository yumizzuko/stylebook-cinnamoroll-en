"""Find other copies of the クリア/こうほ label tiles anywhere in the ROM.

Shapes are compared as binary masks, so a greyed copy with different palette
indices still matches.
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import patch_art, ndspy.rom
from nitro2d import NCGR

rom = ndspy.rom.NintendoDSRom(open(os.path.join(HERE, '..', 'Style Book - Cinnamoroll (Japan).nds'), 'rb').read())
lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}
sp = patch_art.SpriteSet(bytes(rom.files[lut['nyu_02.ncer']]),
                         bytes(rom.files[lut['nyu_02.ncgr']]),
                         bytes(rom.files[lut['nyu_02.nclr']]))

def mask(tile):
    return tuple(1 if v else 0 for v in tile)

wanted = {}
for cell in (4, 5):
    objs = sp.objects(cell)
    t0 = objs[0]['tile']
    t1 = max(o['tile'] + (o['w'] // 8) * (o['h'] // 8) for o in objs)
    for ti in range(t0, t1):
        m = mask(sp.tiles[ti])
        ink = sum(m)
        if 8 <= ink <= 60:
            wanted.setdefault(m, []).append((cell, ti))

print(f'{len(wanted)} distinct label glyph tiles from nyu_02 cells 4/5')

hits = []
for idx, name in enumerate(rom.filenames.files):
    if not name.lower().endswith('.ncgr'):
        continue
    try:
        g = NCGR(bytes(rom.files[idx]))
    except Exception:
        continue
    for ti, tile in enumerate(g.tiles):
        m = mask(tile)
        if m in wanted:
            hits.append((name, ti, m))
print(f'{len(hits)} matching tiles in other NCGRs')
byfile = {}
for name, ti, m in hits:
    byfile.setdefault(name, []).append(ti)
for name, tis in byfile.items():
    print(f'  {name}: {len(tis)} tiles {tis[:20]}')
