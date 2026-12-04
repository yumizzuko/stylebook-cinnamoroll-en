import collections
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'work'))
import ndspy.rom            # noqa: E402
import patch_art            # noqa: E402

rom = ndspy.rom.NintendoDSRom(open(os.path.join(ROOT, 'stylebook_en_demo.nds'), 'rb').read())
lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}

for base in ('t_i_02',):
    sprite = patch_art.SpriteSet(bytes(rom.files[lut[base + '.ncer']]),
                                 bytes(rom.files[lut[base + '.ncgr']]),
                                 bytes(rom.files[lut[base + '.nclr']]))
    print(base, 'cells', len(sprite.ncer.cells), 'tiles', len(sprite.tiles))
    for ci in range(len(sprite.ncer.cells)):
        objs = sprite.objects(ci)
        print(f' cell {ci}: {len(objs)} oams, bbox '
              f'{min(o["x"] for o in objs)},{min(o["y"] for o in objs)} .. '
              f'{max(o["x"] + o["w"] for o in objs)},{max(o["y"] + o["h"] for o in objs)}')
        for o in objs:
            print('   ', o)
        w, h, idx, ref = sprite.canvas(ci)
        # how many screen pixels share one (tile, sx, sy)
        seen = collections.Counter()
        for y in range(h):
            for x in range(w):
                for r in ref[y][x]:
                    seen[r] += 1
        dup = {k: v for k, v in seen.items() if v > 1}
        print(f'   pixels={w}x{h} refs={sum(seen.values())} shared-refs={len(dup)}')
        if dup:
            print('   worst', sorted(dup.items(), key=lambda kv: -kv[1])[:10])
        # pixels that have no ref at all
        empty = sum(1 for y in range(h) for x in range(w) if not ref[y][x])
        print('   no-ref pixels:', empty)
