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

scale = int(sys.argv[-1])
bases = sys.argv[1:-1]
for base in bases:
    k = base.lower()
    sp = patch_art.SpriteSet(bytes(rom.files[lut[k + '.ncer']]),
                             bytes(rom.files[lut[k + '.ncgr']]),
                             bytes(rom.files[lut[k + '.nclr']]))
    ims = []
    for ci in range(sp.ncer.num_cells):
        if not sp.ncer.cells[ci]['num_objects']:
            continue
        w, h, idx, ref = sp.canvas(ci)
        im = sp.image(idx)
        bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        ims.append((ci, bg.resize((w * scale, h * scale), Image.NEAREST)))
    pad = 8
    W = sum(i.width + pad for _, i in ims) + pad
    H = max(i.height for _, i in ims) + 22
    sheet = Image.new('RGBA', (W, H), (200, 200, 200, 255))
    d = ImageDraw.Draw(sheet)
    x = pad
    for ci, im in ims:
        sheet.alpha_composite(im, (x, 20))
        d.text((x + 2, 4), f"cell {ci}  {im.width//scale}x{im.height//scale}",
               fill=(0, 0, 0, 255))
        x += im.width + pad
    p = os.path.join(OUT, f"view_{base}.png")
    sheet.save(p)
    print(p, sheet.size)
