"""Export the diary's stamp picker tiles as PNGs, and read the painted ones back.

The stamp picker is not a sprite set: it is the `emoji01` background, 256x192,
with the ten stamp tiles drawn straight into its tiles.  There is no string and
no separate label layer, so the only way to translate a stamp is to repaint its
picture.  Each stamp is exported as its own cell at 8x, which is what
`images_to_translate/stamps/` holds:

    python tools/stamp_sheet.py export    -> writes the PNGs (and a preview)
    python tools/stamp_sheet.py check     -> what the build would write
    python tools/stamp_sheet.py export --force   -> overwrite painted PNGs

`python tools/build_demo.py` composes the PNGs that are present back into the
screen, so the loop is export -> paint in IbisPaint -> check -> build.  A cell
whose PNG is missing keeps the Japanese it already has, and deleting the whole
folder leaves `emoji01` untouched.
"""
import collections
import json
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'work'))

import ndspy.rom          # noqa: E402
import patch_bg           # noqa: E402
import bg_image           # noqa: E402

ROM = os.path.join(ROOT, 'Style Book - Cinnamoroll (Japan).nds')
SCREEN = 'emoji01'
DIR = os.path.join(ROOT, 'images_to_translate', 'stamps')
SCALE = 8                 # each PNG is this many times its cell

# The grid: three 34x34 columns by three rows, then one cell centred under the
# middle column.  The cells tile the blue frame exactly (3 * 34 = 102 px).
X0, Y0, CELL = 141, 13, 34
CELLS = [('stamp_%02d.png' % (i + 1), X0 + c * CELL, Y0 + r * CELL)
         for i, (c, r) in enumerate([(0, 0), (1, 0), (2, 0),
                                     (0, 1), (1, 1), (2, 1),
                                     (0, 2), (1, 2), (2, 2),
                                     (1, 3)])]

README = """\
Stamp picker tiles (emoji01)
============================

Each stamp_XX.png is one tile of the diary's stamp picker, exported at {scale}x
({px}x{px} px).  The kana are part of the picture, so paint the English straight
over them - keep the blue frame and the white inner square as they are.

What each stamp says
--------------------

Every tile is one word drawn into the art - there is no sentence on this screen.
The kana are hand-drawn into the picture, and in several stamps the illustration
is drawn in the SAME blue as the kana, which makes single tiles hard to read on
their own.  Read as a set they are the ten words of a primary-school timetable,
and that is what the confidence column records:

  high   = the kana are legible stroke by stroke (or were read on the real
           screen), and the picture says the same word
  medium = one stroke is hidden at this size, so the word rests on the set it
           belongs to

  file           Japanese        conf    English        the picture
  ------------   -------------   -----   ------------   ----------------------
  stamp_01.png   こくご          high    JAPANESE       a textbook with a bookmark
                                 (school        ribbon (the school subject,
                                 subject)       not the country)
  stamp_02.png   さんすう        high    MATHS          a round shape crossed by a bar
  stamp_03.png   りか            high    science        a flask of liquid (read on
                                                the real screen: り + か)
  stamp_04.png   しゃかい        high    SOCIAL         a wand shape with bubbles
  stamp_05.png   えいご          high    English        a big A and a book
  stamp_06.png   おんがく        high    music          musical notes
  stamp_07.png   ずこう          high    ART            a palette with a brush
  stamp_08.png   (HR)            high    (already       a keypad device whose screen
                                 Latin)         reads HR - no kana at all
  stamp_09.png   たんい          high    unit           a Km sign (units of measure)
  stamp_10.png   ほうかご        high    AFTER          a house with lit windows
                                                (after school = going home)

Every row except stamp_08's HR is Japanese; the HR is already Latin and needs no
redrawing.

Suggested English for the cell, shortest first (the white square is about 22 px
at 1x, so 4-7 letters is comfortable):

  JAPANESE · MATHS · SCIENCE · SOCIAL · ENGLISH · MUSIC · ART · HR · UNITS ·
  AFTER

  ("after school" is the full word for stamp_10; only AFTER fits the cell.  The
  HR of stamp_08 is already Latin - it is homeroom, ホームルーム, not hours.)

Longer forms that need two lines or a smaller hand: SOCIAL STUDIES, ARTS AND
CRAFTS, JAPANESE CLASS, AFTER SCHOOL.  "UNIT" is 単位 in the maths sense - the
stamp next to it is a Km sign.

The whole picker is one set: the primary-school timetable plus "after school" -
こくご, さんすう, りか, しゃかい, えいご, おんがく, ずこう, homeroom (HR, already
Latin), たんい and ほうかご.  Knowing the set is what settles the two rows that
cannot be read off the pixels alone:

  * stamp_04 was given as しゃかり.  り and い are near-identical at 8 px, and the
    only subject word that fits is しゃかい (社会, social studies).
  * stamp_07 was given as すこう.  The dakuten on ず is drawn as two slivers that
    disappear at this size (the same thing that hides ご in stamp_01), and
    ずこう (図工, arts and crafts) is the subject - the palette and brush agree.

My earlier guesses in this sheet (goldfish, soap bubbles, scoop, dinner, finger)
all came from ink that the illustration overlaps; the readings above replace them.

Rules that keep the build happy:

  * paint with colours from palette.png only (16 banks x 16 colours).  A colour
    that is not in the palette is snapped to its nearest neighbour and the
    build tells you how many pixels that was.
  * do not resize, crop or add layers that flatten at another size - the file
    must stay {px}x{px} px.  Saving as PNG at the same size is enough.
  * keep the picture fully opaque.  A transparent area comes back as black,
    because the screen has no alpha channel.
  * leave the area outside the white square alone; the cell is written back
    whole, frame included.

grid_preview.png shows the ten cells in their picker layout.

    python tools/stamp_sheet.py check     what the build would write
    python tools/build_demo.py            writes them into the ROM

A PNG you delete keeps the Japanese art it had.
"""


def load(rom):
    return bg_image.load_screen(rom, SCREEN)


def open_rom():
    return ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())


def cell_png(name):
    return os.path.join(DIR, name)


def existing():
    return [(name, x, y) for name, x, y in CELLS
            if os.path.exists(cell_png(name))]


def compose(screen):
    """The screen at bg_image's 2x working size with the painted cells on it."""
    base = screen.image_rgb()
    big = base.resize((base.width * 2, base.height * 2), Image.NEAREST)
    for name, x, y in existing():
        im = Image.open(cell_png(name)).convert('RGB')
        want = CELL * SCALE
        if im.size != (want, want):
            raise ValueError(f'{name} is {im.size[0]}x{im.size[1]}, '
                             f'must be {want}x{want} ({SCALE}x the {CELL} px '
                             f'cell) - do not resize it')
        big.paste(im.resize((CELL * 2, CELL * 2), Image.NEAREST),
                  (x * 2, y * 2))
    return big


def off_palette(screen, big):
    """Pixels whose colour is not exactly in the bank their tile is drawn with.

    `image_rgb()` renders every cell through its own palette bank, and a colour
    from another bank is close enough for the writer to keep it as an index - it
    just comes out as a different colour.  That is the trap in painting by eye,
    so the caller reports it instead of leaving it silent.
    """
    px = big.load()
    counts = collections.Counter()
    for name, x, y in existing():
        for by in range(CELL):
            for bx in range(CELL):
                tx, ty = (x + bx) // 8, (y + by) // 8
                e = screen.entry(tx, ty)
                if e is None:
                    continue
                pal = screen.palette((e >> 12) & 0xF)
                rgb = px[(x + bx) * 2, (y + by) * 2][:3]
                if rgb not in pal:
                    counts[rgb] += 1
    return sum(counts.values()), counts.most_common(4)


def apply(rom):
    """Compose the painted cells into emoji01.

    Returns (pixels changed, pixels snapped, cells merged, cells rebuilt) or
    None when there is nothing to do.  Raises ValueError before the ROM is
    touched when a PNG is the wrong size or the picture does not read back.
    """
    if not existing():
        return None
    screen = load(rom)
    big = compose(screen)
    tmp = os.path.join(ROOT, 'work', 'out', 'stamps_composed.png')
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    big.save(tmp)
    try:
        written, snapped, merged, rebuilt = bg_image.apply_png(
            screen, tmp, snap=True)
    finally:
        os.remove(tmp)
    offp, off_colours = off_palette(screen, big)
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == SCREEN + '.ncgr'),
                      screen.to_bytes())
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == SCREEN + '.nscr'),
                      screen.nscr_bytes())
    return written, snapped, merged, rebuilt, offp, off_colours


def cmd_export(force):
    rom = open_rom()
    screen = load(rom)
    im = screen.image_rgb()
    os.makedirs(DIR, exist_ok=True)
    wrote = skipped = 0
    for name, x, y in CELLS:
        path = cell_png(name)
        if os.path.exists(path) and not force:
            skipped += 1
            continue
        im.crop((x, y, x + CELL, y + CELL)).resize(
            (CELL * SCALE, CELL * SCALE), Image.NEAREST).save(path)
        wrote += 1
    # a 4x copy of the whole picker, to see the cells in their layout
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(
        os.path.join(DIR, 'grid_preview.png'))
    # every colour the picture can show, one row per palette bank
    banks = max(1, min(16, len(screen.nclr.colors) // 16))
    strip = Image.new('RGB', (16 * 16, banks * 16))
    for bank in range(banks):
        for k, colour in enumerate(screen.palette(bank)):
            for yy in range(16):
                for xx in range(16):
                    strip.putpixel((k * 16 + xx, bank * 16 + yy), colour)
    strip.save(os.path.join(DIR, 'palette.png'))
    with open(os.path.join(DIR, 'cells.json'), 'w', encoding='utf-8') as f:
        json.dump({'screen': SCREEN, 'cell': CELL, 'scale': SCALE,
                   'cells': [{'file': n, 'x': x, 'y': y,
                              'w': CELL, 'h': CELL} for n, x, y in CELLS]},
                  f, indent=2)
        f.write('\n')
    with open(os.path.join(DIR, 'README.txt'), 'w', encoding='utf-8') as f:
        f.write(README.format(scale=SCALE, px=CELL * SCALE))
    print(f'wrote {wrote} cell PNGs, {skipped} already painted (left alone), '
          f'plus grid_preview.png, palette.png and cells.json in {DIR}')


def cmd_check():
    rom = open_rom()
    try:
        counts = apply(rom)
    except (OSError, ValueError) as exc:
        print(f'!! {SCREEN}: {exc}')
        return 1
    if counts is None:
        print(f'{SCREEN}: no PNGs in {DIR}, nothing to write')
        return 0
    written, snapped, merged, rebuilt, offp, off_colours = counts
    note = ''
    if snapped:
        note += f' ({snapped} pixels snapped to the nearest colour)'
    if merged:
        note += f' ({merged} pixels shared a near-identical tile)'
    if rebuilt:
        note += f' ({rebuilt} cells given a private tile)'
    print(f'{SCREEN}: {written} pixels changed, and the screen reads back '
          f'exactly{note}')
    if offp:
        worst = ', '.join(f'#{r:02X}{g:02X}{b:02X} x{n}' for (r, g, b), n in off_colours)
        print(f'  {offp} painted pixels are not in their tile\'s palette bank '
              f'({worst}) - they will come out as the nearest colour there. '
              f'Pick from palette.png and turn anti-aliasing off.')
    return 0


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ''
    if cmd == 'export':
        cmd_export('--force' in argv[2:])
        return 0
    if cmd == 'check':
        return cmd_check()
    print(__doc__)
    return 2


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
