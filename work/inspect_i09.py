"""Inspect i_09 the same way: cells, OAM priority, overlay layers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import patch_art
import ndspy.rom
from PIL import Image

ROM = os.path.join(ROOT, "Style Book - Cinnamoroll (Japan).nds")
OUT = os.path.join(HERE, "strings_report", "views")

rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}


def dump(name):
    sp = patch_art.SpriteSet(bytes(rom.files[lut[name + '.ncer']]),
                             bytes(rom.files[lut[name + '.ncgr']]),
                             bytes(rom.files[lut[name + '.nclr']]))
    cols = sp.colours_safe(0)
    print(f"\n===== {name}: {len(sp.tiles)} tiles, {len(sp.ncer.cells)} cells")
    raw = {}
    for ci in range(len(sp.ncer.cells)):
        raw[ci] = sp.ncer.cell_oams(ci)
    for ci in range(len(sp.ncer.cells)):
        objs = sp.objects(ci)
        print(f"cell {ci}: {len(objs)} objs")
        for j, o in enumerate(objs):
            attr2 = raw[ci][j][2]
            print(f"  obj{j}: {o['w']}x{o['h']} at ({o['x']},{o['y']}) "
                  f"tiles {o['tile']}..{o['tile'] + (o['w'] // 8) * (o['h'] // 8) - 1} "
                  f"prio={(attr2 >> 10) & 3} attr2=0x{attr2:04X}")
        minx = min(o['x'] for o in objs)
        miny = min(o['y'] for o in objs)
        W = max(o['x'] + o['w'] for o in objs) - minx
        H = max(o['y'] + o['h'] for o in objs) - miny

        def render(which=None, overlay_last=True):
            im = Image.new('RGBA', (W, H), (255, 255, 255, 255))
            px = im.load()
            order = list(range(len(objs)))
            if overlay_last:
                order.sort(key=lambda j: 0 if j else 1)
            for j in order:
                if which is not None and j != which:
                    continue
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
            return im

        for tag, im in (("front", render(None)),
                        ("obj0", render(0))):
            im.resize((W * 4, H * 4), Image.NEAREST).save(
                os.path.join(OUT, f"{name}_c{ci}_{tag}.png"))
        print(f"  canvas {W}x{H}")


dump('i_09')
