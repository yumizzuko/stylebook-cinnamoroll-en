"""List every conditional name load in the ARM9 disassembly.

Pattern:   cmp rN, #0
           ldreq rX, .L_a      ; name A
           ldrne rX, .L_b      ; name B
Real sprite sets are loaded through these switches, so this tells us every
"this button can be either X or Y" pair in the game.
"""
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
    if not (0 <= off < len(arm9)):
        return None
    end = arm9.find(b'\x00', off)
    if end < 0 or end - off > 32:
        return None
    try:
        s = arm9[off:end].decode('ascii')
    except Exception:
        return None
    return s if s and all(32 <= ord(c) < 127 for c in s) else None


# label -> data_ address
label_data = {}
for ln in text:
    m = re.match(r'^(\.L_[0-9a-f]+):\s*\.word\s+(data_[0-9a-f]+|0x[0-9a-f]+)', ln.strip())
    if m:
        label_data[m.group(1)] = m.group(2)
# data_ -> string
data_str = {}
for ln in text:
    m = re.match(r'^(data_[0-9a-f]+):', ln.strip())
    if m:
        continue
for lab, val in label_data.items():
    if val.startswith('data_') and val not in data_str:
        addr = int(val[5:], 16)
        s = cstr(addr)
        if s:
            data_str[val] = s

sw = []
for i, ln in enumerate(text):
    m = re.match(r'^\s+cmp\s+r\d+, #0x0$', ln)
    if not m:
        continue
    window = text[i:i + 26]
    eqs = [re.search(r'ldreq\s+r\d+, (\.L_[0-9a-f]+|data_[0-9a-f]+)', w) for w in window]
    nes = [re.search(r'ldrne\s+r\d+, (\.L_[0-9a-f]+|data_[0-9a-f]+)', w) for w in window]
    a = next((x.group(1) for x in eqs if x), None)
    b = next((x.group(1) for x in nes if x), None)
    if not (a and b):
        continue

    def name(tok):
        d = label_data.get(tok, tok)
        return data_str.get(d, d)
    sw.append((i + 1, name(a), name(b)))

print(f'{len(sw)} conditional name pairs\n')
for line, a, b in sw:
    print(f'  line {line:6d}   {a:24s} | {b}')
