"""Cell sheet for the schedule sprite sets (no ndspy.nds needed).

    python work/sche_cells.py sche_ch
"""

import sys

from PIL import Image, ImageDraw

sys.path.insert(0, 'tools')
from nitro2d import NCER, NCGR, NCLR, cell_png

for name in sys.argv[1:]:
    ncer = NCER(open('extracted/files/%s.NCER' % name, 'rb').read())
    ncgr = NCGR(open('extracted/files/%s.NCGR' % name, 'rb').read())
    nclr = NCLR(open('extracted/files/%s.NCLR' % name, 'rb').read())
    sheet = cell_png(ncer, ncgr, nclr)
    if sheet is None:
        print(name, 'no cells')
        continue
    sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST)
    sheet = sheet.convert('RGB')
    ImageDraw.Draw(sheet).text((2, 2), name, fill=(0, 0, 0))
    out = 'work/out/sche/%s_cells.png' % name
    sheet.save(out)
    print(out, sheet.size, len(ncer.cells), 'cells')
