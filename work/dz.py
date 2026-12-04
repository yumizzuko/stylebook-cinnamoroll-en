"""Throw-away disassembly helpers for ARM9 around a VA."""
import ndspy.rom
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB

BASE = 0x02000000
ROM = 'Style Book - Cinnamoroll (Japan).nds'


def load():
    rom = ndspy.rom.NintendoDSRom.fromFile(ROM)
    return rom.arm9


def dis(arm9, va, count=80, thumb=False):
    off = va - BASE
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB if thumb else CS_MODE_ARM)
    md.detail = False
    n = 0
    for ins in md.disasm(bytes(arm9[off:off + 4 * count * 2]), va):
        print(f'{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}')
        n += 1
        if n >= count:
            break


if __name__ == '__main__':
    import sys
    a = load()
    va = int(sys.argv[1], 16)
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 80
    thumb = len(sys.argv) > 3 and sys.argv[3] == 'thumb'
    dis(a, va, count, thumb)
