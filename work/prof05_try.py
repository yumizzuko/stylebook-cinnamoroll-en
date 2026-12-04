"""Prototype for repainting the profile-edit field labels (prof_05).

The labels are white kana on an orange tab that is baked into the background
tilemap.  This finds every tab (top border = one row of palette index 2, body =
index 1, bottom border = one row of index 7), clears the body and draws an
English label in 5x7 white, aligned to the 8x8 cell grid so one letter template
serves every label.
"""
import sys

sys.path.insert(0, 'work')
sys.path.insert(0, 'tools')

import ndspy.rom                    # noqa: E402
import patch_bg                     # noqa: E402
import paint                        # noqa: E402
from PIL import Image               # noqa: E402

ROM = 'Style Book - Cinnamoroll (Japan).nds'

LABELS = [
    'NICKNAME', 'FACE', 'SURNAME', 'NAME', 'BIRTHDAY', 'STAR SIGN',
    'BLOOD TYPE', 'HEIGHT', 'CHARM POINT', 'TALENT', 'HOBBY',
    'FAVORITE', 'FAVORITE', 'FAVORITE', 'MY DREAM', 'SELF INTRO',
    'FAV CHARA', 'SIGN SETTING',
]


def load():
    rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
    lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}
    s = patch_bg.ScreenSet(bytes(rom.files[lut['prof_05.nscr']]),
                           bytes(rom.files[lut['prof_05.ncgr']]),
                           bytes(rom.files[lut['prof_05.nclr']]))
    patch_bg.VIEW = (s.map.width, s.map.height)
    return s


def grid(s):
    """(idx, bank) per pixel, bank None where the cell is another bank."""
    W, H = s.map.width, s.map.height
    idx = [[None] * W for _ in range(H)]
    bank = [[None] * W for _ in range(H)]
    for ty in range(H // 8):
        for tx in range(W // 8):
            e = s.entry(tx, ty)
            if e is None:
                continue
            cells = s.cell_indices(ty * (W // 8) + tx)
            b = (e >> 12) & 0xF
            for sy in range(8):
                for sx in range(8):
                    idx[ty * 8 + sy][tx * 8 + sx] = cells[sy * 8 + sx]
                    bank[ty * 8 + sy][tx * 8 + sx] = b
    return idx, bank


def white_blobs(idx, bank):
    """Bounding boxes of the white lettering, one box per label."""
    H, W = len(idx), len(idx[0])
    seen = [[False] * W for _ in range(H)]
    blobs = []
    for y in range(H):
        for x in range(W):
            if seen[y][x] or idx[y][x] != 15 or bank[y][x] != 0:
                continue
            stack, pts = [(x, y)], []
            seen[y][x] = True
            while stack:
                px_, py = stack.pop()
                pts.append((px_, py))
                for dy in range(-3, 4):
                    for dx in range(-3, 4):
                        X, Y = px_ + dx, py + dy
                        if not (0 <= X < W and 0 <= Y < H):
                            continue
                        if seen[Y][X] or idx[Y][X] != 15 or bank[Y][X] != 0:
                            continue
                        seen[Y][X] = True
                        stack.append((X, Y))
            blobs.append((min(p[0] for p in pts), min(p[1] for p in pts),
                          max(p[0] for p in pts), max(p[1] for p in pts)))
    return blobs


def find_tabs(idx, bank):
    """Every orange label tab: (top, bottom, left, right).

    The tab body is one flat run of palette index 1, so the tabs are simply the
    connected index-1 regions that are big enough and hold white lettering.
    """
    H, W = len(idx), len(idx[0])
    seen = [[False] * W for _ in range(H)]
    tabs = []
    for y in range(H):
        for x in range(W):
            if seen[y][x] or idx[y][x] != 1 or bank[y][x] != 0:
                continue
            stack, pts = [(x, y)], []
            seen[y][x] = True
            while stack:
                px_, py = stack.pop()
                pts.append((px_, py))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    X, Y = px_ + dx, py + dy
                    if not (0 <= X < W and 0 <= Y < H):
                        continue
                    if seen[Y][X] or idx[Y][X] != 1 or bank[Y][X] != 0:
                        continue
                    seen[Y][X] = True
                    stack.append((X, Y))
            x0 = min(p[0] for p in pts)
            x1 = max(p[0] for p in pts)
            y0 = min(p[1] for p in pts)
            y1 = max(p[1] for p in pts)
            if x1 - x0 < 30 or y1 - y0 < 8:
                continue
            if not any(idx[Y][X] == 15 for Y in range(y0, y1 + 1)
                       for X in range(x0, x1 + 1)):
                continue
            tabs.append((y0, y1, x0, x1))
    tabs.sort()
    return tabs


def main():
    s = load()
    idx, bank = grid(s)
    tabs = find_tabs(idx, bank)
    print(len(tabs), 'tabs')
    for t, b, l, r in tabs:
        print(f'  y {t}..{b}  x {l}..{r}  ({b - t - 1} rows, {r - l + 1} px)')

    im = s.image_rgb()
    px = im.load()
    fill = s.palette(0)[1]          # the tab body, orange (255,172,90)
    white = s.palette(0)[15]
    for (t, b, l, r), word in zip(tabs, LABELS):
        for y in range(t + 1, b):
            for x in range(l, r + 1):
                if bank[y][x] == 0:
                    px[x, y] = fill
        m = paint.mask(word, '5x7', 1, 3)         # 8 px per glyph
        ox = ((l + 3 + 7) // 8) * 8
        oy = ((t + 1 + 7) // 8) * 8
        if oy + len(m) > b:
            oy = b - len(m)
        if ox + len(m[0]) > r + 1:
            print(f'  !! {word!r} needs {len(m[0])} px, tab is {r - l + 1}')
        for y in range(len(m)):
            for x in range(len(m[0])):
                if m[y][x] and ox + x <= r and oy + y <= b:
                    px[ox + x, oy + y] = white
        print(f'  {word:14s} at {ox},{oy}  width {len(m[0])}')

    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(
        'work/out/prof05_try.png')
    try:
        written, far, snapped, merged = s.apply_image(im)
        print('apply_image OK', written, far, snapped, merged)
    except ValueError as exc:
        print('apply_image FAILED:', exc)


if __name__ == '__main__':
    main()
