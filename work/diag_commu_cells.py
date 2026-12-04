import collections
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'work'))
import ndspy.rom            # noqa: E402
import patch_art            # noqa: E402

rom = ndspy.rom.NintendoDSRom(
    open(os.path.join(ROOT, 'Style Book - Cinnamoroll (Japan).nds'), 'rb').read())
lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}

for base, cells in (('commu_i', range(10)), ('commu_i2', range(4))):
    sprite = patch_art.SpriteSet(bytes(rom.files[lut[base + '.ncer']]),
                                 bytes(rom.files[lut[base + '.ncgr']]),
                                 bytes(rom.files[lut[base + '.nclr']]))
    print(f'== {base}: {len(sprite.ncer.cells)} cells, {len(sprite.tiles)} tiles')
    sets = {ci: sprite.cell_tiles(ci) for ci in range(len(sprite.ncer.cells))}
    for ci in cells:
        w, h, idx, ref = sprite.canvas(ci, front_first=True)
        cols = sprite.colours_safe(0)
        hist = collections.Counter(idx[y][x] for y in range(h) for x in range(w))
        fill = hist.most_common(1)[0][0]
        xs = [x for y in range(h) for x in range(w) if idx[y][x] == fill]
        ys = [y for y in range(h) for x in range(w) if idx[y][x] == fill]
        band = [o for o in sprite.objects(ci) if o['y'] >= 12 and o['y'] + o['h'] <= 42]
        band_tiles = sprite._tiles_of(band)
        others = set()
        for ci2, ts in sets.items():
            if ci2 != ci:
                others |= ts
        print(f' cell {ci}: {w}x{h} fill={fill} rgb={cols[fill]} '
              f'x{min(xs)}..{max(xs)} y{min(ys)}..{max(ys)}')
        print('   label band oams:',
              [(o['x'], o['y'], o['w'], o['h'], o['tile']) for o in band])
        print('   band tiles', len(band_tiles),
              'shared with other cells:', sorted(band_tiles & others)[:20])
        print('   cell tiles shared:', len(sprite.shared_tiles(ci)))
