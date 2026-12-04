"""Match glyphs in a melonDS screenshot against 1414.bin, to recover the map.

The diary page draws 16x16 glyphs.  The screenshot is a crop, possibly scaled;
this finds the ink grid, cuts cells, and reports which font index each cell
matches best.
"""
import sys
from PIL import Image

FONT = 'extracted/files/1414.bin'
d = open(FONT, 'rb').read()
NGLYPH = len(d) // 32


def glyph_bits(i):
    b = d[i * 32:(i + 1) * 32]
    rows = []
    for y in range(16):
        bits = (b[y * 2] << 8) | b[y * 2 + 1]
        rows.append([(bits >> (15 - x)) & 1 for x in range(16)])
    return rows


GL = [glyph_bits(i) for i in range(NGLYPH)]


def main(path, cells=8, scale=2):
    im = Image.open(path).convert('RGB')
    W, H = im.size
    px = im.load()
    # ink = anything clearly darker than the paper
    def ink(x, y):
        r, g, b = px[x, y]
        return (r + g + b) < 480
    # rows with ink
    rows = [y for y in range(H) if any(ink(x, y) for x in range(W))]
    if not rows:
        print('no ink')
        return
    # group rows into lines separated by blank rows
    lines = []
    start = rows[0]
    prev = rows[0]
    for y in rows[1:]:
        if y - prev > 3:
            lines.append((start, prev))
            start = y
        prev = y
    lines.append((start, prev))
    print('text lines:', lines)

    y0, y1 = lines[0]
    cols = [x for x in range(W) if any(ink(x, y) for y in range(y0, y1 + 1))]
    x0, x1 = cols[0], cols[-1]
    print(f'first line bbox x {x0}..{x1} y {y0}..{y1}'
          f'  ({(x1 - x0 + 1) / cells:.1f}px per cell)')

    for n in range(cells):
        # cut one cell, downscale by `scale`, binarize
        cx0 = x0 + round(n * (x1 - x0 + 1) / cells)
        cx1 = x0 + round((n + 1) * (x1 - x0 + 1) / cells)
        cell = im.crop((cx0, y0, cx1, y1 + 1))
        cell = cell.resize((16, 16), Image.BILINEAR)
        cp = cell.load()
        mask = [[1 if sum(cp[x, y]) / 3 < 160 else 0 for x in range(16)]
                for y in range(16)]
        best = []
        for i, g in enumerate(GL):
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    diff = 0
                    for y in range(16):
                        for x in range(16):
                            yy, xx = y - dy, x - dx
                            v = g[yy][xx] if 0 <= yy < 16 and 0 <= xx < 16 else 0
                            diff += mask[y][x] != v
                    best.append((diff, i))
        best.sort()
        print(f'cell {n}: ' + ', '.join(f'{i}({s})' for s, i in best[:4]))


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8)
