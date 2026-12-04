import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'work'))
import ndspy.rom            # noqa: E402
import patch_art            # noqa: E402
from PIL import Image, ImageDraw       # noqa: E402

rom = ndspy.rom.NintendoDSRom(
    open(os.path.join(ROOT, 'work', 'out', 'stylebook_en_demo.nds'), 'rb').read())
lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}
out = os.path.join(ROOT, 'work', 'out')
os.makedirs(out, exist_ok=True)


def cell_img(sprite, ci):
    w, h, idx, ref = sprite.canvas(ci, front_first=True)
    im = Image.new('RGBA', (w, h), (200, 200, 200, 255))
    px = im.load()
    cols = sprite.colours_safe(0)
    for y in range(h):
        for x in range(w):
            v = idx[y][x]
            if v:
                px[x, y] = tuple(cols[v][:3]) + (255,)
    return im


def sheet(base, cells, scale, name):
    sprite = patch_art.SpriteSet(bytes(rom.files[lut[base + '.ncer']]),
                                 bytes(rom.files[lut[base + '.ncgr']]),
                                 bytes(rom.files[lut[base + '.nclr']]))
    ims = [(ci, cell_img(sprite, ci)) for ci in cells]
    cw = max(i.width for _, i in ims) * scale + 10
    ch = max(i.height for _, i in ims) * scale + 20
    sh = Image.new('RGB', (cw * 2, ch * ((len(ims) + 1) // 2)), (225, 225, 225))
    d = ImageDraw.Draw(sh)
    for n, (ci, im) in enumerate(ims):
        x = (n % 2) * cw + 5
        y = (n // 2) * ch + 16
        sh.paste(im.resize((im.width * scale, im.height * scale), Image.NEAREST),
                 (x, y), im.resize((im.width * scale, im.height * scale),
                                   Image.NEAREST))
        d.text((x, y - 12), f'{base} cell {ci}', fill=(0, 0, 0))
    sh.save(os.path.join(out, name))
    print(name, sh.size)


sheet('commu_i', [0, 2, 6, 8], 2, 'check_commu_i.png')
sheet('commu_i2', [0, 2], 2, 'check_commu_i2.png')

sprite = patch_art.SpriteSet(bytes(rom.files[lut['t_i_02.ncer']]),
                             bytes(rom.files[lut['t_i_02.ncgr']]),
                             bytes(rom.files[lut['t_i_02.nclr']]))
im = cell_img(sprite, 2)
bg = Image.new('RGB', (im.width, im.height), (235, 240, 250))
bg.paste(im, (0, 0), im)
bg.resize((im.width * 3, im.height * 3), Image.NEAREST).save(
    os.path.join(out, 'check_note.png'))
print('check_note.png', im.size)
