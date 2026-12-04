"""Read and rewrite the tile art of the sprites that carry baked labels.

Every UI label in this game is drawn as sprite (OBJ) tiles, so a label is edited
at tile level: a cell is rendered to a palette-index canvas, the painter
replaces the old glyph pixels, and the result is written back into the 8x8 NCGR
tiles the cell references.

Cells can share tiles.  `i_10` / `i_09` build both round buttons of a pair from
one body (the kana of the first word) plus a 64x32 label layer stacked on top
(the kana of the second word), so the body tiles are referenced by two cells.
The write scope is therefore always derived from the cell's own OAMs - never
from a hand-written tile range - and a label layer's tiles must belong to that
cell alone, so painting one button can never reach the other's label.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
from nitro2d import NCER, NCGR, NCLR          # noqa: E402
from PIL import Image                          # noqa: E402

SHAPE_SIZES = {
    0: [(8, 8), (16, 16), (32, 32), (64, 64)],
    1: [(16, 8), (32, 8), (32, 16), (64, 32)],
    2: [(8, 16), (8, 32), (16, 32), (32, 64)],
}


def s9(v):
    v &= 0x1FF
    return v - 512 if v >= 256 else v


class SpriteSet:
    def __init__(self, ncer_bytes, ncgr_bytes, nclr_bytes):
        self.ncer = NCER(ncer_bytes)
        self.ncgr_data = bytearray(ncgr_bytes)
        self.ncgr = NCGR(ncgr_bytes)
        self.nclr = NCLR(nclr_bytes)
        self.bpp = self.ncgr.bpp
        self.tile_bytes = 32 if self.bpp == 4 else 64
        self.tile_off = self.ncgr.start
        self.tiles = [list(t) for t in self.ncgr.tiles]

    # ---------------------------------------------------------------- cells
    def objects(self, ci):
        out = []
        for w0, w1, w2 in self.ncer.cell_oams(ci):
            shape = (w0 >> 14) & 3
            size = (w1 >> 14) & 3
            if shape == 3:
                continue
            w, h = SHAPE_SIZES[shape][size]
            # the NCER stores the OBJ tile number in 16x16 slots, so the real
            # 8x8 tile index is that number times four
            out.append(dict(x=s9(w1), y=s9(w0), w=w, h=h,
                            tile=(w2 & 0x3FF) * 4, pal=(w2 >> 12) & 0xF,
                            fx=(w1 >> 12) & 1, fy=(w1 >> 13) & 1))
        return out

    @staticmethod
    def _tiles_of(objs):
        """Set of 8x8 tile indices these OAMs reference."""
        tiles = set()
        for o in objs:
            tw = o['w'] // 8
            for ty in range(o['h'] // 8):
                for tx in range(tw):
                    tiles.add(o['tile'] + ty * tw + tx)
        return tiles

    def cell_tiles(self, ci):
        return self._tiles_of(self.objects(ci))

    def shared_tiles(self, ci):
        """Tiles of this cell that another cell of the same set also uses."""
        others = set()
        for ci2 in range(len(self.ncer.cells)):
            if ci2 != ci:
                others |= self.cell_tiles(ci2)
        return self.cell_tiles(ci) & others

    def layer(self, ci):
        """The stacked label layer of a cell, or None.

        A layer is the lowest-index OAM (drawn in front) when every pixel of it
        lies on top of another object and it owns tiles none of them use.  That
        is what makes it safe to repaint: its tiles are the label's alone, so
        the body underneath stays shared with the sibling cell.  A body built
        from several side-by-side OAMs fails the coverage test, which is why
        `t_i_02` or `nyu_01` are not mistaken for layered cells.
        """
        objs = self.objects(ci)
        if len(objs) < 2:
            return None
        front, rest = objs[0], objs[1:]
        ft = self._tiles_of([front])
        if ft & self._tiles_of(rest):
            return None
        for yy in range(front['h']):
            for xx in range(front['w']):
                X, Y = front['x'] + xx, front['y'] + yy
                if not any(o['x'] <= X < o['x'] + o['w']
                           and o['y'] <= Y < o['y'] + o['h'] for o in rest):
                    return None
        return dict(obj=front, tiles=ft)

    def layer_tiles(self):
        """{cell: tiles} for every cell that carries a label layer."""
        out = {}
        for ci in range(len(self.ncer.cells)):
            lyr = self.layer(ci)
            if lyr is not None:
                out[ci] = lyr['tiles']
        return out

    def editable_tiles(self, ci):
        """Tiles a painter may write for this cell.

        Everything the cell uses, except the label layers of the *other* cells:
        those belong to a sibling's label and writing them would regress it.
        """
        protected = set()
        for ci2, tiles in self.layer_tiles().items():
            if ci2 != ci:
                protected |= tiles
        return self.cell_tiles(ci) - protected

    # --------------------------------------------------------------- canvas
    def canvas(self, ci, front_first=False):
        """Return (w, h, idx[y][x], ref[y][x]) for one cell.

        idx is the palette index, ref is a list of (tile, sx, sy) that paint
        this pixel.  Objects are painted in list order, so a stacked label layer
        (OAM 0, drawn in front) would end up underneath the body; pass
        front_first=True for the order the hardware draws in.
        """
        objs = self.objects(ci)
        minx = min(o['x'] for o in objs)
        miny = min(o['y'] for o in objs)
        w = max(o['x'] + o['w'] for o in objs) - minx
        h = max(o['y'] + o['h'] for o in objs) - miny
        idx = [[0] * w for _ in range(h)]
        # every (tile, sx, sy) that shows this pixel - cells may stack objects
        # over each other, and each of those tiles has to be rewritten
        ref = [[[] for _ in range(w)] for _ in range(h)]
        for o in (reversed(objs) if front_first else objs):
            tw = o['w'] // 8
            for ty in range(o['h'] // 8):
                for tx in range(tw):
                    ti = o['tile'] + ty * tw + tx
                    if ti >= len(self.tiles):
                        continue
                    tile = self.tiles[ti]
                    for yy in range(8):
                        for xx in range(8):
                            sx = 7 - xx if o['fx'] else xx
                            sy = 7 - yy if o['fy'] else yy
                            X = o['x'] - minx + tx * 8 + xx
                            Y = o['y'] - miny + ty * 8 + yy
                            if 0 <= X < w and 0 <= Y < h:
                                idx[Y][X] = tile[sy * 8 + sx]
                                ref[Y][X].append((ti, sx, sy))
        return w, h, idx, ref

    def own_mask(self, ci):
        """Pixels of the canvas that this cell's label layer paints."""
        lyr = self.layer(ci)
        if lyr is None:
            raise ValueError(f"cell {ci} has no label layer to mask")
        w, h, _, _ = self.canvas(ci, front_first=True)
        objs = self.objects(ci)
        minx = min(o['x'] for o in objs)
        miny = min(o['y'] for o in objs)
        o = lyr['obj']
        mask = [[False] * w for _ in range(h)]
        tw = o['w'] // 8
        for ty in range(o['h'] // 8):
            for tx in range(tw):
                ti = o['tile'] + ty * tw + tx
                if ti >= len(self.tiles):
                    continue
                tile = self.tiles[ti]
                for yy in range(8):
                    for xx in range(8):
                        sx = 7 - xx if o['fx'] else xx
                        sy = 7 - yy if o['fy'] else yy
                        if not tile[sy * 8 + sx]:
                            continue
                        X = o['x'] - minx + tx * 8 + xx
                        Y = o['y'] - miny + ty * 8 + yy
                        if 0 <= X < w and 0 <= Y < h:
                            mask[Y][X] = True
        return mask

    def commit(self, idx, ref, tiles=None, mask=None):
        """Write the canvas back into the tiles it references.

        `tiles` restricts the write to a set of tile indices and `mask` to the
        pixels a particular object paints; both are how a cell that stacks a
        label over a shared body avoids rewriting the body.
        """
        allowed = None if tiles is None else set(tiles)
        for y, row in enumerate(ref):
            for x, rs in enumerate(row):
                if mask is not None and not mask[y][x]:
                    continue
                for (ti, sx, sy) in rs:
                    if allowed is not None and ti not in allowed:
                        continue
                    self.tiles[ti][sy * 8 + sx] = idx[y][x]

    def image(self, idx):
        im = Image.new('RGBA', (len(idx[0]), len(idx)), (0, 0, 0, 0))
        px = im.load()
        cols = self.colours_safe(0)
        for y, row in enumerate(idx):
            for x, v in enumerate(row):
                if v == 0:
                    continue
                px[x, y] = cols[v] + (255,)
        return im

    def colours_safe(self, pal):
        return self.nclr.palette(pal, self.bpp)

    # -------------------------------------------------------------- writeback
    def to_bytes(self):
        data = self.ncgr_data
        for ti, tile in enumerate(self.tiles):
            base = self.tile_off + ti * self.tile_bytes
            if base + self.tile_bytes > len(data):
                break
            if self.bpp == 4:
                for y in range(8):
                    for x in range(0, 8, 2):
                        lo = tile[y * 8 + x] & 0xF
                        hi = tile[y * 8 + x + 1] & 0xF
                        data[base + y * 4 + x // 2] = lo | (hi << 4)
            else:
                for i in range(64):
                    data[base + i] = tile[i] & 0xFF
        return bytes(data)
