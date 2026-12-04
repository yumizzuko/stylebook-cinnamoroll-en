import os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import patch_art, ndspy.rom
from PIL import Image

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
lut = {}
for i, n in enumerate(rom.filenames.files):
    lut.setdefault(n.lower(), i)

OUT = os.path.join(HERE, 'strings_report', 'renders')
os.makedirs(OUT, exist_ok=True)

for base in ('t_i_02', 'i_10'):
    k = base.lower()
    sp = patch_art.SpriteSet(bytes(rom.files[lut[k + '.ncer']]),
                             bytes(rom.files[lut[k + '.ncgr']]),
                             bytes(rom.files[lut[k + '.nclr']]))
    ncell = sp.ncer.num_cells
    print(f"\n=== {base}  bpp={sp.bpp} tiles={len(sp.tiles)} cells={ncell}")
    # tile usage map across cells
    use = collections.defaultdict(set)
    for ci in range(ncell):
        objs = sp.objects(ci)
        print(f" cell {ci}: {len(objs)} objs  bbox={min(o['x'] for o in objs)},{min(o['y'] for o in objs)}")
        for o in objs:
            tw, th = o['w'] // 8, o['h'] // 8
            tiles = list(range(o['tile'], o['tile'] + tw * th))
            print(f"   obj xy=({o['x']:4d},{o['y']:4d}) {o['w']:3d}x{o['h']:3d} "
                  f"tile={o['tile']:4d}..{o['tile']+tw*th-1:4d} pal={o['pal']} fx={o['fx']} fy={o['fy']}")
            for t in tiles:
                use[t].add(ci)
    shared = {t: c for t, c in use.items() if len(c) > 1}
    print(f" tiles used: {len(use)}  shared by >1 cell: {len(shared)}")
    for ci in range(ncell):
        w, h, idx, ref = sp.canvas(ci)
        im = sp.image(idx).resize((w * 4, h * 4), Image.NEAREST)
        bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        bg.save(os.path.join(OUT, f"oam_{base}_{ci}.png"))
