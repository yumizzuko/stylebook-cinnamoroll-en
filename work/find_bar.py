"""Find every background screen that bakes the クリア / こうほ button bar."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom
from nitro2d import NCGR, NSCR

rom = ndspy.rom.NintendoDSRom(open(os.path.join(HERE, '..', 'Style Book - Cinnamoroll (Japan).nds'), 'rb').read())
lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}


def pixel_masks(base):
    """Full screen: list of rows of '1'/'0' (nonzero pixels)."""
    k = base.lower()
    g = NCGR(bytes(rom.files[lut[k + '.ncgr']]))
    m = NSCR(bytes(rom.files[lut[k + '.nscr']]))
    W, H = m.width, m.height
    grid = [['0'] * W for _ in range(H)]
    for ty in range(H // 8):
        for tx in range(W // 8):
            i = ty * (W // 8) + tx
            if i >= len(m.entries):
                continue
            e = m.entries[i]
            tid = e & 0x3FF
            if tid >= len(g.tiles):
                continue
            fx, fy = (e >> 10) & 1, (e >> 11) & 1
            tile = g.tiles[tid]
            for y in range(8):
                row = grid[ty * 8 + y]
                for x in range(8):
                    if tile[(7 - y if fy else y) * 8 + (7 - x if fx else x)]:
                        row[tx * 8 + (7 - x if fx else x)] = '1'
    return [''.join(r) for r in grid]


ref_rows = pixel_masks('pennyu04')
ref = ref_rows[128:152]
ref = [r[128:176] for r in ref]
refmid = ref[10]
print('ref mid row:', refmid)
hits = []
for name in rom.filenames.files:
    if not name.lower().endswith('.nscr'):
        continue
    base = name.rsplit('.', 1)[0]
    try:
        rows = pixel_masks(base)
    except Exception as e:
        continue
    found = []
    for y in range(len(rows) - 24):
        row = rows[y + 10]
        x = row.find(refmid)
        while x != -1:
            if x <= len(row) - 48:
                ok = all(rows[y + i][x:x + 48] == ref[i] for i in range(24))
                if ok:
                    found.append((x, y))
            x = row.find(refmid, x + 1)
    if found:
        print(f'  {base}: {found}')
        hits.append(base)
print('screens with the bar:', len(hits))
