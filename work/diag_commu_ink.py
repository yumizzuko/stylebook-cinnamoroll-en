import os
import sys
import collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'work'))
import ndspy.rom            # noqa: E402
import patch_art            # noqa: E402

rom = ndspy.rom.NintendoDSRom(
    open(os.path.join(ROOT, 'Style Book - Cinnamoroll (Japan).nds'), 'rb').read())
lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}


def analyse(base, cells):
    sprite = patch_art.SpriteSet(bytes(rom.files[lut[base + '.ncer']]),
                                 bytes(rom.files[lut[base + '.ncgr']]),
                                 bytes(rom.files[lut[base + '.nclr']]))
    print(f'== {base}')
    for ci in cells:
        w, h, idx, ref = sprite.canvas(ci, front_first=True)
        cols = sprite.colours_safe(0)
        hist = collections.Counter(idx[y][x] for y in range(h) for x in range(w))
        fill = hist.most_common(1)[0][0]
        # ink = anything that is not fill and not a light/dark border colour;
        # just take everything inside y 12..40 that is not fill and not near the rim
        ink_pts = []
        for y in range(12, min(40, h)):
            for x in range(4, w - 4):
                v = idx[y][x]
                if v and v != fill:
                    rgb = cols[v]
                    if not (max(rgb) - min(rgb) < 30 and max(rgb) > 190):
                        ink_pts.append((x, y, v))
        if not ink_pts:
            print(f'  cell {ci}: no ink found')
            continue
        xs = [p[0] for p in ink_pts]
        ys = [p[1] for p in ink_pts]
        # index used by the strokes is the most common non-fill one
        c = collections.Counter(p[2] for p in ink_pts)
        print(f'  cell {ci}: ink x {min(xs)}..{max(xs)} y {min(ys)}..{max(ys)} '
              f'h={max(ys)-min(ys)+1} idx={c.most_common(3)}')
        objs = sprite.objects(ci)
        strips = [o for o in objs if o['y'] >= 16 and o['y'] + o['h'] <= 48
                  and o['x'] + o['w'] <= 156]
        if strips:
            sx0 = min(o['x'] for o in strips)
            sx1 = max(o['x'] + o['w'] for o in strips)
            print(f'     label strips x {sx0}..{sx1 - 1} '
                  f'({len(strips)} oams)')


analyse('commu_i', range(10))
analyse('commu_i2', range(4))
