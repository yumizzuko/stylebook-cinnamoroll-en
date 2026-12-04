"""Render the built i_10 cells in game draw order (label layer in front)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import patch_art
import ndspy.rom
from PIL import Image

ROM = os.path.join(ROOT, 'work', 'out', 'stylebook_en_demo.nds')
OUT = os.path.join(HERE, 'strings_report', 'views')

rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}
sp = patch_art.SpriteSet(bytes(rom.files[lut['i_10.ncer']]),
                         bytes(rom.files[lut['i_10.ncgr']]),
                         bytes(rom.files[lut['i_10.nclr']]))
cols = sp.colours_safe(0)

for ci in range(len(sp.ncer.cells)):
    objs = sp.objects(ci)
    minx = min(o['x'] for o in objs)
    miny = min(o['y'] for o in objs)
    W = max(o['x'] + o['w'] for o in objs) - minx
    H = max(o['y'] + o['h'] for o in objs) - miny
    im = Image.new('RGBA', (W, H), (255, 255, 255, 255))
    px = im.load()
    # DS OBJ rule: same priority -> lower OAM index is in front, so draw the
    # highest index first and the 64x32 label layer (obj 0) last.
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
                        if not (0 <= X < W and 0 <= Y < H):
                            continue
                        v = tile[sy * 8 + sx]
                        if v:
                            px[X, Y] = cols[v] + (255,)
    im.resize((W * 4, H * 4), Image.NEAREST).save(
        os.path.join(OUT, f'built_i10_c{ci}.png'))
    print(f'cell {ci}: {W}x{H} -> built_i10_c{ci}.png')
