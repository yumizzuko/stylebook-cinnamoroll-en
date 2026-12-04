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

z = 6
args = sys.argv[1:]
base = args[0]
cells = [int(c) for c in args[1:]] if len(args) > 1 else None
k = base.lower()
sp = patch_art.SpriteSet(bytes(rom.files[lut[k + '.ncer']]),
                         bytes(rom.files[lut[k + '.ncgr']]),
                         bytes(rom.files[lut[k + '.nclr']]))
todo = cells if cells else list(range(sp.ncer.num_cells))
for ci in todo:
    w, h, idx, ref = sp.canvas(ci)
    im = sp.image(idx)
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
    bg.alpha_composite(im)
    big = bg.resize((w * z, h * z), Image.NEAREST)
    pad = 22
    sheet = Image.new('RGB', (big.width + pad, big.height + pad), (240, 240, 240))
    sheet.paste(big.convert('RGB'), (pad, pad))
    d = ImageDraw.Draw(sheet)
    for x in range(0, w + 1, 8):
        X = pad + x * z
        d.line([(X, pad - 4), (X, pad)], fill=(200, 0, 0))
        d.text((X + 1, pad - 16), str(x), fill=(160, 0, 0))
        d.line([(X, pad), (X, pad + big.height)], fill=(255, 0, 0, 40))
    for y in range(0, h + 1, 8):
        Y = pad + y * z
        d.line([(pad - 4, Y), (pad, Y)], fill=(200, 0, 0))
        d.text((2, Y), str(y), fill=(160, 0, 0))
        d.line([(pad, Y), (pad + big.width, Y)], fill=(255, 0, 0, 40))
    p = os.path.join(OUT, f'ruler_{base}_{ci}.png')
    sheet.save(p)
    print(p, w, 'x', h)
