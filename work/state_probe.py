"""Look for loaded copies of the nyu_02 tiles in the melonDS state."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom

state = open(os.path.join(HERE, '..', 'bugs and errors', 'stylebook_en_demo.ml2'), 'rb').read()
print('state', len(state))

def tileset(path):
    rom = ndspy.rom.NintendoDSRom(open(path, 'rb').read())
    lut = {n.lower(): i for i, n in enumerate(rom.filenames.files)}
    return bytes(rom.files[lut['nyu_02.ncgr']])

orig = tileset(os.path.join(HERE, '..', 'Style Book - Cinnamoroll (Japan).nds'))
build = tileset(os.path.join(HERE, 'out', 'stylebook_en_demo.nds'))
print('orig ncgr', len(orig), 'build ncgr', len(build))

# distinctive 32-byte tiles: cell 4 label area (tiles 104..121)
for tag, data in (('orig', orig), ('build', build)):
    for ti in (105, 106, 109, 110):
        t = data[ti*32:(ti+1)*32]
        n = state.count(t)
        print(f'  {tag} tile {ti}: {n} occurrences in state')
