"""Find 2-glyph label blocks in NCGR tile data by ink signature."""
import os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom
from PIL import Image, ImageDraw

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
OUT = os.path.join(HERE, 'strings_report', 'views')
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
names = list(rom.filenames.files)
targets = [(i, n) for i, n in enumerate(names) if n.lower().endswith('.ncgr')]


def unpack4(block):
    px = [[0] * 64 for _ in range(32)]
    for ty in range(4):
        for tx in range(8):
            base = (ty * 8 + tx) * 32
            for y in range(8):
                row = block[base + y * 4: base + y * 4 + 4]
                for b, byte in enumerate(row):
                    px[ty * 8 + y][tx * 8 + b * 2] = byte & 0xF
                    px[ty * 8 + y][tx * 8 + b * 2 + 1] = byte >> 4
    return px


def blobs(px, ink):
    W, H = 64, 32
    seen = [[False] * W for _ in range(H)]
    out = []
    for y in range(H):
        for x in range(W):
            if seen[y][x] or not ink(px[y][x]):
                continue
            stack = [(x, y)]
            seen[y][x] = True
            cells = []
            while stack:
                cx, cy = stack.pop()
                cells.append((cx, cy))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < W and 0 <= ny < H and not seen[ny][nx] and ink(px[ny][nx]):
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            out.append(cells)
    return out


hits = []
for idx, name in targets:
    d = bytes(rom.files[idx])
    for off in range(0, len(d) - 1024 + 1, 32):
        px = unpack4(d[off:off + 1024])
        cnt = collections.Counter(v for row in px for v in row)
        if len(cnt) > 4:
            continue
        bg = cnt.most_common(1)[0][0]
        share = cnt[bg] / 2048.0
        if not (0.35 <= share <= 0.95):
            continue
        ink_idx = sorted(v for v in cnt if v != bg)
        if not ink_idx:
            continue
        # halo = lightest secondary, text = the rest
        for text in ink_idx:
            bl = [b for b in blobs(px, lambda v: v == text) if len(b) >= 25]
            if not (1 <= len(bl) <= 3):
                continue
            xs = [c[0] for b in bl for c in b]
            ys = [c[1] for b in bl for c in b]
            w, h = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
            if not (20 <= w <= 50 and 9 <= h <= 20):
                continue
            areas = sorted(len(b) for b in bl)
            if len(areas) > 1 and areas[0] < 0.3 * areas[-1]:
                continue
            hits.append((name, off, text, bg, w, h, len(bl), px))
            break

print(f'{len(hits)} hits')
seen = collections.Counter()
uniq = []
for h in hits:
    if seen[h[0]] >= 4:
        continue
    seen[h[0]] += 1
    uniq.append(h)
for n, off, t, bg, w, h, nb, px in uniq[:80]:
    print(f'  {n:16s} 0x{off:06x} text={t} bg={bg} {w}x{h} blobs={nb}')

z = 2
per = 6
cw, ch = 64 * z + 6, 32 * z + 14
s = Image.new('RGB', (cw * per, ch * max(1, (len(uniq) + per - 1) // per)), (240, 240, 240))
d2 = ImageDraw.Draw(s)
for i, (n, off, t, bg, w, h, nb, px) in enumerate(uniq):
    im = Image.new('RGB', (64, 32), (255, 255, 255))
    p = im.load()
    for y in range(32):
        for x in range(64):
            p[x, y] = (255, 255, 255) if px[y][x] == bg else ((0, 0, 0) if px[y][x] == t else (150, 150, 150))
    x, y = (i % per) * cw, (i // per) * ch
    d2.text((x + 1, y + 1), f'{n} {off:#x}', fill=(0, 0, 0))
    s.paste(im.resize((64 * z, 32 * z), Image.NEAREST), (x + 1, y + 12))
p = os.path.join(OUT, 'label_search2.png')
s.save(p)
print(p, s.size)
