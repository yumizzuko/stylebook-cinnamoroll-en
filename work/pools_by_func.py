"""Map every ARM9 literal-pool string to the function that uses it."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
arm9 = rom.arm9
BASE = 0x02000000
text = open(os.path.join(HERE, '..', 'disasm', '_dsd_gap@main_5.s'),
            encoding='utf-8', errors='replace').read().splitlines()


def cstr(va):
    off = va - BASE
    if not (0 <= off < len(arm9)):
        return None
    end = arm9.find(b'\x00', off)
    if end < 0 or end - off > 16:
        return None
    try:
        s = arm9[off:end].decode('ascii')
    except Exception:
        return None
    return s if s and all(32 <= ord(c) < 127 for c in s) else None


cur = None
out = []
for ln in text:
    m = re.match(r'^(?:func_[0-9a-f]+|\.L_[0-9a-f]+):\s*;', ln.strip())
    m2 = re.match(r'^func_([0-9a-f]+):', ln.strip())
    if m2:
        cur = 'func_' + m2.group(1)
    mm = re.match(r'^(\.L_[0-9a-f]+):\s*\.word\s+(data_[0-9a-f]+)', ln.strip())
    if mm and cur:
        s = cstr(int(mm.group(2)[5:], 16))
        if s:
            out.append((cur, mm.group(1), s))

by = {}
for f, lab, s in out:
    by.setdefault(f, []).append(s)

# only show functions whose pools contain asset-like names
import ndspy.rom as nr
allfiles = {n.lower() for n in rom.filenames.files}
for f, names in by.items():
    interesting = [n for n in names if (n + '.ncgr') in allfiles or (n + '.ncer') in allfiles]
    if interesting:
        print(f'{f}: {" ".join(sorted(set(interesting)))}')
