"""Dump NCGR-only files as tilesets, using a donor palette."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom
from nitro2d import NCGR, NCLR
from PIL import Image

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
OUT = os.path.join(HERE, 'strings_report', 'ncgr')
os.makedirs(OUT, exist_ok=True)
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)

donor = sys.argv[-1]
names = sys.argv[1:-1]
dcols = None
if donor:
    dcols = NCLR(bytes(rom.files[lut[donor.lower() + '.nclr']])).palette(0, 4)

for base in names:
    k = base.lower()
    g = NCGR(bytes(rom.files[lut[k + '.ncgr']]))
    cols = NCLR(bytes(rom.files[lut[k + '.nclr']])).palette(0, g.bpp) if \
        (k + '.nclr') in lut else dcols
    tiles = g.tiles
    per = 32
    rows = (len(tiles) + per - 1) // per
    im = Image.new('RGBA', (per * 8, rows * 8), (255, 255, 255, 255))
    px = im.load()
    for t, tile in enumerate(tiles):
        tx, ty = (t % per) * 8, (t // per) * 8
        for y in range(8):
            for x in range(8):
                v = tile[y * 8 + x]
                if v == 0 or not cols:
                    continue
                px[tx + x, ty + y] = cols[v] + (255,)
    im = im.resize((im.width * 3, im.height * 3), Image.NEAREST)
    im.save(os.path.join(OUT, base + '.png'))
    print(base, len(tiles), 'tiles', im.size)
