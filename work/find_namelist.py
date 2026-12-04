"""Find the data structures that point at the "i_10" name string."""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
arm9 = rom.arm9
BASE = 0x02000000


def cstr(va):
    off = va - BASE
    if not (0 <= off < len(arm9)):
        return None
    end = arm9.find(b'\x00', off)
    if end < 0 or end - off > 24:
        return None
    try:
        s = arm9[off:end].decode('ascii')
    except Exception:
        return None
    if not s or not all(32 <= ord(c) < 127 for c in s):
        return None
    return s


for label, va in (('i_10', 0x02090AC0), ('prof_08', 0x02091384)):
    print(f'=== pointers to "{label}" (0x{va:08X})')
    pat = struct.pack('<I', va)
    start = 0
    while True:
        p = arm9.find(pat, start)
        if p < 0:
            break
        start = p + 1
        print(f'  ARM9+0x{p:X} (VA 0x{BASE + p:08X})')
        lo, hi = max(0, p - 48), min(len(arm9), p + 64)
        for off in range(lo & ~3, hi, 4):
            w = struct.unpack_from('<I', arm9, off)[0]
            s = cstr(w) if 0x02080000 <= w <= 0x020A0000 else None
            mark = '  <<<' if off == p else ''
            print(f'      +0x{off - p:+04X}  0x{w:08X} {s or ""}{mark}')
