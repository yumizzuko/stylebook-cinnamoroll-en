import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
names = list(rom.filenames.files)
arm9 = rom.arm9

def name_of(i):
    return names[i] if 0 <= i < len(names) else f'<{i}>'

lo, hi = 0x8A080, 0x8A200
for off in range(lo, hi, 4):
    v = struct.unpack_from('<I', arm9, off)[0]
    tag = ''
    if 0 < v < len(names):
        tag = '  <- ' + name_of(v)
    print(f'ARM9+0x{off:05X}  {v:10d}  0x{v:08X}{tag}')
