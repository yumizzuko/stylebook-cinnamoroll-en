"""Cross every NCER that has ~80x80 cells with i_10's tileset.

If the right button reuses i_10's tiles through a different NCER, the label
tiles that NCER points at will render here.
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

ncgr = bytes(rom.files[lut['i_10.ncgr']])
nclr = bytes(rom.files[lut['i_10.nclr']])
sets = sorted({n[:-5] for n in rom.filenames.files if n.lower().endswith('.ncer')})

hits = []
for base in sets:
    b = base.lower()
    try:
        sp = patch_art.SpriteSet(bytes(rom.files[lut[b + '.ncer']]), ncgr, nclr)
    except Exception:
        continue
    n = len(sp.ncer.cells)
    if not (2 <= n <= 10):
        continue
    boxes = []
    for ci in range(n):
        try:
            w, h, idx, ref = sp.canvas(ci)
        except Exception:
            w = h = 0
        boxes.append((w, h))
    if not boxes or not any(60 <= w <= 96 and 60 <= h <= 96 for w, h in boxes):
        continue
    hits.append((base, sp, n))
    print(f'  {base:14s} {n} cells, boxes {boxes}')

z = 1
per = 6
cells = []
for base, sp, n in hits:
    for ci in range(n):
        try:
            w, h, idx, ref = sp.canvas(ci)
        except Exception:
            continue
        im = sp.image(idx)
        bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        cells.append((f'{base} c{ci}', bg))

if not cells:
    print('no candidates')
    sys.exit()

cw, ch = 96, 96
sheet = Image.new('RGB', (cw * per, ch * ((len(cells) + per - 1) // per)), (230, 230, 230))
d = ImageDraw.Draw(sheet)
for i, (lab, im) in enumerate(cells):
    x, y = (i % per) * cw, (i // per) * ch
    d.text((x + 1, y + 1), lab, fill=(0, 0, 0))
    sheet.paste(im.convert('RGB'), (x + 4, y + 11))
p = os.path.join(OUT, 'ncer_cross.png')
sheet.save(p)
print(p, sheet.size, len(cells), 'cells')
