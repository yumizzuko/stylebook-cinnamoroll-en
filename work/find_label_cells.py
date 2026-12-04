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

wmin, wmax, hmin, hmax = (int(x) for x in sys.argv[1:5])
z = 3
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
        if wmin <= w <= wmax and hmin <= h <= hmax:
            im = sp.image(idx)
            bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
            bg.alpha_composite(im)
            hits.append((b, ci, w, h, bg))
print(len(hits), 'cells')
for b, ci, w, h, _ in hits:
    print(f'  {b} cell {ci} {w}x{h}')
if hits:
    per = 6
    cw = max(i.width for *_, i in hits) * z + 8
    ch = max(i.height for *_, i in hits) * z + 18
    rows = (len(hits) + per - 1) // per
    sheet = Image.new('RGBA', (cw * per, ch * rows), (200, 200, 200, 255))
    d = ImageDraw.Draw(sheet)
    for i, (b, ci, w, h, im) in enumerate(hits):
        x, y = (i % per) * cw, (i // per) * ch
        d.text((x + 1, y + 2), f'{b}:{ci}', fill=(0, 0, 0, 255))
        sheet.alpha_composite(im.resize((w * z, h * z), Image.NEAREST), (x + 2, y + 14))
    p = os.path.join(OUT, 'label_cells.png')
    sheet.save(p)
    print(p, sheet.size)
