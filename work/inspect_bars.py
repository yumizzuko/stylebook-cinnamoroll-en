"""Views for the two button/toolbars and the counter bar."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import patch_art
import ndspy.rom
from PIL import Image

ROM = os.path.join(ROOT, "Style Book - Cinnamoroll (Japan).nds")
OUT = os.path.join(HERE, "strings_report", "views")
os.makedirs(OUT, exist_ok=True)
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}


def cells(name):
    sp = patch_art.SpriteSet(bytes(rom.files[lut[name + '.ncer']]),
                             bytes(rom.files[lut[name + '.ncgr']]),
                             bytes(rom.files[lut[name + '.nclr']]))
    print(f"\n{name}: {len(sp.ncer.cells)} cells, {len(sp.tiles)} tiles")
    for ci in range(len(sp.ncer.cells)):
        w, h, idx, ref = sp.canvas(ci)
        # count columns/rows that are not background (index 0 / most common)
        import collections
        hist = collections.Counter(v for row in idx for v in row)
        print(f"  cell {ci}: {w}x{h} colours={dict(hist)}")
        im = sp.image(idx)
        bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        bg.resize((w * 4, h * 4), Image.NEAREST).save(
            os.path.join(OUT, f"{name}_cell{ci}.png"))


cells('nyu_01')
cells('nyu_02')

# keyboard screen: whole frame, half size + the pink bar at 6x
src = os.path.join(ROOT, "work", "strings_report", "views", "full_172847.png")
im = Image.open(src).convert("RGB")
print("\nshot", im.size)
im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(
    os.path.join(OUT, "writing_half.png"))
# pink toolbar occupies y ~ 730..830 in the 1130x844 shot
im.crop((0, 640, 1130, 844)).resize((1130 * 3 // 2, 204 * 3 // 2),
                                    Image.NEAREST).save(
    os.path.join(OUT, "writing_bottom.png"))
