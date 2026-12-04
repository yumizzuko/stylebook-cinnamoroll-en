"""Inspect i_10's four cells: OAM list + per-object renders for cell 3."""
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
os.makedirs(OUT, exist_ok=True)

rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}
sp = patch_art.SpriteSet(bytes(rom.files[lut['i_10.ncer']]),
                         bytes(rom.files[lut['i_10.ncgr']]),
                         bytes(rom.files[lut['i_10.nclr']]))
cols = sp.colours_safe(0)
print("tiles:", len(sp.tiles), "bpp", sp.bpp, "cells", len(sp.ncer.cells))

for ci in range(len(sp.ncer.cells)):
    objs = sp.objects(ci)
    print(f"\ncell {ci}: {len(objs)} objects")
    for j, o in enumerate(objs):
        print(f"  obj{j}: x={o['x']:4} y={o['y']:4} {o['w']}x{o['h']} "
              f"tile={o['tile']:3} ({o['tile']}..{o['tile'] + (o['w'] // 8) * (o['h'] // 8) - 1}) "
              f"pal={o['pal']} fx={o['fx']} fy={o['fy']} is8={o['is8']}")

    objs = sp.objects(ci)
    minx = min(o['x'] for o in objs)
    miny = min(o['y'] for o in objs)
    maxx = max(o['x'] + o['w'] for o in objs)
    maxy = max(o['y'] + o['h'] for o in objs)
    W, H = maxx - minx, maxy - miny

    def render(which):
        im = Image.new('RGBA', (W, H), (255, 255, 255, 255))
        px = im.load()
        for j, o in enumerate(objs):
            if which is not None and j != which:
                continue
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

    render(None).resize((W * 4, H * 4), Image.NEAREST).save(
        os.path.join(OUT, f"i10_c{ci}_composite.png"))
    for j in range(len(objs)):
        render(j).resize((W * 4, H * 4), Image.NEAREST).save(
            os.path.join(OUT, f"i10_c{ci}_obj{j}.png"))
    print(f"  canvas {W}x{H} -> i10_c{ci}_composite.png")

# pink toolbar crop from the original screenshot
src = os.path.join(ROOT, "work", "strings_report", "views", "full_172847.png")
im = Image.open(src).convert("RGB")
print("\nscreenshot", im.size)
box = (585, 715, 1125, 850)
im.crop(box).resize(((box[2] - box[0]) * 3, (box[3] - box[1]) * 3),
                    Image.NEAREST).save(os.path.join(OUT, "pinkbar_zoom.png"))
print("wrote pinkbar_zoom.png", box)
