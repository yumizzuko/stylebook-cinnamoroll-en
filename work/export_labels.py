"""Export the repainted label cells as editable PNGs (indexed, exact palette).

The ROM does not contain these labels as pictures: they are baked into shared
NCGR tiles.  These PNGs are the cells as they now look, so they can be
repainted in any pixel editor and re-imported.

Out: translated images/labels/<set>_cell<NN>.png  (4x nearest, 16-colour)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import patch_art, ndspy.rom
from PIL import Image

ROM = os.path.join(ROOT, 'stylebook_en_demo.nds')
OUT = os.path.join(ROOT, 'translated images', 'labels')
Z = 4

CELLS = {
    't_i_02': range(4),
    'nyu_02': range(6),
    'nyu_01': list(range(16)),
    'nyu_03': [10],
    'i_01': range(2),
    'i_10': range(4),
    'i_09': range(6),
}

rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}
os.makedirs(OUT, exist_ok=True)

for base, cells in CELLS.items():
    sp = patch_art.SpriteSet(bytes(rom.files[lut[base + '.ncer']]),
                             bytes(rom.files[lut[base + '.ncgr']]),
                             bytes(rom.files[lut[base + '.nclr']]))
    cols = sp.colours_safe(0)
    pal = []
    for c in cols[:16]:
        pal += [c[0], c[1], c[2]]
    pal += [0] * (768 - len(pal))
    for ci in cells:
        # composite in game order: the label layer is OAM 0 and is drawn in
        # front of the shared body, so paint the body first
        objs = sp.objects(ci)
        minx = min(o['x'] for o in objs)
        miny = min(o['y'] for o in objs)
        w = max(o['x'] + o['w'] for o in objs) - minx
        h = max(o['y'] + o['h'] for o in objs) - miny
        im = Image.new('P', (w, h))
        im.putpalette(pal)
        px = im.load()
        for y in range(h):
            for x in range(w):
                px[x, y] = 0
        for j in range(len(objs) - 1, -1, -1):
            o = objs[j]
            tw = o['w'] // 8
            for ty in range(o['h'] // 8):
                for tx in range(tw):
                    ti = o['tile'] + ty * tw + tx
                    if ti >= len(sp.tiles):
                        continue
                    tile = sp.tiles[ti]
                    for yy in range(8):
                        for xx in range(8):
                            sx = 7 - xx if o['fx'] else xx
                            sy = 7 - yy if o['fy'] else yy
                            X = o['x'] - minx + tx * 8 + xx
                            Y = o['y'] - miny + ty * 8 + yy
                            if 0 <= X < w and 0 <= Y < h:
                                v = tile[sy * 8 + sx]
                                if v:
                                    px[X, Y] = v & 0xF
        im.info['transparency'] = 0
        big = im.resize((w * Z, h * Z), Image.NEAREST)
        p = os.path.join(OUT, f'{base}_cell{ci:02d}.png')
        big.save(p, transparency=0)
        print('wrote', os.path.relpath(p, ROOT), big.size)
