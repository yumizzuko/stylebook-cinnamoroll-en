"""Every asset-name string in ARM9, matched against the file table."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import ndspy.rom

ROM = r"D:/-- translation projects/style book - cinnamoroll/Style Book - Cinnamoroll (Japan).nds"
rom = ndspy.rom.NintendoDSRom(open(ROM, 'rb').read())
a = rom.arm9
files = rom.filenames.files
bases = {}
for n in files:
    stem, _, ext = n.rpartition('.')
    if ext.lower() in ('ncgr', 'ncer', 'nclr'):
        bases.setdefault(stem.lower(), set()).add(ext.upper())

names = []
for m in re.finditer(rb'[a-z][a-z0-9_]{1,9}', a):
    s = m.group().decode('ascii')
    if s not in names:
        names.append(s)

hit = [n for n in names if n in bases]
print(f'{len(names)} candidate strings, {len(hit)} match asset stems\n')
gr_only = [n for n in hit if bases[n] == {'NCGR'}]
full = [n for n in hit if 'NCER' in bases[n]]
print('full sprite sets referenced by name:', ' '.join(sorted(full)))
print()
print('NCGR-only (tileset) names referenced:')
for n in sorted(gr_only):
    print('  ', n)
