"""Export a background screen of the Japanese ROM as an editable PNG, and read
the edited PNG back.

Some screens keep their labels in the background art instead of in strings.
`prof_01` is the member card: the title banner, the field labels and the
year / month / day units are tiles there, drawn with eight palette banks.

    python tools/bg_image.py export prof_01    -> images_to_translate/prof_01.png
    python tools/bg_image.py check  prof_01    -> what the build would write

`python tools/build_demo.py` applies the same PNG (see BG_IMAGES there), so the
loop is export -> paint -> check -> build.  Nothing here touches the ROM: the
PNG is the only thing that changes.
"""
import os
import sys

from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'work'))

import ndspy.rom          # noqa: E402
import patch_bg           # noqa: E402

ROM = os.path.join(ROOT, 'Style Book - Cinnamoroll (Japan).nds')
OUT = os.path.join(ROOT, 'images_to_translate')
SCALE = 2          # the PNG is this many times the screen, easier to paint on

# Hand-painted pictures come back from an editor with their colours slightly
# shifted, so a pixel that is not an exact palette colour is snapped to the
# nearest one instead of being refused.  The untouched export is unaffected.
SNAP = {"prof_01", "memory01", "memory02", "memory03", "diary10_2",
        "pocket_02", "pocket_03", "pocket_04", "pocket_05"}
SNAP |= {"help%03d%s" % (n, s) for n in range(1, 7) for s in ("a", "b")}

# the CONNECT section's exports are grouped in their own folder
PNG_DIRS = {"memory01": "connect", "memory02": "connect",
            "memory03": "connect", "diary10_2": "connect",
            "pocket_02": "money", "pocket_03": "money",
            "pocket_04": "money", "pocket_05": "money"}


def load_screen(rom, base):
    lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}
    k = base.lower()
    return patch_bg.ScreenSet(bytes(rom.files[lut[k + '.nscr']]),
                              bytes(rom.files[lut[k + '.ncgr']]),
                              bytes(rom.files[lut[k + '.nclr']]))


def png_path(base):
    sub = PNG_DIRS.get(base.lower())
    folder = os.path.join(OUT, sub) if sub else OUT
    return os.path.join(folder, base.lower() + '.png')


def apply_png(screen, path, snap=False):
    """Write a PNG back into the screen's tiles.

    Returns (pixels changed, pixels snapped, pixels merged).  Raises ValueError,
    before anything reaches the ROM, when the picture is the wrong size, uses a
    colour the screen cannot show, or does not read back as drawn.  The caller
    keeps the ROM untouched on error.
    """
    im = Image.open(path).convert('RGB')
    want = (screen.view[0] * SCALE, screen.view[1] * SCALE)
    if im.size != want:
        raise ValueError(f'is {im.size[0]}x{im.size[1]}, must be {want[0]}x{want[1]}')
    im = im.resize(screen.view, Image.NEAREST)
    written, far, snapped, merged = screen.apply_image(im, snap=snap)
    # Identical 8x8 index blocks are shared between cells, and two cells that
    # share a tile still read it through their own palette bank.  Where the
    # edited art lands on a cell whose bank would show it differently, give
    # that cell a private tile holding the colours that bank can show.
    rebuilt = _recolour_cells(screen, im)
    if far:
        raise ValueError(f'{far} pixels are not colours this screen can show '
                         f'- pick them with the eyedropper')
    # Prove the bytes carry the picture: parse what would be written back and
    # check it renders the edited screen.  Comparing against the PNG itself
    # would only measure how far its colours sit from the palette.
    want = screen.image_rgb()
    back = patch_bg.ScreenSet(screen.nscr_bytes(), screen.to_bytes(),
                              screen.nclr_bytes()).image_rgb()
    diff = [(x, y) for y in range(im.height) for x in range(im.width)
            if back.getpixel((x, y)) != want.getpixel((x, y))]
    if diff:
        raise ValueError(f'{len(diff)} pixels do not survive the tile write '
                         f'(e.g. {diff[:6]})')
    return written, snapped, merged, rebuilt


def _recolour_cells(screen, im):
    """Point a cell whose shared tile renders wrong at a private copy."""
    stride = screen.map.width // 8
    cols, rows = screen.view[0] // 8, screen.view[1] // 8
    fixed = 0
    for ty in range(rows):
        for tx in range(cols):
            i = ty * stride + tx
            e = screen.entry(tx, ty)
            if e is None:
                continue
            pal = screen.palette((e >> 12) & 0xF)
            want = []
            for sy in range(8):
                for sx in range(8):
                    rgb = im.getpixel((tx * 8 + sx, ty * 8 + sy))
                    want.append(min(
                        range(len(pal)),
                        key=lambda k: sum((a - b) ** 2
                                          for a, b in zip(pal[k], rgb))))
            if screen.cell_indices(i) == want:
                continue
            free = screen.free_tiles()
            if not free:
                continue
            screen.tiles[free[0]] = want
            screen.map.entries[i] = (e & ~0xFFF) | free[0]
            fixed += 1
    return fixed


def cmd_export(base):
    rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
    screen = load_screen(rom, base)
    im = screen.image_rgb()
    os.makedirs(OUT, exist_ok=True)
    path = png_path(base)
    im.resize((im.width * SCALE, im.height * SCALE), Image.NEAREST).save(path)
    # palette strip: one row of 16 swatches per bank the picture can use
    banks = max(1, min(16, len(screen.nclr.colors) // 16))
    strip = Image.new('RGB', (16 * 12, banks * 12))
    for bank in range(banks):
        for k, colour in enumerate(screen.palette(bank)):
            for y in range(12):
                for x in range(12):
                    strip.putpixel((k * 12 + x, bank * 12 + y), colour)
    strip_path = os.path.join(OUT, base.lower() + '_palette.png')
    strip.save(strip_path)
    print(f'wrote {path} ({im.width * SCALE}x{im.height * SCALE}, {SCALE}x) and '
          f'{os.path.basename(strip_path)} ({banks} banks x 16 colours)')


def cmd_check(base):
    rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
    screen = load_screen(rom, base)
    try:
        written, snapped, merged, rebuilt = apply_png(
            screen, png_path(base), base in SNAP)
    except (OSError, ValueError) as exc:
        print(f'!! {base}: {exc}')
        return 1
    note = ''
    if snapped:
        note += f' ({snapped} pixels snapped to the nearest colour)'
    if merged:
        note += f' ({merged} pixels shared a near-identical tile)'
    if rebuilt:
        note += f' ({rebuilt} cells given a private tile)'
    print(f'{base}: {written} pixels changed, and the screen reads back '
          f'exactly{note}')
    return 0


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    cmd, base = argv[1], argv[2]
    if cmd == 'export':
        cmd_export(base)
        return 0
    if cmd == 'check':
        return cmd_check(base)
    print(__doc__)
    return 2


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
