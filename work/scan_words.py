"""Render every cell of the sets that sit next to i_09/i_10 in the screen tables."""
import os, sys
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

targets = sys.argv[1:] or ['prof_01', 'prof_i', 'prof_i2', 'prof_08',
                           'i_02', 'i_14', 'i_16', 'like00', 'like01', 'help_i']
cells = []
for base in targets:
    b = base.lower()
    if (b + '.ncer') not in lut:
        print('missing', base)
        continue
    sp = patch_art.SpriteSet(bytes(rom.files[lut[b + '.ncer']]),
                             bytes(rom.files[lut[b + '.ncgr']]),
                             bytes(rom.files[lut[b + '.nclr']]))
    for ci in range(len(sp.ncer.cells)):
        try:
            w, h, idx, ref = sp.canvas(ci)
        except Exception:
            continue
        im = sp.image(idx)
        bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        cells.append((f'{base} c{ci} {w}x{h}', bg))
    print(base, len(sp.ncer.cells), 'cells')

if not cells:
    sys.exit()
cw = max(c[1].width for c in cells) + 6
ch = max(c[1].height for c in cells) + 14
per = min(10, len(cells))
rows = (len(cells) + per - 1) // per
s = Image.new('RGB', (cw * per, ch * rows), (235, 235, 235))
d = ImageDraw.Draw(s)
for i, (lab, im) in enumerate(cells):
    x, y = (i % per) * cw, (i // per) * ch
    d.text((x + 2, y + 1), lab, fill=(0, 0, 0))
    s.paste(im.convert('RGB'), (x + 2, y + 12))
p = os.path.join(OUT, 'scan_words.png')
s.save(p)
print(p, s.size, len(cells))
