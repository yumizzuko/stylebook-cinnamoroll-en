import re
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, 'disasm', '_dsd_gap@main_5.s')
lines = open(p, encoding='utf-8').read().splitlines()

targets = ['93A54', '93AB8', '93B10', '93B40', '93B74', '93BAC', '93BE8',
           '93C28', '93C6C', '93CB0', '93CF4', '93D4C', '93D78', '948A0']
for t in targets:
    hits = [(i + 1, l.strip()) for i, l in enumerate(lines) if t in l]
    print(f'== {t}: {len(hits)} hits')
    for n, l in hits[:8]:
        print(f'   {n}: {l}')
