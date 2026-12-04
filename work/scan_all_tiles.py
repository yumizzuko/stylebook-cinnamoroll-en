"""Count how many of i_10's 8x8 tiles appear anywhere in every ROM file.

The partner label art has to share the button body with i_10, so whatever file
holds it will match a large number of these tiles. This checks every file, not
just the .NCGR ones.
"""
import os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom
from nitro2d import NCGR

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
names = list(rom.filenames.files)
lut = {}
for i, n in enumerate(names):
    lut.setdefault(n.lower(), i)

def pack(tile, bpp=4):
    out = bytearray()
    if bpp == 4:
        for y in range(8):
            for x in range(0, 8, 2):
                out.append((tile[y * 8 + x] & 0xF) | ((tile[y * 8 + x + 1] & 0xF) << 4))
    else:
        out.extend(v & 0xFF for v in tile)
    return bytes(out)


g = NCGR(bytes(rom.files[lut['i_10.ncgr']]))
probe = collections.Counter(pack(t, g.bpp) for t in g.tiles)
probe.pop(bytes(32), None)
probe.pop(bytes(64), None)
print(f'i_10: {len(g.tiles)} tiles, {len(probe)} distinct non-blank')

# every 32-byte window in a file counts; report min(count in i_10, count in file)
res = []
for idx, name in enumerate(names):
    d = bytes(rom.files[idx])
    if len(d) < 64:
        continue
    cnt = collections.Counter()
    for off in range(0, len(d) - 31):
        cnt[d[off:off + 32]] += 1
    common = sum(min(c, cnt[t]) for t, c in probe.items() if t in cnt)
    if common >= 20:
        res.append((common, name, len(d)))
res.sort(reverse=True)
print(f'{len(res)} files share >=20 tiles with i_10\n')
for c, n, sz in res[:25]:
    print(f'  {c:4d} tiles  {n}  ({sz:,} bytes)')
