"""Render every pennyu/nyu_bg screen into one contact sheet (palette-clamped)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom
from nitro2d import NCGR, NCLR, NSCR
from PIL import Image, ImageDraw

ROM = os.path.join(HERE, '..', 'Style Book - Cinnamoroll (Japan).nds')
OUT = os.path.join(HERE, 'strings_report', 'bg')
os.makedirs(OUT, exist_ok=True)
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)


def render(base, pal=0):
    k = base.lower()
    g = NCGR(bytes(rom.files[lut[k + '.ncgr']]))
    cols = NCLR(bytes(rom.files[lut[k + '.nclr']])).palette(pal, g.bpp)
    m = NSCR(bytes(rom.files[lut[k + '.nscr']]))
    W, H = m.width, m.height
    im = Image.new('RGB', (W, H), (255, 0, 255))
    px = im.load()
    bpp = g.bpp
    for ty in range(H // 8):
        for tx in range(W // 8):
            i = ty * (W // 8) + tx
            if i >= len(m.entries):
                continue
            e = m.entries[i]
            tid = e & 0x3FF
            fx, fy = (e >> 10) & 1, (e >> 11) & 1
            ep = (e >> 12) & 0xF
            if tid >= len(g.tiles):
                continue
            tile = g.tiles[tid]
            for y in range(8):
                for x in range(8):
                    v = tile[y * 8 + x]
                    if v == 0:
                        continue
                    idx = ep * 16 + v if bpp == 4 else v
                    c = cols[idx] if idx < len(cols) else (0, 0, 0)
                    cx = 7 - x if fx else x
                    cy = 7 - y if fy else y
                    px[tx * 8 + cx, ty * 8 + cy] = c
    return im


bases = ['nyu_bg'] + [f'pennyu{i:02d}' for i in range(1, 25)]
ims = []
for b in bases:
    im = render(b)
    ims.append((b, im))
    im.save(os.path.join(OUT, f'{b}.png'))
    print(b, im.size)

Z = 0.5
cw = int(256 * Z); ch = int(192 * Z) + 12
sheet = Image.new('RGB', (cw * 5, ch * 5), (200, 200, 200))
d = ImageDraw.Draw(sheet)
for i, (b, im) in enumerate(ims[:25]):
    x = (i % 5) * cw
    y = (i // 5) * ch
    sheet.paste(im.resize((int(256 * Z), int(192 * Z)), Image.NEAREST), (x, y + 12))
    d.text((x + 2, y), b, fill=(0, 0, 0))
p = os.path.join(HERE, 'strings_report', 'views', 'pennyu_sheet.png')
sheet.save(p)
print(p, sheet.size)
