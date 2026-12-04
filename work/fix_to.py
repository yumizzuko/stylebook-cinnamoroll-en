"""Last two TO artifacts, plus a line that ends in a stray space."""

import io
import sys

sys.path.insert(0, 'tools')
import comment_csv as CC
from comment_en import TABLE

rom, lut = CC.load_rom()
slots = {}
for name in CC.CSVS:
    data = CC.csv_data(rom, lut, name)
    for span, jp in CC.texts(data):
        slots.setdefault(jp, data[span[0]:span[1]])

fix = {}
for jp, v in TABLE.items():
    new = v.replace('TO笑', '笑').replace('TO!!', 'ok!')
    new = '\n'.join(l.rstrip() or l for l in new.split('\n'))
    if new != v:
        fix[jp] = new

bad = 0
for jp, v in fix.items():
    try:
        CC.encode_entry(v, slots[jp])
    except (ValueError, KeyError) as e:
        print('still bad', jp, e)
        bad += 1
if bad:
    raise SystemExit(1)

block = ['', '', '# ---- TO artifact cleanup, part 3 ----', 'TABLE.update({']
block += [f'    {jp!r}: {v!r},' for jp, v in fix.items()]
block.append('})')
with io.open('tools/comment_en.py', 'a', encoding='utf-8', newline='') as f:
    f.write('\n'.join(block) + '\n')
print('appended', len(fix))
for v in fix.values():
    print(' ', repr(v))
