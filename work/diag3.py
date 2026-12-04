import sys
sys.path.insert(0,'tools'); sys.path.insert(0,'work')
import ndspy.rom, patch_art
ORIG="Style Book - Cinnamoroll (Japan).nds"
r=ndspy.rom.NintendoDSRom(open(ORIG,'rb').read())
l={}
for i,n in enumerate(r.filenames.files): l.setdefault(n.lower(),i)
def sp(name):
    return patch_art.SpriteSet(bytes(r.files[l[name+'.ncer']]),bytes(r.files[l[name+'.ncgr']]),bytes(r.files[l[name+'.nclr']]))
s=sp('nyu_03')
print("nyu_03 cells:", len(s.ncer.cells))
cols=s.nclr.palette(0,s.bpp)
print("palette:", [(i,c) for i,c in enumerate(cols[:16])])
for cell in range(len(s.ncer.cells)):
    w,h,idx,ref=s.canvas(cell)
    print(f"--- cell {cell} {w}x{h} objs={[(o['x'],o['y'],o['w'],o['h'],o['tile'],o['pal']) for o in s.objects(cell)]}")
    for y in range(h):
        line=''
        for x in range(w):
            v=idx[y][x]
            line += (' ' if v==0 else ('.' if v==1 else (str(v%10) if v!=7 else 'Y')))
        print(f"  {y:2d} |{line}|")
