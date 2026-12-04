"""Render the tiles of the 80x80 circle sets that no NCER cell references."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom, patch_art
from PIL import Image, ImageDraw

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
OUT = os.path.join(HERE, 'strings_report', 'views')
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)

for base in ('i_09', 'i_10', 'i_13', 'prof_08'):
    b = base.lower()
    sp = patch_art.SpriteSet(bytes(rom.files[lut[b + '.ncer']]),
                             bytes(rom.files[lut[b + '.ncgr']]),
                             bytes(rom.files[lut[b + '.nclr']]))
    used = set()
    per_cell = []
    for ci in range(len(sp.ncer.cells)):
        objs = sp.objects(ci)
        ts = set()
        for o in objs:
            tw = o['w'] // 8
            for ty in range(o['h'] // 8):
                for tx in range(tw):
                    ts.add(o['tile'] + ty * tw + tx)
        used |= ts
        per_cell.append(sorted(ts))
        print(f'{base} cell {ci}: {len(objs)} objs, {len(ts)} tiles, '
              f'{min(ts)}..{max(ts)}')
    n = len(sp.tiles)
    unused = [t for t in range(n) if t not in used]
    blank = [t for t in unused if not any(sp.tiles[t])]
    solid = [t for t in unused if t not in blank]
    print(f'{base}: {n} tiles, {len(unused)} unused, {len(solid)} with pixels\n')

    if not solid:
        continue
    z = 3
    per = 32
    rows = (len(solid) + per - 1) // per
    cell = 8 * z + 1
    sheet = Image.new('RGB', (cell * per, cell * rows + 12), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    d.text((2, 1), f'{base} unreferenced tiles {solid[0]}..{solid[-1]}', fill=(0, 0, 0))
    cols = sp.colours_safe(0)
    for i, t in enumerate(solid):
        im = Image.new('RGB', (8, 8), (255, 255, 255))
        px = im.load()
        for yy in range(8):
            for xx in range(8):
                v = sp.tiles[t][yy * 8 + xx]
                if v:
                    c = cols[v] if v < len(cols) else (255, 0, 255)
                    px[xx, yy] = c[:3]
        x, y = (i % per) * cell, (i // per) * cell + 12
        sheet.paste(im.resize((8 * z, 8 * z), Image.NEAREST), (x, y))
    p = os.path.join(OUT, f'unused_{base}.png')
    sheet.save(p)
    print(p, sheet.size)
