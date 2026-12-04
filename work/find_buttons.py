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

hits = []
for n in rom.filenames.files:
    if not n.lower().endswith('.ncer'):
        continue
    b = n[:-5]; k = b.lower()
    try:
        sp = patch_art.SpriteSet(bytes(rom.files[lut[k + '.ncer']]),
                                 bytes(rom.files[lut[k + '.ncgr']]),
                                 bytes(rom.files[lut[k + '.nclr']]))
    except Exception:
        continue
    for ci in range(sp.ncer.num_cells):
        if not sp.ncer.cells[ci]['num_objects']:
            continue
        w, h, idx, ref = sp.canvas(ci)
        if 60 <= w <= 130 and 60 <= h <= 130:
            hits.append((b, ci, w, h, sp.image(idx)))

print('circle-ish cells:', len(hits))
for b, ci, w, h, _ in hits:
    print(f'  {b} cell {ci} {w}x{h}')
if hits:
    pad = 8
    W = sum(im.width + pad for *_, im in hits) + pad
    H = 120
    sheet = Image.new('RGBA', (W, H), (210, 210, 210, 255))
    d = ImageDraw.Draw(sheet)
    x = pad
    for b, ci, w, h, im in hits:
        bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        sheet.alpha_composite(bg, (x, 20))
        d.text((x, 4), f'{b}:{ci}', fill=(0, 0, 0, 255))
        x += im.width + pad
    p = os.path.join(OUT, 'circle_buttons.png')
    sheet.save(p)
    print(p, sheet.size)
