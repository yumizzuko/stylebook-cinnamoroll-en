"""Paint English text into baked sprite-label art.

Two painters:
  paint_rect    - clear a rectangle (a button's text slot) and draw lines of text
  paint_circle  - erase the label inside a round button and draw one word

Both work on the palette-index canvas of a sprite cell and commit the result
back into the NCGR tiles the cell references. Only palette indices that already
exist inside the cell are used, so a runtime palette swap still looks right.
"""
import collections

import pixelfont

DISC_R = 30      # radius of the flat fill inside the round answer buttons
RING_R = 34      # outer edge of the band the old label can bleed onto


# --------------------------------------------------------------- small font
# 3x5 glyphs for slots too narrow for the 5x7 font (toolbar, counter bar)
SMALL = {
    "A": ["010", "101", "111", "101", "101"],
    "B": ["110", "101", "110", "101", "110"],
    "C": ["011", "100", "100", "100", "011"],
    "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "110", "100", "111"],
    "F": ["111", "100", "110", "100", "100"],
    "G": ["011", "100", "101", "101", "011"],
    "H": ["101", "101", "111", "101", "101"],
    "I": ["111", "010", "010", "010", "111"],
    "J": ["001", "001", "001", "101", "010"],
    "K": ["101", "101", "110", "101", "101"],
    "L": ["100", "100", "100", "100", "111"],
    "M": ["101", "111", "111", "101", "101"],
    "N": ["110", "101", "101", "101", "101"],
    "O": ["010", "101", "101", "101", "010"],
    "P": ["110", "101", "110", "100", "100"],
    "Q": ["010", "101", "101", "110", "011"],
    "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"],
    "V": ["101", "101", "101", "101", "010"],
    "W": ["101", "101", "111", "111", "101"],
    "X": ["101", "101", "010", "101", "101"],
    "Y": ["101", "101", "010", "010", "010"],
    "Z": ["111", "001", "010", "100", "111"],
    # digits and the punctuation the help menu's numbered rows need
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "001", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "111"],
    ".": ["000", "000", "000", "000", "010"],
    "?": ["111", "001", "011", "000", "010"],
    " ": ["000", "000", "000", "000", "000"],
    "!": ["010", "010", "010", "000", "010"],
    ".": ["000", "000", "000", "000", "010"],
    "-": ["000", "000", "111", "000", "000"],
    "%": ["101", "001", "010", "100", "101"],
    " ": ["000", "000", "000", "000", "000"],
}


def mask(text, font="5x7", scale=1, gap=1):
    if font not in ("3x5", "3x7"):
        return pixelfont.text_mask(text, scale=scale, gap=gap)
    rows, cols = (5, 3) if font == "3x5" else (7, 3)
    glyphs = []
    for ch in text.upper():
        g = SMALL.get(ch)
        if g is None:
            raise ValueError(f"small font has no glyph for {ch!r}")
        glyphs.append(g)
    adv = (cols + gap) * scale
    w = max(1, adv * len(glyphs) - gap * scale)
    h = rows * scale
    m = [[False] * w for _ in range(h)]
    if font == "3x7":
        # 3 px wide but 7 px tall, to sit level with the 5x7 labels while
        # staying narrow enough for a 32 px button
        glyphs = [[r for r in (g[0], g[1], g[1], g[2], g[3], g[3], g[4])]
                  for g in glyphs]
    for i, g in enumerate(glyphs):
        for y, row in enumerate(g):
            for x, v in enumerate(row):
                if v != "1":
                    continue
                for dy in range(scale):
                    for dx in range(scale):
                        X = i * adv + x * scale + dx
                        Y = y * scale + dy
                        if 0 <= X < w and 0 <= Y < h:
                            m[Y][X] = True
    return m


# ------------------------------------------------------------------ helpers
def whiteness(rgb):
    return rgb[0] + rgb[1] + rgb[2]


def is_grey(rgb):
    r, g, b = rgb
    return max(r, g, b) - min(r, g, b) < 24


def find_colours(idx, rect, cols):
    """Return (bg, text, outline) palette indices for a text slot."""
    x0, y0, x1, y1 = rect
    hist = collections.Counter()
    for y in range(max(0, y0), min(len(idx), y1)):
        for x in range(max(0, x0), min(len(idx[0]), x1)):
            v = idx[y][x]
            if v:
                hist[v] += 1
    if not hist:
        return None, None, None
    bg = hist.most_common(1)[0][0]
    rest = [v for v in hist if v != bg]
    lights = [v for v in rest if whiteness(cols[v]) > 690]
    outline = max(lights, key=lambda v: hist[v]) if lights else None
    cands = [v for v in rest if v != outline and not is_grey(cols[v])]
    if not cands:
        cands = [v for v in rest if v != outline]
    text = max(cands, key=lambda v: hist[v]) if cands else None
    return bg, text, outline


def blit(idx, m, ox, oy, text_i, outline_i=None):
    """Draw a mask, optionally with a 1px outline on its outside edge."""
    h = len(m)
    w = len(m[0])
    H, W = len(idx), len(idx[0])
    if outline_i is not None:
        for y in range(h):
            for x in range(w):
                if not m[y][x]:
                    continue
                for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < h and 0 <= xx < w and m[yy][xx]:
                        continue
                    X, Y = ox + xx, oy + yy
                    if 0 <= X < W and 0 <= Y < H:
                        idx[Y][X] = outline_i
    for y in range(h):
        for x in range(w):
            if m[y][x] and 0 <= ox + x < W and 0 <= oy + y < H:
                idx[oy + y][ox + x] = text_i


def wipe_label(idx, cx, cy, bg, cols, r_disc=DISC_R, owned=None, repair=True):
    """Remove a baked label without touching the button's ring.

    The whole disc interior is flat fill, so it is refilled outright; matching
    only the old strokes leaves their pale outline behind, because it uses the
    same palette entry as the white ring.  Strokes that reach past the disc onto
    the ring are then repainted from their neighbours, which keeps the ring
    intact and the disc centred.  Pass repair=False when the caller clears that
    band itself.

    `owned` limits the wipe to the pixels a stacked label layer actually paints
    (None = the whole canvas).
    """
    H, W = len(idx), len(idx[0])

    # The baked words are pink and anti-aliased, so several palette entries
    # belong to them.  Match by colour rather than by the one index that
    # happens to be most common, or the softer strokes stay behind.
    label_cols = {i for i, rgb in enumerate(cols)
                  if rgb[0] - rgb[1] > 12 and rgb[0] - rgb[2] > 12}
    # the coral disc fill is itself pinkish: leave it out or the repair pass
    # below would repaint the fresh fill with the ring's white
    label_cols.discard(bg)

    def mine(x, y):
        return owned is None or owned[y][x]

    # Everything inside the disc is flat fill, so the whole interior is
    # refilled.  Matching only the pink strokes left the old word's pale outline
    # behind: it uses the same palette entry as the white ring, and its
    # anti-aliasing uses several more, so it cannot be found by colour.  The
    # disc's edge sits just outside r_disc and is never touched, which is what
    # keeps the ring and the rim intact (they were damaged before by filling
    # out to the ring).
    for y in range(max(0, cy - r_disc), min(H, cy + r_disc + 1)):
        for x in range(max(0, cx - r_disc), min(W, cx + r_disc + 1)):
            if (x - cx) ** 2 + (y - cy) ** 2 > r_disc * r_disc or not mine(x, y):
                continue
            idx[y][x] = bg
    if not repair:
        return
    for _ in range(5):
        todo = []
        for y in range(max(0, cy - RING_R), min(H, cy + RING_R + 1)):
            for x in range(max(0, cx - RING_R), min(W, cx + RING_R + 1)):
                # only strokes that leaked onto the ring need repair; the disc
                # interior was refilled outright above
                if (x - cx) ** 2 + (y - cy) ** 2 <= r_disc * r_disc:
                    continue
                if idx[y][x] in label_cols and mine(x, y):
                    todo.append((x, y))
        if not todo:
            break
        for x, y in todo:
            hist = collections.Counter()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    X, Y = x + dx, y + dy
                    if 0 <= X < W and 0 <= Y < H and idx[Y][X] not in label_cols:
                        hist[idx[Y][X]] += 1
            if hist:
                idx[y][x] = hist.most_common(1)[0][0]


# ----------------------------------------------------------------- painters
def paint_rect(sprite, cell, rect, lines=(), font="5x7", gap=1, scale=1,
               align="center", text_i=None, bg_i=None, outline=True,
               line_gap=2, outline_i=None):
    """Clear `rect` to the slot background and draw `lines` inside it."""
    w, h, idx, ref = sprite.canvas(cell)
    cols = sprite.nclr.palette(0, sprite.bpp)
    x0, y0, x1, y1 = rect
    x1 = min(x1, w)
    y1 = min(y1, h)
    fbg, ftext, foutline = find_colours(idx, (x0, y0, x1, y1), cols)
    bg = bg_i if bg_i is not None else fbg
    text = text_i if text_i is not None else ftext
    ol = foutline if outline else None
    if outline_i is not None:
        ol = outline_i
    if bg is None:
        return None, f"no colours in rect {rect}"
    for y in range(max(0, y0), y1):
        for x in range(max(0, x0), x1):
            idx[y][x] = bg
    if not lines:
        sprite.commit(idx, ref)
        return (w, h, bg, text, outline_i), "erased"
    if text is None:
        return None, f"no text colour in rect {rect}"
    masks = [mask(ln, font, scale, gap) for ln in lines]
    heights = [len(m) for m in masks]
    total = sum(heights) + line_gap * (len(masks) - 1)
    oy = y0 + (y1 - y0 - total) // 2
    maxw = max(len(m[0]) for m in masks)
    for m, mh in zip(masks, heights):
        mw = len(m[0])
        if align == "center":
            ox = x0 + (x1 - x0 - mw) // 2
        elif align == "right":
            ox = x1 - mw
        else:
            ox = x0
        blit(idx, m, ox, oy, text, ol)
        oy += mh + line_gap
    sprite.commit(idx, ref)
    return (w, h, bg, text, ol, maxw, total), "ok"


def paint_circle(sprite, cell, word, scale=2, gap=1, font="5x7", search=None,
                 bg_i=None, text_i=None, outline=True, erase_r=DISC_R):
    """Erase the label inside a round button and draw `word` centred."""
    w, h, idx, ref = sprite.canvas(cell)
    cols = sprite.nclr.palette(0, sprite.bpp)
    cx, cy = w // 2, h // 2
    sx0, sy0, sx1, sy1 = search or (cx - 28, cy - 11, cx + 28, cy + 11)
    sx0, sy0 = max(0, sx0), max(0, sy0)
    sx1, sy1 = min(w, sx1), min(h, sy1)

    bg, text, outline_i = find_colours(idx, (sx0, sy0, sx1, sy1), cols)
    if bg is None:
        return None, f"cannot read colours in {search}"
    if bg_i is not None:
        bg = bg_i
    if text_i is not None:
        text = text_i
    if text is None:
        return None, f"no label colour in {search}"
    if not outline:
        outline_i = None
    # wipe the label only: refilling past the disc rim eats the white ring and
    # makes the blue circle look bigger and off-centre
    wipe_label(idx, cx, cy, bg, cols, erase_r)
    m = mask(word, font, scale, gap)
    ox = cx - len(m[0]) // 2
    oy = cy - len(m) // 2
    blit(idx, m, ox, oy, text, outline_i)
    # the body may be shared with the cell that stacks a label layer on top of
    # it, but never with another cell's layer
    sprite.commit(idx, ref, tiles=sprite.editable_tiles(cell))
    return (w, h, bg, text, outline_i, len(m[0]), len(m)), "ok"


def paint_overlay(sprite, cell, rect, word, font="5x7", scale=2, gap=1,
                  bg_i=None, text_i=None, outline=True):
    """Repaint the label layer a cell stacks on top of its shared body.

    The layer's tiles are the label's alone (SpriteSet.layer checks that), so
    the cell that shares the body keeps its own word.
    """
    lyr = sprite.layer(cell)
    if lyr is None:
        raise ValueError(f"cell {cell} has no stacked label layer")
    # OAM 0 is drawn in front, but canvas() paints the objects in list order,
    # so the shared body would cover the label layer.  Ask for the game order
    # or the wipe would repaint the body that sits underneath this layer.
    w, h, idx, ref = sprite.canvas(cell, front_first=True)
    cols = sprite.nclr.palette(0, sprite.bpp)
    x0, y0, x1, y1 = rect
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(w, x1), min(h, y1)
    bg, text, outline_i = find_colours(idx, (x0, y0, x1, y1), cols)
    if bg is None:
        return None, f"cannot read colours in {rect}"
    if bg_i is not None:
        bg = bg_i
    if text_i is not None:
        text = text_i
    if text is None:
        return None, f"no label colour in {rect}"
    if not outline:
        outline_i = None
    # Only the layer's own pixels may be repainted: the canvas under it holds
    # the shared body, and refilling those pixels would turn the rounded patch
    # into a rectangle.
    owned = sprite.own_mask(cell)
    cx, cy = w // 2, h // 2
    wipe_label(idx, cx, cy, bg, cols, DISC_R, owned, repair=False)
    # The layer only repeats the button art of the shared body - the two answer
    # discs differ solely in the baked word - so outside the disc interior let
    # the body show through instead of repainting the ring here.  The old word's
    # pale outline crossed the ring, and a transparent pixel shows the body's
    # untouched ring exactly.
    for y in range(h):
        for x in range(w):
            if owned[y][x] and (x - cx) ** 2 + (y - cy) ** 2 > DISC_R * DISC_R:
                idx[y][x] = 0
    m = mask(word, font, scale, gap)
    ox = x0 + (x1 - x0 - len(m[0])) // 2
    oy = y0 + (y1 - y0 - len(m)) // 2
    blit(idx, m, ox, oy, text, outline_i)
    # write only the pixels this layer paints: the canvas also holds the body
    # underneath, and copying those pixels in would make the transparent parts
    # of the layer opaque
    sprite.commit(idx, ref, tiles=lyr['tiles'], mask=owned)
    return (w, h, bg, text, outline_i, len(m[0]), len(m)), "ok"
