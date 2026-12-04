"""Find every place ARM9 (and the ROM filesystem) references the i_10 sprite
files by ID, and dump the neighbouring words - a loader table would sit next to
the id of the partner button's tileset.
"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
names = list(rom.filenames.files)
lut = {}
for i, n in enumerate(names):
    lut.setdefault(n.lower(), i)

ids = {}
for ext in ('ncer', 'ncgr', 'nclr', 'nanr'):
    ids['i_10.' + ext] = lut['i_10.' + ext]
    ids['prof_08.' + ext] = lut['prof_08.' + ext]
    ids['i_09.' + ext] = lut['i_09.' + ext]
    ids['i_11.' + ext] = lut['i_11.' + ext]
print('file ids:', ids)

arm9 = rom.arm9
print('arm9 size', hex(len(arm9)))

targets = {v: k for k, v in ids.items()}
for val, label in sorted((v, k) for k, v in ids.items()):
    hits = []
    pat = struct.pack('<I', val)
    start = 0
    while True:
        p = arm9.find(pat, start)
        if p < 0:
            break
        hits.append(p)
        start = p + 1
    print(f'{label}: id {val} (0x{val:X}) -> {len(hits)} word hits in ARM9')
    for p in hits[:6]:
        lo = max(0, p - 0x20)
        words = struct.unpack_from('<%dI' % ((p + 0x24 - lo) // 4), arm9, lo)
        print('   at ARM9+0x%X  ctx: %s' % (p, ' '.join(f'{w:3d}' for w in words)))

# also: is there a table of consecutive ids (e.g. the whole i_0x family)?
print('\n-- runs of >=4 consecutive increasing ids starting at i_01.ncer --')
base = lut['i_01.ncer']
for start in range(0, len(arm9) - 64, 4):
    words = struct.unpack_from('<16I', arm9, start)
    if all(words[k] == base + k for k in range(8)):
        print('  consecutive id table at ARM9+0x%X:' % start, words)
