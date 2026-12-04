"""Find every cell in the ROM whose art uses the same label colours as i_10."""
import os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom, patch_art
from PIL import Image

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
OUT = os.path.join(HERE, 'strings_report', 'views')
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)

def load(b):
    k = b.lower()
    return patch_art.SpriteSet(bytes(rom.files[lut[k + '.ncer']]),
                               bytes(rom.files[lut[k + '.ncgr']]),
                               bytes(rom.files[lut[k + '.nclr']]))

sp = load('i_10')
w, h, idx, ref = sp.canvas(2)
cols = sp.nclr.palette(0, sp.bpp)
hist = collections.Counter(idx[y][x] for y in range(h) for x in range(w))
print('i_10 cell2 palette indices:', hist.most_common(8))
for v, cnt in hist.most_common(6):
    print(f'   idx {v}: {cols[v]} x{cnt}')

target = {v for v, _ in hist.most_common(4)} - {0}
print('probing indices', target, [cols[v] for v in target])

hits = []
for n in rom.filenames.files:
    if not n.lower().endswith('.ncer'):
        continue
    b = n[:-5]
    try:
        s2 = load(b)
    except Exception:
        continue
    c2 = s2.nclr.palette(0, s2.bpp)
    for ci in range(s2.ncer.num_cells):
        if not s2.ncer.cells[ci]['num_objects']:
            continue
        W, H, I, R = s2.canvas(ci)
        cnt = collections.Counter(I[y][x] for y in range(H) for x in range(W) if I[y][x])
        score = sum(cnt[v] for v in cnt if c2[v] in
                    [cols[t] for t in (1, 2, 3)])
        if 100 < score < 3000:
            hits.append((score, b, ci, W, H))
hits.sort(reverse=True)
print(f'\n{len(hits)} candidate cells (colours shared with i_10 labels):')
for s, b, ci, W, H in hits[:60]:
    print(f'  {s:5d}  {b} cell {ci}  {W}x{H}')
