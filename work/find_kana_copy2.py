"""Find the クリア / こうほ label block anywhere else, as a whole 2x4 tile run."""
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

# cell 4: 48x24 = 6x3 tiles starting at 104; label sits in the middle rows
for cell in (4, 5):
    t0 = sp.objects(cell)[0]['tile']
    print('cell', cell, 'tile grid (6x3) ink counts:')
    for ty in range(3):
        print('   ', [sum(mask(sp.tiles[t0 + ty*6 + tx])) for tx in range(6)])

sigs = {}
for cell in (4, 5):
    t0 = sp.objects(cell)[0]['tile']
    for ty in (1,):     # middle row of tiles holds the glyphs
        run = tuple(mask(sp.tiles[t0 + ty*6 + tx]) for tx in range(6))
        sigs.setdefault(run, []).append((cell, t0 + ty*6))
print(f'{len(sigs)} six-tile glyph rows')

for idx, name in enumerate(rom.filenames.files):
    if not name.lower().endswith('.ncgr'):
        continue
    try:
        g = NCGR(bytes(rom.files[idx]))
    except Exception:
        continue
    tiles = [mask(t) for t in g.tiles]
    for i in range(len(tiles) - 5):
        run = tuple(tiles[i:i+6])
        if run in sigs:
            print(f'  HIT {name} tiles {i}..{i+5}  (from {sigs[run]})')
