"""Render 1414.bin glyphs by index to check the converter's glyph-code table."""
import sys
from PIL import Image

FONT = "extracted/files/1414.bin"
W = H = 16
BPR = 32  # bytes per glyph, 1bpp, MSB first


def glyph(font, idx):
    data = font[idx * BPR:(idx + 1) * BPR]
    img = Image.new("1", (W, H), 0)
    px = img.load()
    for y in range(H):
        lo = data[y * 2]
        hi = data[y * 2 + 1]
        bits = (lo << 8) | hi
        for x in range(W):
            px[x, y] = (bits >> (15 - x)) & 1
    return img


def sheet(indices, cols, scale, out):
    rows = (len(indices) + cols - 1) // cols
    img = Image.new("L", (cols * W * scale, rows * H * scale), 255)
    for n, idx in enumerate(indices):
        g = glyph(FONT_DATA, idx).convert("L")
        g = g.point(lambda v: 0 if v else 255).resize((W * scale, H * scale), Image.NEAREST)
        img.paste(g, ((n % cols) * W * scale, (n // cols) * H * scale))
    img.save(out)
    print(out, img.size)


FONT_DATA = open(FONT, "rb").read()
print("font bytes", len(FONT_DATA), "glyphs", len(FONT_DATA) // BPR)

# codes 0..79: expect 0=blank, 1-10 digits 0-9, 11-36 A-Z, 37-62 a-z
sheet(list(range(0, 80)), 16, 2, "work/intro_text/glyph_codes_0_79.png")
# the special codes the converter emits for punctuation / space / newline
sheet([0x8F, 0xDF, 0xE6, 0xE7, 0xF8, 0xFD, 0xFE, 0xFF], 8, 3, "work/intro_text/glyph_specials.png")
