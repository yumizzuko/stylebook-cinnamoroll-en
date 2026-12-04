"""Write the pocket-money screens' backgrounds as translated, editable PNGs.

pocket_02 is the day's entry table (かもく / うちわけ / きんがく headers, the
today-total and money-left banners, and the 日 / 月 view tabs).  pocket_04 is
the calendar's weekday header.  Both bake their labels into the tilemap, so
each is exported, its kana erased and the English drawn in place, then written
at 2x into images_to_translate/money/ for touch-ups.  tools/build_demo.py
folds the PNG back through bg_image.apply_png(), like the CONNECT screens.
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)

import ndspy.rom            # noqa: E402
import bg_image             # noqa: E402
import paint                # noqa: E402

ROM = os.path.join(ROOT, 'Style Book - Cinnamoroll (Japan).nds')
OUT = os.path.join(ROOT, 'images_to_translate', 'money')

PINK = (246, 139, 139)
CREAM = (255, 255, 205)
BLUE = (189, 230, 255)
INK = (0, 115, 189)
DARK = (0, 90, 131)

# pocket_04's weekday header: one pill per column, yellow for the week,
# blue for Saturday and pink for Sunday
WEEK_BG = [(255, 246, 156)] * 5 + [(180, 205, 255), (255, 172, 172)]
WEEK_X = [(8, 38), (40, 70), (72, 102), (104, 134), (136, 166),
          (168, 198), (200, 229)]
WEEKDAYS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]


def draw(px, text, x, y, colour, font='3x7', scale=2, gap=1):
    m = paint.mask(text, font, scale, gap)
    for yy in range(len(m)):
        for xx in range(len(m[0])):
            if m[yy][xx]:
                px[x + xx, y + yy] = colour
    return len(m[0]), len(m)


# Each 8x8 cell of these screens carries its own 16-colour bank, and the pink
# panel's kana never reached the cells that use the blue bank.  A label that
# is wider than the original therefore has to take the nearest colour of each
# cell's bank, or it would drop to whatever hue that bank does have.
def bank_colour(screen, cache, x, y, colour):
    stride = screen.map.width // 8
    e = screen.entry(x // 8, y // 8)
    bank = (e >> 12) & 0xF if e is not None else 0
    if (bank, colour) not in cache:
        pal = screen.palette(bank)
        cache[bank, colour] = min(
            pal[1:], key=lambda c: sum((a - b) ** 2 for a, b in zip(c, colour)))
    return cache[bank, colour]


def draw_auto(screen, cache, px, text, x, y, colour, font, scale, gap):
    m = paint.mask(text, font, scale, gap)
    for yy in range(len(m)):
        for xx in range(len(m[0])):
            if m[yy][xx]:
                px[x + xx, y + yy] = bank_colour(screen, cache, x + xx, y + yy,
                                                 colour)
    return len(m[0]), len(m)


def wipe(px, rect, colour):
    x0, y0, x1, y1 = rect
    for y in range(y0, y1):
        for x in range(x0, x1):
            px[x, y] = colour


OPS = {
    'pocket_02': [
        # header row
        ('wipe', (9, 27, 38, 37), PINK),
        ('text', 'TYPE', 9, 27, DARK, '3x5', 2, 1),
        ('wipe', (41, 27, 166, 37), CREAM),
        ('text', 'NOTE', 88, 27, INK, '3x5', 2, 1),
        ('wipe', (169, 27, 229, 37), BLUE),
        # the amount column's cells use a bank that has no (0, 115, 189)
        ('text', 'AMOUNT', 176, 27, DARK, '3x5', 2, 1),
        # today's total and the money left
        ('wipe', (9, 139, 166, 157), CREAM),
        ('text', 'TODAY TOTAL', 44, 141, INK, '3x7', 2, 1),
        ('wipe', (9, 161, 166, 179), PINK),
        ('text', 'MONEY LEFT', 48, 163, INK, '3x7', 2, 1),
        # the 日 / 月 view tabs on the right edge
        ('wipe', (236, 99, 251, 112), (255, 255, 255)),
        ('text', 'D', 240, 100, INK, '3x5', 2, 1),
        ('wipe', (236, 130, 251, 143), (131, 213, 246)),
        ('text', 'M', 240, 131, (255, 255, 255), '3x5', 2, 1),
    ],
    'pocket_04': [],
    'pocket_05': [
        ('wipe', (9, 5, 135, 20), (65, 164, 246)),
        ('text', 'MONEY IN', 41, 8, (255, 255, 255), '3x5', 2, 1),
        ('wipe', (9, 50, 135, 65), PINK),
        ('text', 'MONEY OUT', 37, 53, (255, 255, 255), '3x5', 2, 1),
        ('wipe', (11, 143, 130, 162), (255, 172, 74)),
        ('text', 'THIS MONTH', 31, 148, CREAM, '3x5', 2, 1),
        ('wipe', (11, 166, 130, 187), (255, 172, 74)),
        ('text', 'MONEY LEFT', 31, 172, CREAM, '3x5', 2, 1),
    ],
    'pocket_03': [
        ('wipe', (10, 9, 246, 31), (65, 164, 246)),
        ('text', 'MONEY IN', 96, 13, (255, 255, 255), '3x7', 2, 1),
        ('wipe', (10, 67, 246, 86), PINK),
        ('text', 'MONEY OUT', 92, 70, (255, 255, 255), '3x7', 2, 1),
    ],
}

# pocket_03's two category panels: (label, row y, column, ink).  The pink
# panel's cells at x 104..127 use the blue palette bank, so a red label has to
# stop at x 103; the right column stops at 223 for the same reason.
# (words in order of preference, row y, column, ink).  A row's label can only
# use the cells whose palette bank holds that ink, and that run differs from
# row to row, so the first word that fits is the one drawn.
POCKET3_ROWS = [
    (['POCKET', 'ALLOWANCE'], 39, 0, (65, 164, 246)),
    (['OTHER'], 39, 1, (65, 164, 246)),
    (['TRAVEL', 'TRANSPORT'], 93, 0, PINK), (['FOOD'], 93, 1, PINK),
    (['PHONE'], 117, 0, PINK), (['GEAR', 'SUPPLIES'], 117, 1, PINK),
    (['BOOKS', 'MANGA'], 141, 0, PINK), (['CDS', 'CD GAME'], 141, 1, PINK),
    (['BEAUTY', 'COSMETICS'], 165, 0, PINK), (['OTHER'], 165, 1, PINK),
]


def fit_end(screen, y, x, ink, limit):
    """Right edge a label starting at x may reach on this row."""
    ty0, ty1 = y // 8, (y + 12) // 8
    end = x + 8
    while end < limit:
        tx = end // 8
        if not all(ink in screen.palette((screen.entry(tx, ty) >> 12) & 0xF)
                   for ty in range(ty0, ty1 + 1) if screen.entry(tx, ty)):
            break
        end += 8
    return min(end, limit)


def main():
    rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
    os.makedirs(OUT, exist_ok=True)
    # pocket_04's header: one short word per column, 8 px tall cells
    for k, (word, (x0, x1)) in enumerate(zip(WEEKDAYS, WEEK_X)):
        OPS['pocket_04'].append(('wipe', (x0 + 1, 16, x1, 23), WEEK_BG[k]))
        OPS['pocket_04'].append(('text', word, x0 + 1, 17, INK, '3x5', 1, 1))

    screen = bg_image.load_screen(rom, 'pocket_03')
    for words, y, col, ink in POCKET3_ROWS:
        x0 = 49 if col == 0 else 161
        limit = 128 if col == 0 else 246
        x1 = 111 if col == 0 else 191   # last cell whose bank holds the ink
        # the erase runs to the cell edge so no kana survives past the label
        OPS['pocket_03'].append(('wipe', (x0, y - 5, limit, y + 16), CREAM))
        word = min(words, key=len)
        for cand in words:
            if 3 + 8 * (len(cand) - 1) <= x1 - x0:
                word = cand
                break
        OPS['pocket_03'].append(
            ('text', word, x0, y + 2, ink, '3x5', 2, 1))
        print(f'   row {y}: {word!r} span {x0}..{x1}')

    for base, ops in OPS.items():
        screen = bg_image.load_screen(rom, base)
        im = screen.image_rgb()
        px = im.load()
        print(f'{base}: {im.size[0]}x{im.size[1]}')
        cache = {}
        for op in ops:
            if op[0] == 'wipe':
                wipe(px, op[1], op[2])
            elif op[0] == 'text_auto':
                _, text, x, y, colour, font, scale, gap = op
                w, h = draw_auto(screen, cache, px, text, x, y, colour,
                                 font, scale, gap)
                print(f'   {text!r} at {x},{y} ({w}x{h})')
            else:
                _, text, x, y, colour, font, scale, gap = op
                w, h = draw(px, text, x, y, colour, font, scale, gap)
                print(f'   {text!r} at {x},{y} ({w}x{h})')
        path = os.path.join(OUT, base + '.png')
        im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(path)
        print(f'   wrote {path}')


if __name__ == '__main__':
    main()
