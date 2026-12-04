"""Contact sheet of every repainted label in the built demo."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom, patch_art
from PIL import Image, ImageDraw

ROM = os.path.join(HERE, 'out', 'stylebook_en_demo.nds')
OUT = os.path.join(HERE, 'strings_report', 'renders', 'patched_all.png')
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)

ITEMS = [("t_i_02", 0, "title prompt"), ("t_i_02", 2, "title 3 lines"),
         ("i_10", 0, "LEFT normal"), ("i_10", 1, "LEFT selected"),
         ("nyu_02", 4, "CLEAR"), ("nyu_02", 5, "WORDS"),
         ("nyu_02", 2, "CLEAR off"), ("nyu_02", 0, "CANCEL"),
         ("nyu_01", 0, "toolbar"), ("nyu_01", 12, "DEL"),
         ("nyu_01", 15, "ITEM"), ("nyu_03", 10, "bar"),
         ("i_01", 0, "BACK")]

z = 2
imgs = []
for base, ci, label in ITEMS:
    k = base.lower()
    sp = patch_art.SpriteSet(bytes(rom.files[lut[k + '.ncer']]),
                             bytes(rom.files[lut[k + '.ncgr']]),
                             bytes(rom.files[lut[k + '.nclr']]))
    w, h, idx, ref = sp.canvas(ci)
    im = sp.image(idx)
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
    bg.alpha_composite(im)
    imgs.append((label, bg.resize((w * z, h * z), Image.NEAREST)))

pad = 10
W = max(i.width for _, i in imgs) + pad * 2 + 170
H = sum(i.height + 24 for _, i in imgs) + pad
sheet = Image.new('RGB', (W, H), (238, 238, 238))
d = ImageDraw.Draw(sheet)
y = pad
for label, im in imgs:
    d.text((8, y + im.height // 2), label, fill=(0, 0, 0))
    sheet.paste(im.convert('RGB'), (170, y))
    y += im.height + 24
sheet.save(OUT)
print(OUT, sheet.size)
