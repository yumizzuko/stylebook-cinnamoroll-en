"""Find the glyph index of the first kana by matching a screenshot line.

Renders "あしたは　ボクの" for every candidate index of あ, at the scale the
screenshot happens to use, and keeps the best pixel match.  If the font and
the engine agree, the winner is the real mapping anchor.
"""
from PIL import Image

FONT = 'extracted/files/1414.bin'
SHOT = 'work/shot.webp'
d = open(FONT, 'rb').read()


def glyph(i):
    b = d[i * 32:(i + 1) * 32]
    g = Image.new('L', (16, 16), 0)
    px = g.load()
    for y in range(16):
        bits = (b[y * 2] << 8) | b[y * 2 + 1]
        for x in range(16):
            px[x, y] = 255 if (bits >> (15 - x)) & 1 else 0
    return g


def line_image(abase, text, cell=16):
    img = Image.new('L', (cell * len(text), 16), 0)
    for n, ch in enumerate(text):
        if ch == '\u3000':
            continue
        code = ch.encode('cp932')
        idx = abase + ((code[0] << 8 | code[1]) - 0x829F) if len(code) == 2 else None
        if idx is None:
            continue
        img.paste(glyph(idx), (n * cell, 0))
    return img


def main():
    shot = Image.open(SHOT).convert('L')
    # the first text line of the page, from the ink bounding box measured before
    crop = shot.crop((7, 3, 249, 31))
    # ink mask of the crop
    cw, ch = crop.size
    cm = [[1 if crop.getpixel((x, y)) < 120 else 0 for x in range(cw)]
          for y in range(ch)]
    text = 'あしたは\u3000ボクの'
    results = []
    for abase in range(380, 560):
        base = line_image(abase, text)
        for scale in [cw / (16 * len(text)) * f for f in (0.9, 0.95, 1.0, 1.05, 1.1)]:
            w = max(1, int(round(16 * len(text) * scale)))
            cand = base.resize((w, ch), Image.BILINEAR)
            for dx in range(0, max(1, cw - w + 1), 2):
                diff = 0
                for y in range(0, ch, 2):
                    for x in range(0, w, 2):
                        v = 1 if cand.getpixel((x, y)) > 110 else 0
                        X = x + dx
                        if X < cw:
                            diff += v != cm[y][X]
                results.append((diff, abase, round(scale, 3), dx))
    results.sort()
    for r in results[:8]:
        print(r)


main()
