"""Render Nitro sprite sets (NCER cells + NCGR tiles + NCLR palette) cell by cell.

Usage:
  python work/ncer_render.py <rom> <setname> <out.png> [scale] [cols]
  python work/ncer_render.py --list <rom>            # list NCER-bearing sets
"""
import struct, sys, os, re
from PIL import Image
import ndspy.nds


def rom_files(rom):
    r = ndspy.nds.NintendoDS(open(rom, 'rb').read(), True)
    return [bytes(f) for f in r.files]


def find_sets(files, names):
    """Return {setname: {'NCER':idx,'NCGR':idx,'NCLR':idx,'NANR':idx}}"""
    idx = {}
    for i, f in enumerate(files):
        if not (f[:4] == b'RGCN' or f[:4] == b'RLCN' or f[:4] == b'RECN' or f[:4] == b'RNAN'):
            continue
    sets = {}
    for i, n in enumerate(names):
        m = re.match(r'^(.*)\.(NCER|NCGR|NCLR|NANR)$', n)
        if m:
            sets.setdefault(m.group(1), {})[m.group(2)] = i
    return sets


def palette(d):
    depth = struct.unpack_from('<H', d, 0x18)[0]
    n = 16 if depth == 3 else 256
    out = []
    for i in range(n):
        c, = struct.unpack_from('<H', d, 0x28 + 2 * i)
        r = ((c & 0x1F) << 3) | ((c & 0x1F) >> 2)
        g = (((c >> 5) & 0x1F) << 3) | (((c >> 5) & 0x1F) >> 2)
        b = (((c >> 10) & 0x1F) << 3) | (((c >> 10) & 0x1F) >> 2)
        out.append((r, g, b))
    return out


def ncer_cells(d):
    """Parse NCER cell bank. Returns list of (w, h, oam_entries)."""
    # generic NNS G2D: 0x00 magic, 0x04 BOM, 0x06 ver, 0x08 filesize, 0x0A hdr size,
    # 0x0C numBlocks, then block offsets. Cell bank puts numCells in block 0 area.
    hdrsize = struct.unpack_from('<H', d, 0x0A)[0]
    nblocks = struct.unpack_from('<H', d, 0x0C)[0]
    offs = [struct.unpack_from('<I', d, 0x08 + hdrsize + 4 * i)[0] for i in range(nblocks)]
    # block 0 = cell info section header (magic 'CEBK')
    bo = offs[0]
    nb = struct.unpack_from('<H', d, bo + 0x0C)[0]  # num banks
    banks = []
    p = bo + struct.unpack_from('<H', d, bo + 0x0A)[0]  # skip block header size
    # simpler: NCER block0 layout: 0x00 'CEBK', 0x04 blocksize(u32), 0x08 numBanks(u16),
    # 0x0A bankOffsets[] (u16 each)
    nb = struct.unpack_from('<H', d, bo + 0x08)[0]
    bands = []
    for i in range(nb):
        off = struct.unpack_from('<H', d, bo + 0x0A + 2 * i)[0]
        banks.append(bo + off)
    cells = []
    for b in banks:
        n = struct.unpack_from('<H', d, b + 0x04)[0]
        p = b + 0x08
        for i in range(n):
            base = p + 8 * i
            if base + 8 > len(d):
                break
            nOAM = d[base]
            # 0x01 debug, 0x02 w, 0x03 h. attr in 0x04 u16, oam at base+0x08, 6B each
            attr, = struct.unpack_from('<H', d, base + 0x04)
            w, h = 8 + 8 * (attr & 0x3), 8 + 8 * ((attr >> 2) & 0x3)
            oam = []
            for j in range(nOAM):
                o = base + 0x08 + 6 * j
                if o + 6 > len(d):
                    break
                yoff = struct.unpack_from('<h', d, o)[0]
                xoff = struct.unpack_from('<h', d, o + 2)[0]
                a0, a1 = struct.unpack_from('<HH', d, o + 4 - 2 + 2)  # placeholder
                r0, = struct.unpack_from('<H', d, o + 4)
                r1, = struct.unpack_from('<H', d, o + 2 + 4)
                raw = d[o:o + 6]
                # NNS G2D OAM: u16 y|rotscale|rsmode, u16 x|..., u16 distbl, u16 tile|pal
                yx = struct.unpack_from('<HH', raw, 0)
                tile = struct.unpack_from('<H', raw, 4)[0]
                oam.append((yoff, xoff, tile))
            cells.append({'w': w, 'h': h, 'attr': attr, 'oam': oam, 'base': base})
    return cells


def tile_pixels(grf, depth, tid, tile_dims=(8, 8)):
    bpp = 4 if depth == 3 else 8
    size = 32 if bpp == 4 else 64
    base = 0x28 + tid * size
    if base + size > len(grf):
        return None
    px = [[0] * 8 for _ in range(8)]
    if bpp == 4:
        for y in range(8):
            for x in range(8):
                b = grf[base + (y * 8 + x) // 2]
                px[y][x] = (b & 0xF) if x % 2 == 0 else (b >> 4)
    else:
        for y in range(8):
            for x in range(8):
                px[y][x] = grf[base + y * 8 + x]
    return px


def rot(px, rotmode):
    return px


def render_cell(cell, grf, depth, cols, palbase=0):
    """Compose one cell into an RGBA image of cell w/h."""
    w, h = cell['w'], cell['h']
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    px = im.load()
    ntw, nth = w // 8, h // 8
    for (dy, dx, tileword) in cell['oam']:
        tid = tileword & 0x3FF
        pal = (tileword >> 12) & 0xF
        flipx = (tileword >> 10) & 1
        flipy = (tileword >> 11) & 1
        t = tile_pixels(grf, depth, tid)
        if t is None:
            continue
        tx = (dx - dy) // 8 if False else dx // 8
        for y in range(8):
            for x in range(8):
                cx = 7 - x if flipx else x
                cy = 7 - y if flipy else y
                v = t[cy][cx]
                if v == 0:
                    continue
                gi = pal * 16 + v
                if gi < len(cols):
                    X, Y = dx + x, dy + y
                    if 0 <= X < w and 0 <= Y < h:
                        px[X, Y] = cols[gi] + (255,)
    return im


def main():
    rom = sys.argv[1]
    if sys.argv[2] == '--list':
        r = ndspy.nds.NintendoDS(open(rom, 'rb').read(), True)
        names = r.filenames
        for i, n in enumerate(names):
            if n and n.upper().endswith('.NCER'):
                print(i, n, len(r.files[i]))
        return
    setname, out = sys.argv[2], sys.argv[3]
    scale = int(sys.argv[4]) if len(sys.argv) > 4 else 3
    cols_n = int(sys.argv[5]) if len(sys.argv) > 5 else 8
    r = ndspy.nds.NintendoDS(open(rom, 'rb').read(), True)
    names = r.filenames
    sets = find_sets(r.files, names)
    s = sets[setname]
    ncer = bytes(r.files[s['NCER']])
    grf = bytes(r.files[s['NCGR']])
    nclr = bytes(r.files[s['NCLR']])
    depth = grf[0x1C]
    cols = palette(nclr)
    cells = ncer_cells(ncer)
    print(f"{setname}: {len(cells)} cells, depth {depth}, pal {len(cols)}")
    cw = max(c['w'] for c in cells)
    ch = max(c['h'] for c in cells)
    rows = (len(cells) + cols_n - 1) // cols_n
    im = Image.new('RGBA', (cols_n * (cw + 4), rows * (ch + 4)), (40, 40, 40, 255))
    for i, c in enumerate(cells):
        ci = render_cell(c, grf, depth, cols)
        X = (i % cols_n) * (cw + 4) + 2
        Y = (i // cols_n) * (ch + 4) + 2
        im.alpha_composite(ci, (X, Y))
        print(f"  cell {i}: {c['w']}x{c['h']} oam={len(c['oam'])}")
    im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    im.save(out)
    print("wrote", out, im.size)


if __name__ == '__main__':
    main()
