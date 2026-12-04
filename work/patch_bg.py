"""Repaint a label that is baked into a background screen.

Most UI labels in this game are OAM sprites, but the *disabled* クリア / こうほ
buttons of the drawing screen are not: they sit in the BG tilemap of
`pennyu04` (NCGR + NSCR, 48x24 each at (128,128) and (208,128)).  When a button
becomes usable the game draws the enabled sprite (nyu_02 cells 4/5) over it, so
only the greyed state kept its kana.

A screen window is turned into the same (w, h, idx, ref) canvas the sprite
painter uses, so `paint.paint_rect` works unchanged on it.

Two kinds of screen use this:

* `canvas` / `commit` - one flat window of tiles repainted with a built-in
  font (bank-0 screens only).
* `image_rgb` / `apply_image` - the whole screen as a picture, each tilemap
  cell resolved through its *own* palette bank, written back from an edited
  image.  Used for the member card (`prof_01`), see tools/bg_image.py.
"""
import collections
import os
import struct
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from nitro2d import NCGR, NCLR, NSCR          # noqa: E402

# How far a drawn colour may sit from a palette entry, per channel.  This
# absorbs a colour profile shifting a colour by a bit; anything further is a
# colour the screen cannot show and is reported instead of guessed at.
NEAR = 8

# What the DS actually shows of a background map.  A tilemap may be taller
# (prof_01's is 32 rows); painting there is invisible, so the editable picture
# is exactly the visible screen.
VIEW = (256, 192)

# A repaint of most of the screen can need more tiles than the pool holds.
# Blocks that differ in this many pixels may then share one slot, but only if
# every moved pixel stays within MERGE_COLOUR per channel of its own colour.
MERGE_PIXELS = 2
MERGE_COLOUR = 48


class ScreenSet:
    def __init__(self, nscr_bytes, ncgr_bytes, nclr_bytes):
        self.map = NSCR(nscr_bytes)
        self.ncgr_data = bytearray(ncgr_bytes)
        self.ncgr = NCGR(ncgr_bytes)
        self.nclr_data = bytearray(nclr_bytes)
        self.nclr = NCLR(nclr_bytes)
        self.bpp = self.ncgr.bpp
        self.tile_bytes = 32 if self.bpp == 4 else 64
        self.tile_off = self.ncgr.start
        self.tiles = [list(t) for t in self.ncgr.tiles]

    @property
    def view(self):
        """(width, height) of the part of the map the screen shows."""
        return min(self.map.width, VIEW[0]), min(self.map.height, VIEW[1])

    # ---- tilemap ---------------------------------------------------------
    def entry(self, tx, ty):
        """Tilemap entry of one cell, or None past the end of a short map."""
        i = ty * (self.map.width // 8) + tx
        if i >= len(self.map.entries):
            return None
        return self.map.entries[i]

    def palette(self, bank):
        """The colours of one palette bank.

        Raises when the bank is short instead of falling back to bank 0: a cell
        drawn with bank 3 but written with bank 0's colours would silently
        change art all over the screen.
        """
        if self.bpp != 4:
            bank = 0
        cols = [c[:3] for c in self.nclr.palette(bank, self.bpp)]
        need = 256 if self.bpp == 8 else 16
        if len(cols) < need:
            raise ValueError(f'palette bank {bank} holds {len(cols)} of '
                             f'{need} colours')
        return cols

    def cell_indices(self, i):
        """The 64 palette indices a cell shows, in screen order."""
        e = self.map.entries[i]
        fx, fy = (e >> 10) & 1, (e >> 11) & 1
        tile = self.tiles[e & 0x3FF]
        return [tile[(7 - sy if fy else sy) * 8 + (7 - sx if fx else sx)]
                for sy in range(8) for sx in range(8)]

    def canvas(self, window):
        """(w, h, idx, ref) for a screen rect, where ref holds (tile, sx, sy)."""
        x0, y0, w, h = window
        idx = [[0] * w for _ in range(h)]
        ref = [[[] for _ in range(w)] for _ in range(h)]
        for y in range(h):
            ty, sy = divmod(y0 + y, 8)
            for x in range(w):
                tx, sx = divmod(x0 + x, 8)
                e = self.entry(tx, ty)
                if e is None:
                    continue
                tid = e & 0x3FF
                if tid >= len(self.tiles):
                    continue
                if (e >> 12) & 0xF:
                    # palette bank 1..15 is loaded at runtime from another file;
                    # these buttons are all in bank 0, so leave any other pixel be
                    continue
                sx8 = 7 - sx if (e >> 10) & 1 else sx
                sy8 = 7 - sy if (e >> 11) & 1 else sy
                idx[y][x] = self.tiles[tid][sy8 * 8 + sx8]
                ref[y][x].append((tid, sx8, sy8))
        return w, h, idx, ref

    # ---- whole screen as a picture --------------------------------------
    def image_rgb(self):
        """The screen as a PIL image, each cell in its own palette bank.

        Index 0 is drawn as its own palette colour (the magic green that shows
        the layer below), so an untouched export writes back to the same bytes.
        """
        im = Image.new('RGB', self.view)
        px = im.load()
        cols = im.width // 8
        for ty in range(im.height // 8):
            for tx in range(cols):
                e = self.entry(tx, ty)
                if e is None or (e & 0x3FF) >= len(self.tiles):
                    continue
                pal = self.palette((e >> 12) & 0xF)
                tile = self.tiles[e & 0x3FF]
                fx, fy = (e >> 10) & 1, (e >> 11) & 1
                for sy in range(8):
                    for sx in range(8):
                        v = tile[(7 - sy if fy else sy) * 8 + (7 - sx if fx else sx)]
                        px[tx * 8 + sx, ty * 8 + sy] = pal[v]
        return im

    def apply_image(self, im, near=NEAR, snap=False):
        """Write an edited screen image back into the tiles.

        Every pixel is matched against the palette bank of *its own* cell, so
        the image must be the screen's size and use those colours.  A pixel
        within `near` of the colour already there keeps the index it has, so
        untouched art stays byte-identical; any other pixel takes the nearest
        colour of its bank.  Without `snap` a pixel with no colour near it is
        left as it was and counted instead of guessed at.

        The screen owns a fixed pool of tiles that many cells share, so the
        wanted art is grouped into 8x8 blocks and the pool is written in that
        order: identical blocks share a slot.  If the picture needs more slots
        than the pool holds, blocks that differ in at most MERGE_PIXELS pixels
        are merged as well, provided every moved pixel stays close in the
        cell's own bank - the only way a repaint of most of the screen fits.

        Returns (pixels changed, pixels left alone, pixels snapped, pixels
        merged); the caller reports the last three.
        """
        size = self.view
        if im.size != size:
            raise ValueError(f'image is {im.size[0]}x{im.size[1]}, screen is '
                             f'{size[0]}x{size[1]}')
        px = im.load()
        stride = self.map.width // 8
        cols = size[0] // 8
        wanted = {}
        pals = {}
        far = snapped = 0
        far_at = []
        self.far_at = far_at
        for ty in range(self.map.height // 8):
            for tx in range(stride):
                i = ty * stride + tx
                e = self.entry(tx, ty)
                if e is None or (e & 0x3FF) >= len(self.tiles):
                    continue
                cur = self.cell_indices(i)
                if ty * 8 >= size[1]:          # rows the DS never shows
                    wanted[i] = cur
                    continue
                pal = pals[i] = self.palette((e >> 12) & 0xF)
                out = []
                for sy in range(8):
                    for sx in range(8):
                        rgb = px[tx * 8 + sx, ty * 8 + sy][:3]
                        keep = cur[len(out)]
                        if _near(pal[keep], rgb, near):
                            out.append(keep)
                            continue
                        k = _nearest(pal, rgb, near)
                        if k is None:
                            if not snap:
                                far += 1
                                far_at.append((tx * 8 + sx, ty * 8 + sy, rgb))
                                out.append(keep)
                                continue
                            k = _nearest(pal, rgb, 1 << 30)
                            snapped += 1
                        out.append(k)
                wanted[i] = out

        if all(out == self.cell_indices(i) for i, out in wanted.items()):
            return 0, far, snapped, 0

        orig = {i: self.cell_indices(i) for i in wanted}
        groups = collections.defaultdict(list)
        for i, out in wanted.items():
            groups[tuple(out)].append(i)
        if len(groups) <= len(self.tiles):
            reps = [(sig, cells) for sig, cells in groups.items()]
            slot_of = {sig: k for k, (sig, _) in enumerate(reps)}
        else:
            reps, slot_of = self._merge_blocks(groups, pals)

        for slot, (sig, _) in enumerate(reps):
            self.tiles[slot] = list(sig)
        written = merged = 0
        for i, out in wanted.items():
            sig = reps[slot_of[tuple(out)]][0]
            written += sum(1 for a, b in zip(sig, orig[i]) if a != b)
            merged += sum(1 for a, b in zip(sig, out) if a != b)
            e = self.map.entries[i]
            self.map.entries[i] = (e & 0xF000) | slot_of[tuple(out)]
        return written, far, snapped, merged

    def _merge_blocks(self, groups, pals):
        """Share a slot between blocks that differ in a few close pixels.

        Only cells the screen shows take part; the hidden rows keep their own
        block so nothing off-screen changes.  Raises when even that is not
        enough for the tile pool.
        """
        reps, slot_of = [], {}
        order = sorted(groups, key=lambda s: -len(groups[s]))
        for sig in order:
            if any(i not in pals for i in groups[sig]):
                reps.append((sig, list(groups[sig])))
                slot_of[sig] = len(reps) - 1
                continue
            for rep, cells in reps:
                diff = [n for n in range(64) if rep[n] != sig[n]]
                if len(diff) > MERGE_PIXELS:
                    continue
                if not all(self._close(rep, sig, i, diff, pals)
                           for i in groups[sig]):
                    continue
                cells.extend(groups[sig])
                slot_of[sig] = slot_of[rep]
                break
            else:
                reps.append((sig, list(groups[sig])))
                slot_of[sig] = len(reps) - 1
        if len(reps) > len(self.tiles):
            raise ValueError(
                f'the picture needs {len(reps)} different 8x8 tiles but the '
                f'screen holds {len(self.tiles)}')
        return reps, slot_of

    @staticmethod
    def _close(rep, sig, i, diff, pals):
        """True when using `rep` for cell i moves no pixel far in i's bank."""
        pal = pals[i]
        return all(sum((a - b) ** 2 for a, b in zip(pal[rep[n]], pal[sig[n]]))
                   <= 3 * MERGE_COLOUR * MERGE_COLOUR for n in diff)

    # ---- tile sharing ----------------------------------------------------
    def free_tiles(self):
        """Tile slots the screen never references (safe to write new art into)."""
        used = {e & 0x3FF for e in self.map.entries}
        return [t for t in range(len(self.tiles)) if t not in used]

    def unshare_cell(self, tx, ty):
        """Give one tilemap cell its own copy of the tile it uses.

        Backgrounds are built by repeating a tile, so painting into a shared
        tile shows up everywhere it is used.  This copies the cell's current
        8x8 block into a free slot and points the cell at it, which makes that
        cell editable without touching the other users.
        """
        i = ty * (self.map.width // 8) + tx
        e = self.map.entries[i]
        free = self.free_tiles()
        if not free:
            raise ValueError('no free tile to clone into')
        new = free[0]
        fx, fy = (e >> 10) & 1, (e >> 11) & 1
        src = self.tiles[e & 0x3FF]
        self.tiles[new] = [src[(7 - y if fy else y) * 8 + (7 - x if fx else x)]
                           for y in range(8) for x in range(8)]
        # the copy already holds the flipped-out pixels, so the cell stops
        # flipping: tile index and the two flip bits are replaced, bank kept
        self.map.entries[i] = (e & ~0xFFF) | new
        return new

    # ---- writing back to the ROM ----------------------------------------
    def commit(self, idx, ref):
        for y, row in enumerate(ref):
            for x, rs in enumerate(row):
                for (ti, sx, sy) in rs:
                    self.tiles[ti][sy * 8 + sx] = idx[y][x]

    def nclr_bytes(self):
        return bytes(self.nclr_data)

    def nscr_bytes(self):
        """The tilemap with any unshare_cell() repointing written back."""
        data = bytearray(self.map.d)
        for i, e in enumerate(self.map.entries):
            off = self.map.start + 2 * i
            if off + 2 <= len(data):
                data[off:off + 2] = struct.pack('<H', e)
        return bytes(data)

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


def _near(colour, rgb, near=NEAR):
    return sum((a - b) ** 2 for a, b in zip(colour, rgb)) <= 3 * near * near


def _nearest(pal, rgb, near=NEAR):
    """Index of the palette colour closest to rgb, or None if none is NEAR."""
    best, best_d = None, 3 * near * near + 1
    for k, colour in enumerate(pal):
        d = sum((a - b) ** 2 for a, b in zip(colour, rgb))
        if d < best_d:
            best, best_d = k, d
    return best
