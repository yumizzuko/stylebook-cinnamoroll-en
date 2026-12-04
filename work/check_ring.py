"""Confirm the disc ring/white/shadow pixels survived the repaint."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import patch_art, ndspy.rom

def load(p):
    rom = ndspy.rom.NintendoDSRom(open(p, 'rb').read())
    lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}
    return patch_art.SpriteSet(bytes(rom.files[lut['i_10.ncer']]),
                               bytes(rom.files[lut['i_10.ncgr']]),
                               bytes(rom.files[lut['i_10.nclr']]))

orig = load(os.path.join(HERE, '..', 'Style Book - Cinnamoroll (Japan).nds'))
build = load(os.path.join(HERE, 'out', 'stylebook_en_demo.nds'))
cols = orig.colours_safe(0)

def structure(v):
    r, g, b = cols[v][:3]
    if v == 0:
        return True
    if r < 90 and b > 140:          # dark blue ring
        return True
    if r + g + b > 660:             # white
        return True
    if max(r, g, b) - min(r, g, b) < 26:   # grey shadow
        return True
    return False

for cell in range(4):
    _, h, a, _ = orig.canvas(cell)
    _, h2, b, _ = build.canvas(cell)
    bad = [(x, y) for y in range(min(h, h2)) for x in range(min(len(a[0]), len(b[0])))
           if structure(a[y][x]) != structure(b[y][x])]
    print(f'cell {cell}: {len(bad)} structural pixels differ', bad[:8])
