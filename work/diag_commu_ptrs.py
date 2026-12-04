import struct
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data = open(os.path.join(ROOT, 'Style Book - Cinnamoroll (Japan).nds'), 'rb').read()
arm9 = data[0x4000:]

OFFS = [0x93A54, 0x93A74, 0x93A94, 0x93AB8, 0x93B10, 0x93B40, 0x93B74,
        0x93BAC, 0x93BE8, 0x93C28, 0x93C6C, 0x93CB0, 0x93CF4, 0x93D4C,
        0x93D78, 0x948A0,
        0x94E40, 0x94E5C, 0x94E90, 0x94EE8, 0x94F00, 0x94F18, 0x94F40]

for off in OFFS:
    val = 0x02000000 + off
    pat = struct.pack('<I', val)
    hits = []
    i = arm9.find(pat)
    while i != -1:
        hits.append(i)
        i = arm9.find(pat, i + 1)
    raw = arm9[off:].split(b'\x00')[0]
    text = raw.decode('cp932', 'replace').replace('\n', ' / ')
    print(f'0x{off:06X} len={len(raw):3d} ptrs={[hex(h) for h in hits]}  {text}')

print()
print('table at 0x93A40..0x93A60')
for a in range(0x93A40, 0x93A60, 4):
    print(f'  {a:06X} 0x{struct.unpack_from("<I", arm9, a)[0]:08X}')
print('table at 0x93AE0..0x93B10')
for a in range(0x93AE0, 0x93B10, 4):
    print(f'  {a:06X} 0x{struct.unpack_from("<I", arm9, a)[0]:08X}')
