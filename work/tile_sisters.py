import os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom
from nitro2d import NCGR

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)

def tiles_hash(base):
    d = bytes(rom.files[lut[base + '.ncgr']])
    g = NCGR(d)
    out = collections.Counter()
    for t in g.tiles:
        out[bytes(t)] += 1
    return out

target = sys.argv[1]
tgt = tiles_hash(target)
# ignore blank tiles
blank = {bytes(32) , bytes(64)}
probe = {k: v for k, v in tgt.items() if k not in blank and any(k)}
print(f'{target}: {len(tgt)} tiles, {len(probe)} distinct non-blank')

res = []
for n in rom.filenames.files:
    if not n.lower().endswith('.ncgr') or n.lower().startswith(target.lower() + '.'):
        continue
    k = n[:-5]
    try:
        other = tiles_hash(k)
    except Exception:
        continue
    common = sum(min(c, other[t]) for t, c in probe.items() if t in other)
    res.append((common, k, len(other)))
res.sort(reverse=True)
for c, k, n in res[:15]:
    print(f'  {c:4d} shared tiles  {k} ({n} tiles)')
