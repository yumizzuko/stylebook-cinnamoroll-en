import os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom, patch_art
from PIL import Image, ImageDraw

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

# reference colours from i_10 cell 2 (blue ring, pink glyphs)
sp = load('i_10')
w, h, idx, ref = sp.canvas(2)
cols = sp.nclr.palette(0, sp.bpp)
hist = collections.Counter(idx[y][x] for y in range(h) for x in range(w))
print('i_10 cell2 colours:')
for v, cnt in hist.most_common(8):
    print(f'   idx {v:2d} {cols[v]} x{cnt}')
ring = cols[hist.most_common(1)[0][0]]
print('ring/fill main:', ring)

# glyph colour = most common among colours with strong red-blue gap in the pink range
def pinkish(c):
    r, g, b = c
    return r > 200 and 130 < g < 200 and 170 < b < 225 and r - g > 40

pinks = [c for c in cols if c and pinkish(c)]
print('pink-ish palette colours:', pinks)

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
        pk = sum(cnt[v] for v in cnt if c2[v] in pinks)
        if 150 < pk < 2500:
            hits.append((pk, b, ci, W, H, s2.image(I) if False else None))
            hits[-1] = (pk, b, ci, W, H, s2.image(I))
hits.sort(reverse=True)
print(f'\n{len(hits)} cells with pink label colour')
for pk, b, ci, W, H, _ in hits[:40]:
    print(f'  {pk:5d} {b} cell {ci} {W}x{H}')
if hits:
    ims = [(b, ci, im) for pk, b, ci, W, H, im in hits[:24]]
    z = 2; per = 6; pad = 6
    cw = max(i.width * z + pad for *_, i in ims)
    ch = max(i.height for *_, i in ims) * z + 18
    rows = (len(ims) + per - 1) // per
    sheet = Image.new('RGBA', (cw * per, ch * rows), (200, 200, 200, 255))
    d = ImageDraw.Draw(sheet)
    for i, (b, ci, im) in enumerate(ims):
        x, y = (i % per) * cw, (i // per) * ch
        d.text((x + 1, y + 1), f'{b}:{ci}', fill=(0, 0, 0, 255))
        bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        sheet.alpha_composite(bg.resize((im.width * z, im.height * z), Image.NEAREST),
                              (x + 2, y + 14))
    p = os.path.join(OUT, 'pink_cells.png')
    sheet.save(p)
    print(p, sheet.size)
