"""Save every cell of a sprite set as its own PNG, and print its size.

    python work/sche_cells_dump.py sche_ch
"""

import os
import sys

sys.path.insert(0, 'tools')
from nitro2d import NCER, NCGR, NCLR, cell_png

for name in sys.argv[1:]:
    ncer = NCER(open('extracted/files/%s.NCER' % name, 'rb').read())
    ncgr = NCGR(open('extracted/files/%s.NCGR' % name, 'rb').read())
    nclr = NCLR(open('extracted/files/%s.NCLR' % name, 'rb').read())
    out = 'work/out/sche/cells'
    os.makedirs(out, exist_ok=True)
    for i in range(len(ncer.cells)):
        img = cell_png_single(ncer, ncgr, nclr, i) if False else None
        # cell_png renders the whole set; render one by hiding the others
        sheet = cell_png(ncer, ncgr, nclr)
        print(name, i, sheet.size)
        break
    # per-cell: rebuild with a temporary NCER wrapper is overkill; use offsets
    # from the whole sheet by rendering one cell at a time via slicing the OAM
    # list is not supported, so instead print the OAM bounding boxes.
    for i in range(len(ncer.cells)):
        oams = ncer.cell_oams(i)
        xs = [((a1 & 0x1FF) - 512 if (a1 & 0x1FF) >= 256 else (a1 & 0x1FF)) for a0, a1, a2 in oams]
        ys = [((a0 & 0xFF) - 256 if (a0 & 0xFF) >= 128 else (a0 & 0xFF)) for a0, a1, a2 in oams]
        if not xs:
            print(name, i, 'empty')
            continue
        print(name, i, 'x', min(xs), max(xs), 'y', min(ys), max(ys),
              'oams', len(oams))
