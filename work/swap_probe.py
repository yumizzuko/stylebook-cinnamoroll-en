"""Render i_10's cell 0 against every other tileset in the ROM.

The two answer buttons are drawn from one VRAM slot that the game refills, so
the partner art is a tileset that fits i_10's cell layout. This shows which one.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom, patch_art
from nitro2d import NCGR
from PIL import Image, ImageDraw

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
OUT = os.path.join(HERE, 'strings_report', 'views')
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)

ncer = bytes(rom.files[lut['i_10.ncer']])
nclr = bytes(rom.files[lut['i_10.nclr']])

cands = []
for n in rom.filenames.files:
    if not n.lower().endswith('.ncgr'):
        continue
    base = n[:-5].lower()
    g = NCGR(bytes(rom.files[lut[base + '.ncgr']]))
    if len(g.tiles) < 240:
        continue
    cands.append((n[:-5], len(g.tiles)))
print(len(cands), 'tilesets with >=240 tiles')

rows = []
for base, nt in cands:
    try:
        sp = patch_art.SpriteSet(ncer, bytes(rom.files[lut[base.lower() + '.ncgr']]), nclr)
        w, h, idx, ref = sp.canvas(0)
        im = sp.image(idx)
    except Exception as e:
        continue
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
    bg.alpha_composite(im)
    rows.append((base, bg))

z = 1
per = 8
cw = 80 * z + 8
ch = 80 * z + 16
sheet = Image.new('RGB', (cw * per, ch * ((len(rows) + per - 1) // per)), (225, 225, 225))
d = ImageDraw.Draw(sheet)
for i, (base, im) in enumerate(rows):
    x, y = (i % per) * cw, (i // per) * ch
    d.text((x + 2, y + 2), base, fill=(0, 0, 0))
    sheet.paste(im.convert('RGB').resize((im.width * z, im.height * z), Image.NEAREST), (x + 2, y + 13))
p = os.path.join(OUT, 'swap_probe.png')
sheet.save(p)
print(p, sheet.size, len(rows), 'cells')
for b, _ in cands:
    print(' ', b)
