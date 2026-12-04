import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom
from nitro2d import NCGR

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)

def ncgr_bytes(base):
    return bytes(rom.files[lut[base + '.ncgr']])

g = NCGR(ncgr_bytes('i_10'))
tb = 32
# probe chunks: body ring region tiles 0..63, and label tiles 64..99
for name, lo, hi in (('body', 0, 64), ('edges', 64, 100), ('label-overlay', 200, 232)):
    probe = b''.join(bytes(t) for t in [bytes(range(0))] ) # placeholder
    probe = b''.join(bytes(x for x in t) for t in g.tiles[lo:hi])
    probe = probe[:1024]
    hits = []
    for i, n in enumerate(rom.filenames.files):
        if not n.lower().endswith('.ncgr') or n.lower().startswith('i_10.'):
            continue
        d = bytes(rom.files[i])
        if probe and probe in d:
            hits.append(n)
    print(f'{name} tiles {lo}..{hi-1}: probe {len(probe)}B -> {hits}')
