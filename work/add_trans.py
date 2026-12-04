"""Append a batch of translations to tools/comment_en.py.

    python work/add_trans.py comment12 tr12

``work/trNN.py`` holds ``EN = [...]`` in the order the entries appear in the
CSV, one string per entry that has no translation yet.  Every entry is checked
against its slot before anything is written, so a batch with a wrong line
count or an over-long line never reaches the table.
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'work'))

import comment_csv as CC
from comment_en import TABLE


def main(argv):
    name = CC.as_csv(argv[1])
    mod = __import__(argv[2])
    rom, lut = CC.load_rom()
    seen = CC.unique(CC.csv_data(rom, lut, name))
    left = [jp for jp in seen if jp not in TABLE]
    if len(mod.EN) != len(left):
        print(f'{name}: {len(mod.EN)} strings for {len(left)} entries')
        return 1
    bad = 0
    for jp, en in zip(left, mod.EN):
        try:
            CC.encode_entry(en, seen[jp])
        except ValueError as e:
            print(f'  {jp!r}: {e}')
            bad += 1
    if bad:
        print(f'{name}: {bad} entries do not fit, nothing written')
        return 1
    if '--dry' in argv:
        print(f'{name}: all {len(left)} entries fit')
        return 0
    block = ['', '', f'# ---- {name} ----', 'TABLE.update({']
    block += [f'    {jp!r}: {en!r},' for jp, en in zip(left, mod.EN)]
    block.append('})')
    with open(os.path.join(ROOT, 'tools', 'comment_en.py'), 'a',
              encoding='utf-8') as f:
        f.write('\n'.join(block) + '\n')
    print(f'{name}: {len(left)} entries added')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
