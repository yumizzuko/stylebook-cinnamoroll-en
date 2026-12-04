import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom
from nitro2d import NCGR, NCLR, NSCR
from PIL import Image

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
OUT = os.path.join(HERE, 'strings_report', 'bg')
os.makedirs(OUT, exist_ok=True)
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)

def render(base, pal=0, scale=2):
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
                    c = cols[ep * 16 + v] if bpp == 4 else cols[v]
                    cx = 7 - x if fx else x
                    cy = 7 - y if fy else y
                    px[tx * 8 + cx, ty * 8 + cy] = c
    im = im.resize((W * scale, H * scale), Image.NEAREST)
    p = os.path.join(OUT, f'{base}_pal{pal}.png')
    im.save(p)
    print(p, im.size, 'bpp', bpp, 'tiles', len(g.tiles), 'map', W, H)

for b in sys.argv[1:]:
    render(b)
