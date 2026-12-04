"""Render an NSCR screen against its NCGR/NCLR for every palette bank."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom
from nitro2d import NCGR, NCLR, NSCR
from PIL import Image, ImageDraw

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
OUT = os.path.join(HERE, 'strings_report', 'bg')
os.makedirs(OUT, exist_ok=True)
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)


def render(base, pal, scale=1):
    k = base.lower()
    g = NCGR(bytes(rom.files[lut[k + '.ncgr']]))
    nclr = NCLR(bytes(rom.files[lut[k + '.nclr']]))
    cols = nclr.palette(min(pal, 15), g.bpp)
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
            ep = 0 if bpp == 8 else (e >> 12) & 0xF
            if tid >= len(g.tiles):
                continue
            tile = g.tiles[tid]
            for y in range(8):
                for x in range(8):
                    v = tile[y * 8 + x]
                    if v == 0:
                        continue
                    ci = v if bpp == 8 else ep * 16 + v
                    if ci >= len(cols):
                        continue
                    cx = 7 - x if fx else x
                    cy = 7 - y if fy else y
                    px[tx * 8 + cx, ty * 8 + cy] = cols[ci]
    if scale != 1:
        im = im.resize((W * scale, H * scale), Image.NEAREST)
    return im


base = sys.argv[1]
pals = int(sys.argv[2]) if len(sys.argv) > 2 else 16
tiles = [render(base, p, 2) for p in range(pals)]
cw = max(t.width for t in tiles) + 8
ch = max(t.height for t in tiles) + 16
cols = 4
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new('RGB', (cw * cols, ch * rows), (220, 220, 220))
d = ImageDraw.Draw(sheet)
for i, t in enumerate(tiles):
    x, y = (i % cols) * cw, (i // cols) * ch
    d.text((x + 2, y + 2), f'pal {i}', fill=(0, 0, 0))
    sheet.paste(t, (x + 2, y + 14))
p = os.path.join(OUT, base + '_banks.png')
sheet.save(p)
print(p, sheet.size)
