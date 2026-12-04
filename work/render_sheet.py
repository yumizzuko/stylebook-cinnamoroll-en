"""Render an NCGR/NCLR pair as a numbered tile sheet.

    python work/render_sheet.py <prefix> <out.png> [per_row] [scale]

Works for 4bpp and 8bpp tilesets, which is what the UI label sprites use.
"""

import struct
import sys

from PIL import Image, ImageDraw


def palette(d):
    depth = struct.unpack_from('<H', d, 0x18)[0]
    n = 16 if depth == 3 else 256
    out = []
    for i in range(n):
        c, = struct.unpack_from('<H', d, 0x28 + 2 * i)
        out.append((((c & 0x1F) << 3), ((c >> 5 & 0x1F) << 3),
                    ((c >> 10 & 0x1F) << 3)))
    return out


def render(prefix, out, per_row=16, scale=4):
    g = open(prefix + '.NCGR', 'rb').read()
    p = open(prefix + '.NCLR', 'rb').read()
    cols = palette(p)
    depth = g[0x1C]
    bpp = 4 if depth == 3 else 8
    size = 32 if bpp == 4 else 64
    ntiles = (len(g) - 0x28) // size
    rows = (ntiles + per_row - 1) // per_row
    im = Image.new('RGB', (per_row * 8, rows * 8), (255, 0, 255))
    px = im.load()
    for t in range(ntiles):
        tx, ty = (t % per_row) * 8, (t // per_row) * 8
        base = 0x28 + t * size
        for y in range(8):
            for x in range(8):
                if bpp == 4:
                    b = g[base + (y * 8 + x) // 2]
                    v = (b & 0xF) if x % 2 == 0 else (b >> 4)
                else:
                    v = g[base + y * 8 + x]
                px[tx + x, ty + y] = cols[v] if v < len(cols) else (255, 0, 255)
    im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    d = ImageDraw.Draw(im)
    for t in range(ntiles):
        d.text(((t % per_row) * 8 * scale + 1, (t // per_row) * 8 * scale), str(t),
               fill=(0, 0, 0))
    im.save(out)
    return ntiles, bpp


if __name__ == '__main__':
    pr = sys.argv[1]
    o = sys.argv[2]
    print(render(pr, o, int(sys.argv[3]) if len(sys.argv) > 3 else 16,
                 int(sys.argv[4]) if len(sys.argv) > 4 else 4))
