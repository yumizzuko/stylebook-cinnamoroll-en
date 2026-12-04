"""Match a screenshot crop against every sprite cell in the ROM.

Compares on luminance structure (palette banks may differ), at native DS size.
usage: python work/match_cells.py <png> [x y w h]   (screenshot pixels)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom, patch_art
from PIL import Image, ImageFilter, ImageChops

SCALE = 2.1875
ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)

img = Image.open(sys.argv[1]).convert('RGB')
if len(sys.argv) >= 6:
    x, y, w, h = (int(v) for v in sys.argv[2:6])
    img = img.crop((x, y, x + w, y + h))
nw, nh = round(img.width / SCALE), round(img.height / SCALE)
crop = img.resize((nw, nh), Image.LANCZOS).convert('L')
print(f'crop {img.size} -> native {nw}x{nh}')


def blur(im, r=1.2):
    return im.filter(ImageFilter.GaussianBlur(r))


def score(a, b):
    d = ImageChops.difference(a, b)
    h = d.histogram()
    tot = sum(i * n for i, n in enumerate(h))
    return 1.0 - tot / (255.0 * a.width * a.height)


target = blur(crop)
res = []
for n in rom.filenames.files:
    if not n.lower().endswith('.ncer'):
        continue
    b = n[:-5]; k = b.lower()
    try:
        sp = patch_art.SpriteSet(bytes(rom.files[lut[k + '.ncer']]),
                                 bytes(rom.files[lut[k + '.ncgr']]),
                                 bytes(rom.files[lut[k + '.nclr']]))
    except Exception:
        continue
    for ci in range(sp.ncer.num_cells):
        if not sp.ncer.cells[ci]['num_objects']:
            continue
        W, H, idx, ref = sp.canvas(ci)
        if abs(W - nw) > 6 or abs(H - nh) > 6:
            continue
        im = sp.image(idx)
        bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        cand = blur(bg.convert('RGB').convert('L'))
        if cand.size != target.size:
            cand = cand.resize(target.size, Image.LANCZOS)
            cand = blur(cand)
        res.append((score(cand, target), b, ci, W, H))
res.sort(reverse=True)
for s, b, ci, W, H in res[:8]:
    print(f'  {s:.4f}  {b} cell {ci}  {W}x{H}')
