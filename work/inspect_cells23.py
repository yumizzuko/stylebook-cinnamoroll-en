"""Inspect i_10 cell 2 vs cell 3: object lists, overlay-only renders, tile hashes."""
import os, sys, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom, patch_art
from PIL import Image, ImageDraw

ORIG = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
BUILD = os.path.join(HERE, 'out', 'stylebook_en_demo.nds')
OUT = os.path.join(HERE, 'strings_report', 'views')


def load(p):
    rom = ndspy.rom.NintendoDSRom(open(p, 'rb').read())
    lut = {}
    for i, n in enumerate(rom.filenames.files):
        lut.setdefault(n.lower(), i)
    return rom, lut


rom, lut = load(ORIG)
build, blut = load(BUILD)

sp = patch_art.SpriteSet(bytes(rom.files[lut['i_10.ncer']]),
                         bytes(rom.files[lut['i_10.ncgr']]),
                         bytes(rom.files[lut['i_10.nclr']]))
for c in range(4):
    print(f'cell {c}:')
    for ob in sp.ncer.cells[c]:
        print('   ', ob)

# tile hash comparison of the patched set
orig_ncgr = bytes(rom.files[lut['i_10.ncgr']])
new_ncgr = bytes(build.files[blut['i_10.ncgr']])
size = len(orig_ncgr)
diff = [i for i in range(0, size, 32) if orig_ncgr[i:i + 32] != new_ncgr[i:i + 32]]
print(f'\ni_10.NCGR: {size} B, {len(diff)} changed 32-byte tiles')
print('changed tile indices:', diff)

z = 8
ims = []
for c in (2, 3):
    w, h, idx, ref = sp.canvas(c)
    im = sp.image(idx)
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
    bg.alpha_composite(im)
    ims.append(bg.resize((w * z, h * z), Image.NEAREST))
sheet = Image.new('RGB', (ims[0].width * 2 + 10, ims[0].height + 16), (255, 255, 255))
d = ImageDraw.Draw(sheet)
for i, (c, im) in enumerate(zip((2, 3), ims)):
    x = i * (im.width + 10)
    d.text((x + 2, 2), f'cell {c}', fill=(0, 0, 0))
    sheet.paste(im.convert('RGB'), (x, 14))
p = os.path.join(OUT, 'cells23_full.png')
sheet.save(p)
print(p, sheet.size)
