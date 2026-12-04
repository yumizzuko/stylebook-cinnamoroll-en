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

base = sys.argv[1]
k = base.lower()
sp = patch_art.SpriteSet(bytes(rom.files[lut[k + '.ncer']]),
                         bytes(rom.files[lut[k + '.ncgr']]),
                         bytes(rom.files[lut[k + '.nclr']]))
imgs = []
for ci in range(sp.ncer.num_cells):
    if not sp.ncer.cells[ci]['num_objects']:
        continue
    w, h, idx, ref = sp.canvas(ci)
    im = sp.image(idx)
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
    bg.alpha_composite(im)
    imgs.append((ci, bg))

z = int(sys.argv[2]) if len(sys.argv) > 2 else 6
pad = 6
W = sum(i.width * z + pad for _, i in imgs) + pad
H = max(i.height for _, i in imgs) * z + 20
sheet = Image.new('RGBA', (W, H), (200, 200, 200, 255))
d = ImageDraw.Draw(sheet)
x = pad
for ci, im in imgs:
    big = im.resize((im.width * z, im.height * z), Image.NEAREST)
    sheet.alpha_composite(big, (x, 18))
    d.text((x, 3), f'cell {ci}', fill=(0, 0, 0, 255))
    x += big.width + pad
p = os.path.join(OUT, f'zoom_{base}.png')
sheet.save(p)
print(p, sheet.size)
