import sys, os
sys.path.insert(0, 'tools')
from nitro2d import NCER, NCGR, NCLR, cell_png
import ndspy.rom
from PIL import Image

rom = ndspy.rom.NintendoDSRom(open("Style Book - Cinnamoroll (Japan).nds",'rb').read())
files = rom.files
names = rom.filenames.files
lut = {}
for i, n in enumerate(names):
    lut.setdefault(n.lower(), i)

def get(base, ext):
    i = lut.get((base+'.'+ext).lower())
    return bytes(files[i]) if i is not None else None

for base in sys.argv[1:]:
    d_ncer, d_ncgr, d_nclr = get(base,'NCER'), get(base,'NCGR'), get(base,'NCLR')
    print(base, bool(d_ncer), bool(d_ncgr), bool(d_nclr))
    if not (d_ncer and d_ncgr and d_nclr): continue
    n = NCER(d_ncer); g = NCGR(d_ncgr); p = NCLR(d_nclr)
    print("  cells", len(n.cells), "bpp", g.bpp, "tiles", len(g.tiles), "colors", len(p.colors))
    img = cell_png(n, g, p)
    if img:
        out = f"work/strings_report/renders/cells_{base}.png"
        img.resize((img.width*4, img.height*4), Image.NEAREST).save(out)
        print("  ->", out, img.size)
    else:
        print("  none (cells=%d)" % len(n.cells))
