"""Write the CONNECT section's background screens as translated, editable PNGs.

The labels on memory01 (memory check, top), memory02 (memory check, bottom panel),
memory03 (save-data menu) and diary10_2 (recent diary panel) are baked into their
tilemaps.  This exports each screen, erases the kana and draws the English in the
same places, then writes the result at 2x into images_to_translate/connect/ so it
can still be touched up in any paint program.  tools/build_demo.py folds the PNG
back through bg_image.apply_png(), exactly like prof_01.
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
OUT = os.path.join(ROOT, 'images_to_translate', 'connect')

# screen colours (read from the untouched art)
M1_BG = (189, 230, 255)
M1_INK = (255, 255, 255)
M1_SIDE = (24, 139, 222)
M2_BG = (189, 238, 255)
M2_INK = (0, 115, 213)
M3_BG = (189, 238, 255)
M3_INK = (0, 115, 222)
M3_WHITE = (255, 255, 255)
D_BG = (189, 230, 255)
D_INK = (0, 172, 238)


def draw(px, text, x, y, colour, font='3x7', scale=2, gap=1, shadow=None):
    m = paint.mask(text, font, scale, gap)
    if shadow is not None:
        for yy in range(len(m)):
            for xx in range(len(m[0])):
                if m[yy][xx]:
                    px[x + xx + 1, y + yy + 1] = shadow
    for yy in range(len(m)):
        for xx in range(len(m[0])):
            if m[yy][xx]:
                px[x + xx, y + yy] = colour
    return len(m[0]), len(m)


def wipe(px, rect, colour):
    x0, y0, x1, y1 = rect
    for y in range(y0, y1):
        for x in range(x0, x1):
            px[x, y] = colour


def centred(x0, x1, width):
    return x0 + (x1 - x0 - width) // 2


OPS = {
    'memory01': [
        # rows sit 32 px apart; the panel alternates two band fills
        ('wipe', (12, 8, 142, 25), (189, 230, 255)),
        ('text', 'FRIEND LIST', 16, 10, M1_INK, '3x7', 2, 1),
        ('wipe', (12, 40, 142, 57), (164, 222, 255)),
        ('text', 'SCHEDULE', 16, 42, M1_INK, '3x7', 2, 1),
        ('wipe', (12, 72, 142, 89), (189, 230, 255)),
        ('text', 'DIARY', 16, 74, M1_INK, '3x7', 2, 1),
        ('wipe', (12, 105, 142, 122), (164, 222, 255)),
        ('text', 'POCKET MONEY', 16, 107, M1_INK, '3x7', 2, 1),
        # "あと [n] 人 / 日分" -> "MAX [n]" (+ DAYS where there is room)
        ('wipe', (168, 11, 200, 26), (189, 230, 255)),
        ('text', 'MAX', 174, 13, M1_SIDE, '3x5', 2, 1),
        ('wipe', (230, 11, 252, 26), (189, 230, 255)),
        ('wipe', (152, 43, 200, 58), (164, 222, 255)),
        ('text', 'MAX', 159, 45, M1_SIDE, '3x5', 2, 1),
        ('wipe', (222, 43, 250, 58), (164, 222, 255)),
        ('text', 'DAYS', 224, 45, M1_SIDE, '3x5', 2, 0),
        ('wipe', (152, 75, 200, 90), (189, 230, 255)),
        ('text', 'MAX', 159, 77, M1_SIDE, '3x5', 2, 1),
        ('wipe', (222, 75, 250, 90), (189, 230, 255)),
        ('text', 'DAYS', 224, 77, M1_SIDE, '3x5', 2, 0),
        ('wipe', (152, 108, 200, 123), (164, 222, 255)),
        ('text', 'MAX', 159, 110, M1_SIDE, '3x5', 2, 1),
        ('wipe', (222, 108, 250, 123), (164, 222, 255)),
        ('text', 'DAYS', 224, 110, M1_SIDE, '3x5', 2, 0),
        # "%使用中" -> "% USED"
        ('wipe', (198, 26, 250, 40), (189, 230, 255)),
        ('text', '% USED', 202, 28, M1_SIDE, '3x5', 2, 0),
        ('wipe', (198, 58, 250, 72), (164, 222, 255)),
        ('text', '% USED', 202, 60, M1_SIDE, '3x5', 2, 0),
        ('wipe', (198, 90, 250, 104), (189, 230, 255)),
        ('text', '% USED', 202, 92, M1_SIDE, '3x5', 2, 0),
        ('wipe', (198, 123, 250, 137), (164, 222, 255)),
        ('text', '% USED', 202, 125, M1_SIDE, '3x5', 2, 0),
    ],
    'memory02': [
        ('wipe', (32, 9, 155, 23), M2_BG),
        ('text', 'FRIENDS', 34, 11, M2_INK, '3x5', 2, 1),
        ('wipe', (32, 25, 155, 39), M2_BG),
        ('text', 'SCHEDULE', 34, 27, M2_INK, '3x5', 2, 1),
        ('wipe', (32, 41, 155, 55), M2_BG),
        ('text', 'DIARY', 34, 43, M2_INK, '3x5', 2, 1),
        ('wipe', (32, 57, 155, 71), M2_BG),
        ('text', 'COMMENTS', 34, 59, M2_INK, '3x5', 2, 1),
        ('wipe', (32, 73, 185, 87), M2_BG),
        ('text', 'SMILE POINTS', 34, 75, M2_INK, '3x5', 2, 1),
        # the tiny counters (人 / コ / 日 / コ) go; the SP line stays short
        ('wipe', (206, 9, 236, 23), M2_BG),
        ('wipe', (206, 25, 236, 39), M2_BG),
        ('wipe', (206, 41, 236, 55), M2_BG),
        ('wipe', (206, 57, 236, 71), M2_BG),
        ('wipe', (192, 86, 246, 104), M2_BG),
        ('text', 'SP', 200, 89, M2_INK, '3x5', 2, 1),
    ],
    'memory03': [
        ('wipe', (36, 25, 222, 43), M3_BG),
        ('text', 'CLEAR SOME DATA', 69, 29, M3_INK, '3x5', 2, 1),
        ('wipe', (34, 56, 125, 79), M3_WHITE),
        ('text', 'FRIENDS', 52, 62, M3_INK, '3x5', 2, 1),
        ('wipe', (130, 56, 221, 79), M3_WHITE),
        ('text', 'SCHEDULE', 145, 62, M3_INK, '3x5', 2, 1),
        ('wipe', (34, 86, 125, 109), M3_WHITE),
        ('text', 'DIARY', 56, 92, M3_INK, '3x5', 2, 1),
        ('wipe', (130, 86, 221, 109), M3_WHITE),
        ('text', 'MONEY', 156, 92, M3_INK, '3x5', 2, 1),
        ('wipe', (32, 136, 223, 167), M3_WHITE),
        ('text', 'RESET SAVE DATA', 68, 144, M3_INK, '3x7', 2, 1),
    ],
    'diary10_2': [
        # the banner is a rounded box from x 6 to 201, y 16 to 39; wiping a
        # plain rectangle spilled its blue over the green background above and
        # to the right, so only the old kana's band is cleared
        ('wipe', (26, 18, 184, 37), D_BG),
        ('text', 'RECENT DIARY', 58, 20, D_INK, '3x7', 2, 1),
    ],
}


def main():
    rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
    os.makedirs(OUT, exist_ok=True)
    for base, ops in OPS.items():
        screen = bg_image.load_screen(rom, base)
        im = screen.image_rgb()
        px = im.load()
        print(f'{base}: {im.size[0]}x{im.size[1]}')
        for op in ops:
            if op[0] == 'wipe':
                wipe(px, op[1], op[2])
            else:
                _, text, x, y, colour, font, scale, gap = op
                w, h = draw(px, text, x, y, colour, font, scale, gap)
                print(f'   {text!r} at {x},{y} ({w}x{h})')
        path = os.path.join(OUT, base + '.png')
        im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(path)
        print(f'   wrote {path}')
        # a 3x preview for the build report
        prev = os.path.join(ROOT, 'work', 'out', 'connect',
                            'png_' + base + '.png')
        im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(prev)


if __name__ == '__main__':
    main()
