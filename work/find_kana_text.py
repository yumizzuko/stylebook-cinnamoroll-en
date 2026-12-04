"""Search every ROM file (decompressed) for the クリア/こうほ UI text."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom

rom = ndspy.rom.NintendoDSRom(open(os.path.join(HERE, '..', 'Style Book - Cinnamoroll (Japan).nds'), 'rb').read())
needles = {'クリア': 'クリア'.encode('cp932'),
           'こうほ': 'こうほ'.encode('cp932'),
           'クリア(半角)': 'ｸﾘｱ'.encode('cp932'),
           'けす': 'けす'.encode('cp932')}
compressed = 0
for i, (name, data) in enumerate(zip(rom.filenames.files, rom.files)):
    if data is None:
        continue
    for label, b in needles.items():
        j = data.find(b)
        while j != -1:
            print(f'{name}  {label} @0x{j:X}')
            j = data.find(b, j + 1)
print('done', len(rom.files), 'files')
