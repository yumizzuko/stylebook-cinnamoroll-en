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
    n = len(sprite.ncer.cells)
    sets = {ci: sprite.cell_tiles(ci) for ci in range(n)}
    body = set.intersection(*sets.values())
    print(f'== {base}: {n} cells, body tiles {len(body)}')
    for ci in cells:
        w, h, idx, ref = sprite.canvas(ci, front_first=True)
        cols = sprite.colours_safe(0)
        nonbody = [o for o in sprite.objects(ci)
                   if sprite._tiles_of([o]) - body]
        bb = None
        if nonbody:
            bb = (min(o['x'] for o in nonbody), min(o['y'] for o in nonbody),
                  max(o['x'] + o['w'] for o in nonbody),
                  max(o['y'] + o['h'] for o in nonbody))
        # ink: saturated coloured pixels inside the pill, away from the rim
        pts = []
        for y in range(14, min(38, h)):
            for x in range(12, w - 12):
                v = idx[y][x]
                if not v:
                    continue
                r, g, b = cols[v][:3]
                if max(r, g, b) - min(r, g, b) > 40 and max(r, g, b) < 250:
                    pts.append((x, y, v))
        if pts:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            c = collections.Counter(p[2] for p in pts)
            print(f'  cell {ci}: ink x {min(xs)}..{max(xs)}'
                  f' y {min(ys)}..{max(ys)} idx={c.most_common(2)}'
                  f' label oams bbox {bb}')
        else:
            print(f'  cell {ci}: no ink, label bbox {bb}')


analyse('commu_i', range(10))
analyse('commu_i2', range(4))
