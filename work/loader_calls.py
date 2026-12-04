"""Every call to the sprite loader: list the name argument it passes."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
arm9 = rom.arm9
BASE = 0x02000000
DIS = os.path.join(HERE, '..', 'disasm', '_dsd_gap@main_5.s')
text = open(DIS, encoding='utf-8', errors='replace').read().splitlines()


def cstr(va):
    off = va - BASE
    end = arm9.find(b'\x00', off)
    if not (0 <= off < len(arm9)) or end < 0 or end - off > 32:
        return None
    try:
        s = arm9[off:end].decode('ascii')
    except Exception:
        return None
    return s if s and all(32 <= ord(c) < 127 for c in s) else None


label_to_str = {}
for ln in text:
    m = re.match(r'^(\.L_[0-9a-f]+):\s*\.word\s+(data_[0-9a-f]+)', ln.strip())
    if m:
        s = cstr(int(m.group(2)[5:], 16))
        if s:
            label_to_str[m.group(1)] = s

loaders = ['func_02019bb0', 'func_02019b00']
found = {}
for i, ln in enumerate(text):
    m = re.search(r'\bbl\s+(func_[0-9a-f]+)$', ln.strip())
    if not m or m.group(1) not in loaders:
        continue
    name = None
    for back in range(i - 1, max(0, i - 30), -1):
        mm = re.search(r'\bldr\s+r1,\s*(\.L_[0-9a-f]+)', text[back])
        if mm and mm.group(1) in label_to_str:
            name = label_to_str[mm.group(1)]
            break
        if re.search(r'\b(ldr|ldmia)\s+r1,\s*\[', text[back]) or 'r1' in text[back] and 'mov' in text[back]:
            break
    found.setdefault(name, []).append(i + 1)

print(f'{sum(len(v) for v in found.values())} loader calls, {len(found)} distinct name args\n')
for name, lines in sorted(found.items(), key=lambda kv: (kv[0] is None, kv[0] or '')):
    print(f'  {str(name):24s} {len(lines):3d} call(s)  lines {lines[:6]}')
