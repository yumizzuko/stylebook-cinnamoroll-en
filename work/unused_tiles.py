"""Find and draw sprite tiles that no NCER cell references.

The artist may have drawn both answers in one file while the NCER only exposes
cells for one of them, so the partner art would sit in unused tiles.
"""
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

sets = sorted({n[:-5] for n in rom.filenames.files if n.lower().endswith('.ncer')})
report = []
for base in sets:
    b = base.lower()
    try:
        sp = patch_art.SpriteSet(bytes(rom.files[lut[b + '.ncer']]),
                                 bytes(rom.files[lut[b + '.ncgr']]),
                                 bytes(rom.files[lut[b + '.nclr']]))
    except Exception:
        continue
    used = set()
    for cell in sp.ncer.cells:
        for ob in cell:
            pass
    # walk cells via canvas refs instead: collect tiles touched by any cell
    for ci in range(len(sp.ncer.cells)):
        try:
            w, h, idx, ref = sp.canvas(ci)
        except Exception:
            continue
        for y in range(h):
            for x in range(w):
                r = ref[y][x]
                if r:
                    used.add(r[0])
    n = len(sp.ncgr.tiles)
    unused = [t for t in range(n) if t not in used]
    nonblank = [t for t in unused if any(sp.ncgr.tiles[t])]
    if nonblank:
        report.append((base, n, nonblank))

print(f'{len(report)} sets have unreferenced non-blank tiles\n')
tiles = []
for base, n, nb in report:
    print(f'  {base:14s} {len(nb):4d} unused / {n} tiles   first {nb[:12]}')
for base, n, nb in report:
    b = base.lower()
    sp = patch_art.SpriteSet(bytes(rom.files[lut[b + '.ncer']]),
                             bytes(rom.files[lut[b + '.ncgr']]),
                             bytes(rom.files[lut[b + '.nclr']]))
    tiles.append((base, sp, nb))

z = 3
per_row = 16
rows = []
for base, sp, nb in tiles:
    rows.append((base, sp, nb, (len(nb) + per_row - 1) // per_row))
W = per_row * (8 * z + 2) + 80
H = sum(r[3] * (8 * z + 2) + 14 for r in rows)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
pal = sp_pal = None
for base, sp, nb, lines in rows:
    d.text((2, y + 2), base, fill=(0, 0, 0))
    for i, t in enumerate(nb):
        tile = sp.ncgr.tiles[t]
        im = Image.new('RGBA', (8, 8))
        for yy in range(8):
            for xx in range(8):
                v = tile[yy * 8 + xx]
                if v:
                    try:
                        c = sp.nclr.palettes[0][v]
                    except Exception:
                        c = (255, 0, 255, 255)
                    im.putpixel((xx, yy), c)
        x = 84 + (i % per_row) * (8 * z + 2)
        yy = y + (i // per_row) * (8 * z + 2)
        sheet.paste(im.convert('RGB').resize((8 * z, 8 * z), Image.NEAREST), (x, yy))
    y += lines * (8 * z + 2) + 14
p = os.path.join(OUT, 'unused_tiles.png')
sheet.save(p)
print(p, sheet.size)
