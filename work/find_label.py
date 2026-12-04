"""Search every ROM file for an 8x4-tile block that looks like a 2-glyph label.

The answer-button labels are 64x32 = 32 consecutive 4bpp tiles whose ink forms
two similar blobs. Scanning tile-aligned 32-tile runs across all files finds
label art wherever it lives, independent of which set references it.
"""
import os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom
from PIL import Image, ImageDraw

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
OUT = os.path.join(HERE, 'strings_report', 'views')
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
names = list(rom.filenames.files)


def unpack4(block, tw, th):
    """block = raw 4bpp bytes for tw*th 8x8 tiles -> list of rows of indices."""
    W, H = tw * 8, th * 8
    px = [[0] * W for _ in range(H)]
    for ty in range(th):
        for tx in range(tw):
            base = (ty * tw + tx) * 32
            if base + 32 > len(block):
                return None
            for y in range(8):
                row = block[base + y * 4: base + y * 4 + 4]
                for b, byte in enumerate(row):
                    px[ty * 8 + y][tx * 8 + b * 2] = byte & 0xF
                    px[ty * 8 + y][tx * 8 + b * 2 + 1] = byte >> 4
    return px


def blobs(px, bg):
    W, H = len(px[0]), len(px)
    seen = [[False] * W for _ in range(H)]
    out = []
    for y in range(H):
        for x in range(W):
            if seen[y][x] or px[y][x] == bg:
                continue
            stack = [(x, y)]
            seen[y][x] = True
            cells = []
            while stack:
                cx, cy = stack.pop()
                cells.append((cx, cy))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < W and 0 <= ny < H and not seen[ny][nx] and px[ny][nx] != bg:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            out.append(cells)
    return out


hits = []
for idx, name in enumerate(names):
    d = bytes(rom.files[idx])
    if len(d) < 32 * 32:
        continue
    for off in range(0, len(d) - 32 * 32 + 1, 32):
        px = unpack4(d[off:off + 32 * 32], 8, 4)
        if px is None:
            continue
        cnt = collections.Counter(v for row in px for v in row)
        bg = cnt.most_common(1)[0][0]
        if cnt[bg] < 0.55 * 64 * 32:
            continue
        bl = [b for b in blobs(px, bg) if len(b) >= 12]
        if not (2 <= len(bl) <= 3):
            continue
        xs = [c[0] for b in bl for c in b]
        ys = [c[1] for b in bl for c in b]
        w, h = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
        if not (18 <= w <= 52 and 8 <= h <= 22):
            continue
        areas = sorted(len(b) for b in bl)
        if areas[0] < 0.35 * areas[-1]:
            continue
        hits.append((name, off, len(bl), w, h, bg, px))

print(f'{len(hits)} candidate label blocks\n')
seennames = collections.Counter()
uniq = []
for h in hits:
    if seennames[h[0]] >= 3:
        continue
    seennames[h[0]] += 1
    uniq.append(h)
for name, off, nb, w, hgt, bg, px in uniq:
    print(f'  {name:16s} off 0x{off:06x} {nb} blobs {w}x{hgt} bg={bg}')

z = 2
per = 5
cw, ch = 64 * z + 6, 32 * z + 14
s = Image.new('RGB', (cw * per, ch * max(1, (len(uniq) + per - 1) // per)), (240, 240, 240))
d2 = ImageDraw.Draw(s)
for i, (name, off, nb, w, hgt, bg, px) in enumerate(uniq):
    im = Image.new('RGB', (64, 32), (255, 255, 255))
    p = im.load()
    for y in range(32):
        for x in range(64):
            v = px[y][x]
            p[x, y] = (255, 255, 255) if v == bg else (0, 0, 0)
    x, y = (i % per) * cw, (i // per) * ch
    d2.text((x + 1, y + 1), f'{name} {off:#x}', fill=(0, 0, 0))
    s.paste(im.resize((64 * z, 32 * z), Image.NEAREST), (x + 1, y + 12))
p = os.path.join(OUT, 'label_search.png')
s.save(p)
print(p, s.size)
