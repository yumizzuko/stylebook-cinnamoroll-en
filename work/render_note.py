import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'work'))
import ndspy.rom            # noqa: E402
import patch_art            # noqa: E402
from PIL import Image       # noqa: E402

rom = ndspy.rom.NintendoDSRom(open(os.path.join(ROOT, 'stylebook_en_demo.nds'), 'rb').read())
lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}
out = os.path.join(ROOT, 'work', 'out')
os.makedirs(out, exist_ok=True)

sprite = patch_art.SpriteSet(bytes(rom.files[lut['t_i_02.ncer']]),
                             bytes(rom.files[lut['t_i_02.ncgr']]),
                             bytes(rom.files[lut['t_i_02.nclr']]))
for ci in (0, 2):
    w, h, idx, ref = sprite.canvas(ci, front_first=True)
    im = Image.new('RGB', (w, h), (255, 255, 255))
    cols = sprite.colours_safe(0)
    for y in range(h):
        for x in range(w):
            if idx[y][x]:
                im.putpixel((x, y), cols[idx[y][x]][:3])
    im.resize((w * 4, h * 4), Image.NEAREST).save(os.path.join(out, f'note_cell{ci}_x4.png'))
    print(ci, im.size)
