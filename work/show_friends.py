"""Render the FRIENDS pass from the built ROM: the three menu buttons, the
signature sub-menu and the profile-edit field list."""
import sys

sys.path.insert(0, 'work')
sys.path.insert(0, 'tools')

import ndspy.rom                     # noqa: E402
import patch_art                     # noqa: E402
import patch_bg                      # noqa: E402
from PIL import Image, ImageDraw     # noqa: E402

ROM = 'work/out/stylebook_en_demo.nds'


def sprites(rom, lut, base, out):
    s = patch_art.SpriteSet(bytes(rom.files[lut[base + '.ncer']]),
                            bytes(rom.files[lut[base + '.ncgr']]),
                            bytes(rom.files[lut[base + '.nclr']]))
    ims = []
    for ci in range(len(s.ncer.cells)):
        _, _, idx, _ = s.canvas(ci, front_first=True)
        ims.append((ci, s.image(idx)))
    w = max(i.width for _, i in ims) + 20
    sheet = Image.new('RGB', (w, sum(i.height + 16 for _, i in ims) + 8),
                      (235, 235, 235))
    d = ImageDraw.Draw(sheet)
    y = 4
    for ci, im in ims:
        d.text((2, y), str(ci), fill=(0, 0, 0))
        sheet.paste(im, (18, y + 4), im)
        y += im.height + 16
    sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST)
    sheet.save(out)
    print(out, sheet.size)


def screen(rom, lut, base, out, crop=None):
    s = patch_bg.ScreenSet(bytes(rom.files[lut[base + '.nscr']]),
                           bytes(rom.files[lut[base + '.ncgr']]),
                           bytes(rom.files[lut[base + '.nclr']]))
    patch_bg.VIEW = (s.map.width, s.map.height)
    im = s.image_rgb()
    if crop:
        im = im.crop(crop)
    im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
    im.save(out)
    print(out, im.size)


def main():
    rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
    lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}
    sprites(rom, lut, 'prof_i2', 'work/out/check_prof_i2.png')
    sprites(rom, lut, 'signe_i3', 'work/out/check_signe_i3.png')
    screen(rom, lut, 'prof_05', 'work/out/check_prof_05_a.png', (0, 0, 256, 400))
    screen(rom, lut, 'prof_05', 'work/out/check_prof_05_b.png', (0, 400, 256, 800))
    screen(rom, lut, 'prof_05', 'work/out/check_prof_05_c.png',
           (0, 800, 256, 1136))
    screen(rom, lut, 'prof_05', 'work/out/check_prof_05_zodiac.png',
           (30, 285, 240, 440))
    screen(rom, lut, 'prof_05', 'work/out/check_prof_05_likes.png',
           (30, 620, 240, 790))
    screen(rom, lut, 'prof_10', 'work/out/check_prof_10.png')


if __name__ == '__main__':
    main()
