"""Survey pass: render every cell of the commu sprite sets and the commu_bg
screen to PNG so the baked labels can be identified.

Writes:
  work/out/survey/<set>_cell<NN>.png    one cell, 2x
  work/out/survey/<set>_sheet.png       all cells in a grid
  work/out/survey/commu_bg.png          the background screen at 2x
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'work'))
import ndspy.rom            # noqa: E402
import patch_art            # noqa: E402
import bg_image             # noqa: E402
from PIL import Image, ImageDraw       # noqa: E402

ROM = os.path.join(ROOT, 'stylebook_en_demo.nds')
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}
out = os.path.join(ROOT, 'work', 'out', 'survey')
os.makedirs(out, exist_ok=True)


def cell_image(sprite, ci):
    w, h, idx, ref = sprite.canvas(ci, front_first=True)
    im = Image.new('RGBA', (w, h), (250, 250, 250, 255))
    px = im.load()
    pals = [sprite.colours_safe(p) for p in range(16)]
    for y in range(h):
        for x in range(w):
            v = idx[y][x]
            if not v:
                continue
            pal = 0
            for (ti, sx, sy) in ref[y][x]:
                for o in sprite.objects(ci):
                    if o['tile'] <= ti < o['tile'] + (o['w'] // 8) * (o['h'] // 8):
                        pal = o['pal']
                        break
            px[x, y] = tuple(pals[pal][v][:3]) + (255,)
    return im


SETS = ['commu_i', 'commu_i2', 'commu_i3', 'commu_i4', 'commu_i5',
        'commu_sb', 'commu_ch', 'commu_ch_b']
report = []
for base in SETS:
    key = base
    if key + '.ncer' not in lut:
        print('missing', base)
        continue
    sprite = patch_art.SpriteSet(bytes(rom.files[lut[key + '.ncer']]),
                                 bytes(rom.files[lut[key + '.ncgr']]),
                                 bytes(rom.files[lut[key + '.nclr']]))
    cells = len(sprite.ncer.cells)
    print(f'{base}: {cells} cells')
    ims = [cell_image(sprite, ci) for ci in range(cells)]
    for ci, im in enumerate(ims):
        im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(
            os.path.join(out, f'{base}_cell{ci:02d}.png'))
        report.append((base, ci, im.width, im.height))
    cols = 4
    rows = (cells + cols - 1) // cols
    cw = max(i.width for i in ims) + 8
    ch = max(i.height for i in ims) + 18
    sheet = Image.new('RGB', (cw * cols, ch * rows), (235, 235, 235))
    d = ImageDraw.Draw(sheet)
    for n, im in enumerate(ims):
        x = (n % cols) * cw + 4
        y = (n // cols) * ch + 14
        sheet.paste(im, (x, y), im)
        d.text((x, y - 12), f'cell {n}', fill=(0, 0, 0))
    sheet.save(os.path.join(out, f'{base}_sheet.png'))

screen = bg_image.load_screen(rom, 'commu_bg')
W, H, idx, _ = screen.canvas((0, 0, screen.map.width, screen.map.height))
cols = screen.nclr.palette(0, screen.bpp)
im = Image.new('RGB', (W, H), (255, 255, 255))
for y in range(H):
    for x in range(W):
        if idx[y][x]:
            im.putpixel((x, y), cols[idx[y][x]][:3])
im.resize((W * 3, H * 3), Image.NEAREST).save(os.path.join(out, 'commu_bg.png'))
print('commu_bg screen', W, H)

with open(os.path.join(out, 'cells.txt'), 'w', encoding='utf-8') as f:
    for base, ci, w, h in report:
        f.write(f'{base} {ci} {w}x{h}\n')
