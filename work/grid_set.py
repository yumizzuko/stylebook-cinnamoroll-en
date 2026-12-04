import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom, patch_art
from PIL import Image, ImageDraw

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
OUT = os.path.join(HERE, 'strings_report', 'views')
os.makedirs(OUT, exist_ok=True)
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)

base = sys.argv[1]
z = int(sys.argv[2]) if len(sys.argv) > 2 else 3
per_row = int(sys.argv[3]) if len(sys.argv) > 3 else 4
k = base.lower()
sp = patch_art.SpriteSet(bytes(rom.files[lut[k + '.ncer']]),
                         bytes(rom.files[lut[k + '.ncgr']]),
                         bytes(rom.files[lut[k + '.nclr']]))
cells = []
for ci in range(sp.ncer.num_cells):
    if not sp.ncer.cells[ci]['num_objects']:
        continue
    w, h, idx, ref = sp.canvas(ci)
    im = sp.image(idx)
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
    bg.alpha_composite(im)
    cells.append((ci, bg, w, h))
    print(f'  cell {ci}: {w}x{h}')

cw = max(c[2] for c in cells) * z + 10
ch = max(c[3] for c in cells) * z + 20
rows = (len(cells) + per_row - 1) // per_row
sheet = Image.new('RGBA', (cw * per_row, ch * rows), (205, 205, 205, 255))
d = ImageDraw.Draw(sheet)
for i, (ci, im, w, h) in enumerate(cells):
    x = (i % per_row) * cw
    y = (i // per_row) * ch
    d.text((x + 2, y + 2), f'{ci} {w}x{h}', fill=(0, 0, 0, 255))
    sheet.alpha_composite(im.resize((w * z, h * z), Image.NEAREST), (x + 4, y + 16))
p = os.path.join(OUT, f'grid_{base}.png')
sheet.save(p)
print(p, sheet.size)
