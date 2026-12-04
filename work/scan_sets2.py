"""Render every NCER set in the ROM using the corrected tile mapping.

Writes one PNG per set: all cells side by side, with cell indices drawn.
"""
import os, sys, collections, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom
import patch_art
from PIL import Image, ImageDraw

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
OUT = os.path.join(HERE, 'strings_report', 'sets2')
os.makedirs(OUT, exist_ok=True)

rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)

names = [n for n in rom.filenames.files if n.lower().endswith('.ncer')]
print(len(names), 'sets')

only = sys.argv[1:] if len(sys.argv) > 1 else None
done = 0
for ncer_name in names:
    base = ncer_name[:-5]
    k = base.lower()
    if only and not any(o.lower() in k for o in only):
        continue
    try:
        sp = patch_art.SpriteSet(bytes(rom.files[lut[k + '.ncer']]),
                                 bytes(rom.files[lut[k + '.ncgr']]),
                                 bytes(rom.files[lut[k + '.nclr']]))
        cells = []
        for ci in range(sp.ncer.num_cells):
            if not sp.ncer.cells[ci]['num_objects']:
                continue
            w, h, idx, ref = sp.canvas(ci)
            cells.append((ci, sp.image(idx)))
        if not cells:
            continue
        pad = 6
        W = sum(im.width + pad for _, im in cells) + pad
        H = max(im.height for _, im in cells) + 20
        sheet = Image.new('RGBA', (W, H), (235, 235, 235, 255))
        d = ImageDraw.Draw(sheet)
        x = pad
        for ci, im in cells:
            sheet.alpha_composite(im, (x, 18))
            d.text((x, 4), f"{ci}:{im.width}x{im.height}", fill=(0, 0, 0, 255))
            x += im.width + pad
        sheet.save(os.path.join(OUT, base + '.png'))
        done += 1
    except Exception:
        print('!!', base)
        traceback.print_exc()
print('rendered', done, 'sheets ->', OUT)
