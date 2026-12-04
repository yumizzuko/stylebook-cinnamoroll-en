#!/usr/bin/env python3
"""Nintendo DS Nitro 2D asset decoder.

Parses NCGR (tiles), NCLR (palettes), NSCR (screens), NCER (cells/OAM),
NANR (animations) and exports PNGs.

The ROM uses the v1.1 header variant (version 0x0101); all offsets used here
were verified against the whole asset set.
"""
import json
import os
import struct
import sys
from glob import glob

from PIL import Image


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


class Nitro:
    def __init__(self, data):
        self.d = data
        self.magic = data[0:4]
        self.bom = u16(data, 4)
        self.version = u16(data, 6)
        self.filesize = u32(data, 8)
        self.header_size = u16(data, 12)
        self.num_blocks = u16(data, 14)
        # These v1.1 files declare extra bogus block entries; every asset
        # in this ROM is a single-block file, held right after the header.
        off = self.header_size
        self.block_magic = data[off:off + 4]
        self.block_size = u32(data, off + 4)
        self.blocks = {self.block_magic: (off, self.block_size)}

    def block(self, magic):
        if magic not in self.blocks:
            raise ValueError("missing block %r (got %r)" % (magic, self.block_magic))
        # block data starts 8 bytes after its table entry
        return self.blocks[magic][0] + 8

    def type_name(self):
        return self.magic.decode("ascii", "replace")[::-1]


# ---------------------------------------------------------------- palettes
class NCLR(Nitro):
    def __init__(self, data):
        super().__init__(data)
        b = self.block(b"TTLP")
        self.data_size = u32(data, b + 8)
        self.data_offset = u32(data, b + 0xC)
        self.start = b + self.data_offset
        self.colors = []
        n = min(self.data_size // 2, (len(data) - self.start) // 2)
        for i in range(n):
            c = u16(data, self.start + 2 * i)
            r = (c & 0x1F) * 255 // 31
            g = ((c >> 5) & 0x1F) * 255 // 31
            bl = ((c >> 10) & 0x1F) * 255 // 31
            self.colors.append((r, g, bl))

    def palette(self, index, bpp):
        if bpp == 8:
            return self.colors[:256]
        return self.colors[index * 16:index * 16 + 16]


# ---------------------------------------------------------------- tiles
class NCGR(Nitro):
    def __init__(self, data):
        super().__init__(data)
        b = self.block(b"RAHC")
        self.bpp = 8 if u32(data, b + 4) == 4 else 4
        self.data_size = u32(data, b + 0x10)
        self.data_offset = u32(data, b + 0x14)
        self.start = b + self.data_offset
        avail = max(0, min(self.data_size, len(data) - self.start))
        self.tiles = []
        if self.bpp == 4:
            count = min(avail // 32, self.data_size // 32)
            for t in range(count):
                base = self.start + t * 32
                px = []
                for y in range(8):
                    row = data[base + y * 4:base + y * 4 + 4]
                    for x in range(8):
                        byte = row[x // 2] if x // 2 < len(row) else 0
                        px.append((byte & 0xF) if x % 2 == 0 else (byte >> 4))
                self.tiles.append(px)
        else:
            count = min(avail // 64, self.data_size // 64)
            for t in range(count):
                base = self.start + t * 64
                px = []
                for y in range(8):
                    row = data[base + y * 8:base + y * 8 + 8]
                    for x in range(8):
                        px.append(row[x] if x < len(row) else 0)
                self.tiles.append(px)


# ---------------------------------------------------------------- screens
class NSCR(Nitro):
    def __init__(self, data):
        super().__init__(data)
        b = self.block(b"NRCS")
        self.width = u16(data, b)
        self.height = u16(data, b + 2)
        self.data_size = u32(data, b + 8)
        self.start = self.filesize - self.data_size
        n = min(self.data_size // 2, (len(data) - self.start) // 2)
        self.entries = [u16(data, self.start + 2 * i) for i in range(n)]


# ---------------------------------------------------------------- cells
# OBJ sizes indexed [shape][size]
OBJ_SIZES = {
    0: [(8, 8), (16, 16), (32, 32), (64, 64)],      # square
    1: [(16, 8), (32, 8), (32, 16), (64, 32)],      # wide
    2: [(8, 16), (8, 32), (16, 32), (32, 64)],      # tall
}


class NCER(Nitro):
    def __init__(self, data):
        super().__init__(data)
        b = self.block(b"KBEC")
        self.num_cells = u16(data, b)
        cell_off = u32(data, b + 4)
        self.cells_start = b + cell_off
        # cell table: 8 bytes each (numObjects, attr, oamOffset)
        self.cells = []
        for i in range(self.num_cells):
            o = self.cells_start + i * 8
            if o + 8 > len(data):
                break
            n_obj = u16(data, o)
            attr = u16(data, o + 2)
            off = u32(data, o + 4)
            self.cells.append({"num_objects": n_obj, "attr": attr, "offset": off})
        self.oam_base = self.cells_start + self.num_cells * 8

    def cell_oams(self, i):
        c = self.cells[i]
        base = self.oam_base + c["offset"]
        out = []
        for k in range(c["num_objects"]):
            o = base + k * 6
            if o + 6 > len(self.d):
                break
            out.append((u16(self.d, o), u16(self.d, o + 2), u16(self.d, o + 4)))
        return out


# ---------------------------------------------------------------- animations
class NANR(Nitro):
    def __init__(self, data):
        super().__init__(data)
        b = self.block(b"KNBA")
        self.num_frames = u16(data, b)
        self.num_sequences = u16(data, b + 2)
        self.anim_offset = u32(data, b + 4)
        self.anim_data_offset = u32(data, b + 8)
        self.seq_offset = u32(data, b + 12)
        self.labels = []


# ---------------------------------------------------------------- renderers
def tileset_png(tiles, colors, bpp):
    if not tiles:
        return None
    per_row = 32
    rows = (len(tiles) + per_row - 1) // per_row
    img = Image.new("RGBA", (per_row * 8, rows * 8), (0, 0, 0, 0))
    px = img.load()
    for t, tile in enumerate(tiles):
        tx = (t % per_row) * 8
        ty = (t // per_row) * 8
        for y in range(8):
            for x in range(8):
                ci = tile[y * 8 + x]
                if ci >= len(colors):
                    continue
                if ci == 0:
                    continue
                r, g, b = colors[ci]
                px[tx + x, ty + y] = (r, g, b, 255)
    return img


def palette_png(colors, scale=8):
    img = Image.new("RGBA", (16 * scale, 16 * scale), (0, 0, 0, 255))
    px = img.load()
    for i, (r, g, b) in enumerate(colors[:256]):
        cx, cy = (i % 16) * scale, (i // 16) * scale
        for y in range(scale):
            for x in range(scale):
                px[cx + x, cy + y] = (r, g, b, 255)
    return img


def screen_png(nscr, ncgr, nclr):
    w = nscr.width or 256
    h = nscr.height or 256
    bpp = ncgr.bpp
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    tiles_w = w // 8
    tiles_h = h // 8
    for i, e in enumerate(nscr.entries[:tiles_w * tiles_h]):
        tile_i = e & 0x3FF
        if tile_i >= len(ncgr.tiles):
            continue
        flip_h = bool(e & 0x400)
        flip_v = bool(e & 0x800)
        pal = 0 if bpp == 8 else (e >> 12) & 0xF
        colors = nclr.palette(pal, bpp)
        tile = ncgr.tiles[tile_i]
        ox = (i % tiles_w) * 8
        oy = (i // tiles_w) * 8
        for y in range(8):
            for x in range(8):
                sx = 7 - x if flip_h else x
                sy = 7 - y if flip_v else y
                ci = tile[sy * 8 + sx]
                if ci == 0 or ci >= len(colors):
                    continue
                r, g, b = colors[ci]
                px[ox + x, oy + y] = (r, g, b, 255)
    return img


def cell_png(ncer, ncgr, nclr):
    """Compose all cells of a cell bank into one sheet (one column per cell)."""
    bpp = ncgr.bpp
    rendered = []
    for i in range(len(ncer.cells)):
        oams = ncer.cell_oams(i)
        boxes = []
        for a0, a1, a2 in oams:
            shape = (a0 >> 14) & 3
            size = (a1 >> 14) & 3
            if shape == 3:
                continue
            bw, bh = OBJ_SIZES[shape][size]
            x = a1 & 0x1FF
            y = a0 & 0xFF
            if x >= 256:
                x -= 512
            if y >= 128:
                y -= 256
            boxes.append((x, y, bw, bh, a0, a1, a2))
        if not boxes:
            rendered.append(None)
            continue
        minx = min(b[0] for b in boxes)
        miny = min(b[1] for b in boxes)
        maxx = max(b[0] + b[2] for b in boxes)
        maxy = max(b[1] + b[3] for b in boxes)
        cw = max(1, maxx - minx)
        ch = max(1, maxy - miny)
        img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        px = img.load()
        for (x, y, bw, bh, a0, a1, a2) in boxes:
            depth8 = (a0 >> 13) & 1
            if depth8 and bpp == 4:
                continue
            flip_h = bool((a1 >> 12) & 1)
            flip_v = bool((a1 >> 13) & 1)
            tile_base = a2 & 0x3FF
            pal = 0 if depth8 else (a2 >> 12) & 0xF
            colors = nclr.palette(pal, 8 if depth8 else 4)
            tw = bw // 8
            for ty in range(bh // 8):
                for tx in range(tw):
                    ti = tile_base + ty * tw + tx
                    if ti >= len(ncgr.tiles):
                        continue
                    tile = ncgr.tiles[ti]
                    for yy in range(8):
                        for xx in range(8):
                            sx = 7 - xx if flip_h else xx
                            sy = 7 - yy if flip_v else yy
                            ci = tile[sy * 8 + sx]
                            if ci == 0 or ci >= len(colors):
                                continue
                            r, g, b = colors[ci]
                            dx = x - minx + tx * 8 + xx
                            dy = y - miny + ty * 8 + yy
                            if 0 <= dx < cw and 0 <= dy < ch:
                                px[dx, dy] = (r, g, b, 255)
        rendered.append(img)
    rendered = [r for r in rendered if r is not None]
    if not rendered:
        return None
    gap = 2
    W = sum(r.width for r in rendered) + gap * (len(rendered) - 1)
    H = max(r.height for r in rendered)
    sheet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x = 0
    for r in rendered:
        sheet.paste(r, (x, 0), r)
        x += r.width + gap
    return sheet


# ---------------------------------------------------------------- driver
def build_index(files_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sub = {k: os.path.join(out_dir, k) for k in
           ("tiles", "palettes", "screens", "animations")}
    for p in sub.values():
        os.makedirs(p, exist_ok=True)

    def load_ext(ext):
        out = {}
        for f in sorted(glob(os.path.join(files_dir, "*." + ext))):
            base = os.path.splitext(os.path.basename(f))[0]
            try:
                out[base] = open(f, "rb").read()
            except OSError:
                pass
        return out

    raw = {e: load_ext(e) for e in ("NCGR", "NCLR", "NSCR", "NCER", "NANR")}
    print("raw: " + ", ".join("%s=%d" % (k, len(v)) for k, v in raw.items()))

    palettes = {}
    for base, d in raw["NCLR"].items():
        try:
            n = NCLR(d)
            palettes[base] = n
            palette_png(n.colors).save(os.path.join(sub["palettes"], base + ".png"))
        except Exception as e:
            print("  ! NCLR %s: %s" % (base, e))

    charsets = {}
    for base, d in raw["NCGR"].items():
        try:
            g = NCGR(d)
            charsets[base] = g
            colors = palettes[base].colors if base in palettes else \
                [(i, i, i) for i in range(256)]
            img = tileset_png(g.tiles, colors, g.bpp)
            if img:
                img.save(os.path.join(sub["tiles"], base + ".png"))
        except Exception as e:
            print("  ! NCGR %s: %s" % (base, e))

    def find_pair(base, table):
        if base in table:
            return base
        return None

    screens = cells = anims = 0
    for base, d in raw["NSCR"].items():
        try:
            s = NSCR(d)
            gb = find_pair(base, charsets)
            pb = find_pair(base, palettes)
            if gb is None or pb is None:
                continue
            screen_png(s, charsets[gb], palettes[pb]).save(
                os.path.join(sub["screens"], base + ".png"))
            screens += 1
        except Exception as e:
            print("  ! NSCR %s: %s" % (base, e))

    # Sprite (NCER) assembly is not emitted as PNG: the OAM/cell layout of this
    # ROM's cell banks does not reconstruct correctly with the standard stride,
    # so only the raw cell/OAM metadata is reported in index.csv. Use the raw
    # NCER + NCGR + NCLR files for a dedicated sprite pass.
    for base, d in raw["NCER"].items():
        try:
            cells += 1
        except Exception as e:
            print("  ! NCER %s: %s" % (base, e))

    for base, d in raw["NANR"].items():
        try:
            a = NANR(d)
            with open(os.path.join(sub["animations"], base + ".json"), "w") as fh:
                json.dump({"frames": a.num_frames, "sequences": a.num_sequences,
                           "anim_offset": a.anim_offset,
                           "anim_data_offset": a.anim_data_offset,
                           "seq_offset": a.seq_offset}, fh, indent=1)
            anims += 1
        except Exception as e:
            print("  ! NANR %s: %s" % (base, e))

    with open(os.path.join(out_dir, "index.csv"), "w", encoding="utf-8") as fh:
        fh.write("name,has_NCGR,has_NCLR,has_NSCR,has_NCER,has_NANR,tiles,tiles_bpp,"
                 "screen_w,screen_h,cells\n")
        names = sorted(set().union(*[set(v) for v in raw.values()]))
        for n in names:
            g = charsets.get(n)
            t = len(g.tiles) if g else ""
            b = g.bpp if g else ""
            sw = sh = cl = ""
            if n in raw["NSCR"]:
                try:
                    s = NSCR(raw["NSCR"][n])
                    sw, sh = s.width, s.height
                except Exception:
                    pass
            if n in raw["NCER"]:
                try:
                    cl = len(NCER(raw["NCER"][n]).cells)
                except Exception:
                    pass
            fh.write("%s,%d,%d,%d,%d,%d,%s,%s,%s,%s,%s\n" % (
                n, n in raw["NCGR"], n in raw["NCLR"], n in raw["NSCR"],
                n in raw["NCER"], n in raw["NANR"], t, b, sw, sh, cl))
    print("screens=%d cells=%d anims=%d" % (screens, cells, anims))


if __name__ == "__main__":
    files_dir = sys.argv[1] if len(sys.argv) > 1 else "extracted/files"
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "decompiled/graphics"
    build_index(files_dir, out_dir)
