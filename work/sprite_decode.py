"""Decode NCER cells correctly (OAM x/y are sprite CENTRE) and render each cell."""
import sys, os, struct
sys.path.insert(0, 'tools')
from nitro2d import NCER, NCGR, NCLR
import ndspy.rom
from PIL import Image

ROM = "Style Book - Cinnamoroll (Japan).nds"
_rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
_lut = {}
for i, n in enumerate(_rom.filenames.files):
    _lut.setdefault(n.lower(), i)

def romset(base):
    out = {}
    for ext in ('NCER', 'NCGR', 'NCLR'):
        i = _lut.get((base + '.' + ext).lower())
        if i is None:
            return None
        out[ext] = bytes(_rom.files[i])
    return out

SHAPE_SIZES = {
    0: [(8, 8), (16, 16), (32, 32), (64, 64)],
    1: [(16, 8), (32, 8), (32, 16), (64, 32)],
    2: [(8, 16), (8, 32), (16, 32), (32, 64)],
}

def s9(v):
    v &= 0x1FF
    return v - 512 if v >= 256 else v

def objects(ncer, ci):
    """Yield (x_center,y_center,w,h,tile,pal,flipx,flipy,is8bpp)."""
    out = []
    for w0, w1, w2 in ncer.cell_oams(ci):
        shape = (w0 >> 14) & 3
        size = (w1 >> 14) & 3
        if shape == 3:
            continue
        w, h = SHAPE_SIZES[shape][size]
        y = s9(w0)
        x = s9(w1)
        fx = (w1 >> 12) & 1
        fy = (w1 >> 13) & 1
        is8 = (w0 >> 13) & 1
        out.append(dict(x=x, y=y, w=w, h=h, tile=w2 & 0x3FF,
                        pal=(w2 >> 12) & 0xF, fx=fx, fy=fy, is8=is8))
    return out

def cell_image(ncer, ncgr, nclr, ci, pad=1):
    objs = objects(ncer, ci)
    if not objs:
        return None, objs
    boxes = []
    for o in objs:
        left = o['x']
        top = o['y']
        boxes.append((left, top, o))
    minx = min(b[0] for b in boxes)
    miny = min(b[1] for b in boxes)
    maxx = max(b[0] + b[2]['w'] for b in boxes)
    maxy = max(b[1] + b[2]['h'] for b in boxes)
    cw, ch = maxx - minx, maxy - miny
    img = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    px = img.load()
    bpp = ncgr.bpp
    for left, top, o in boxes:
        colors = nclr.palette(0 if o['is8'] else o['pal'], 8 if o['is8'] else 4)
        tw = o['w'] // 8
        for ty in range(o['h'] // 8):
            for tx in range(tw):
                ti = o['tile'] + ty * tw + tx
                if ti >= len(ncgr.tiles):
                    continue
                tile = ncgr.tiles[ti]
                for yy in range(8):
                    for xx in range(8):
                        sx = 7 - xx if o['fx'] else xx
                        sy = 7 - yy if o['fy'] else yy
                        c = tile[sy * 8 + sx]
                        if c == 0 or c >= len(colors):
                            continue
                        r, g, b = colors[c]
                        X = left - minx + tx * 8 + xx
                        Y = top - miny + ty * 8 + yy
                        if 0 <= X < cw and 0 <= Y < ch:
                            px[X, Y] = (r, g, b, 255)
    return img, objs

def main():
    base = sys.argv[1]
    s = romset(base)
    ncer = NCER(s['NCER']); ncgr = NCGR(s['NCGR']); nclr = NCLR(s['NCLR'])
    n = len(ncer.cells)
    print(f"{base}: {n} cells, {len(ncgr.tiles)} tiles, bpp {ncgr.bpp}")
    imgs = []
    for i in range(n):
        im, objs = cell_image(ncer, ncgr, nclr, i)
        print(f"  cell {i}: {len(objs)} objs -> {im.size if im else None}")
        if im:
            imgs.append(im)
    gap = 6
    W = sum(i.width for i in imgs) + gap * (len(imgs) - 1)
    H = max(i.height for i in imgs)
    sheet = Image.new('RGBA', (W, H), (60, 60, 60, 255))
    x = 0
    for im in imgs:
        sheet.alpha_composite(im, (x, 0))
        x += im.width + gap
    sc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    out = f"work/strings_report/renders/dec_{base}.png"
    sheet.resize((sheet.width * sc, sheet.height * sc), Image.NEAREST).save(out)
    print("->", out, sheet.size)

if __name__ == '__main__':
    main()
