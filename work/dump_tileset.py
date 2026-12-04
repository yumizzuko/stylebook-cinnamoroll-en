import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom
from nitro2d import NCER, NCGR, NCLR
from PIL import Image

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)
OUT = os.path.join(HERE, 'strings_report', 'renders')

for base in ('t_i_02', 'i_10'):
    k = base.lower()
    ncgr = NCGR(bytes(rom.files[lut[k + '.ncgr']]))
    nclr = NCLR(bytes(rom.files[lut[k + '.nclr']]))
    cols = nclr.palette(0, ncgr.bpp)
    tiles = ncgr.tiles
    per = 32
    rows = (len(tiles) + per - 1) // per
    im = Image.new('RGBA', (per * 8, rows * 8), (255, 255, 255, 255))
    px = im.load()
    for t, tile in enumerate(tiles):
        tx, ty = (t % per) * 8, (t // per) * 8
        for y in range(8):
            for x in range(8):
                v = tile[y * 8 + x]
                if v == 0:
                    continue
                px[tx + x, ty + y] = cols[v] + (255,)
    im = im.resize((im.width * 3, im.height * 3), Image.NEAREST)
    im.save(os.path.join(OUT, f"tileset_{base}.png"))
    print(base, 'tiles', len(tiles), 'bpp', ncgr.bpp, '->', im.size)
