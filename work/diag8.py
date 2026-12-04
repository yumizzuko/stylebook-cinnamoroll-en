import sys
sys.path.insert(0,'tools'); sys.path.insert(0,'work')
import ndspy.rom, patch_art
r=ndspy.rom.NintendoDSRom(open("Style Book - Cinnamoroll (Japan).nds",'rb').read())
l={}
for i,n in enumerate(r.filenames.files): l.setdefault(n.lower(),i)
def sp(name):
    return patch_art.SpriteSet(bytes(r.files[l[name+'.ncer']]),bytes(r.files[l[name+'.ncgr']]),bytes(r.files[l[name+'.nclr']]))
s=sp('nyu_01')
cols=s.nclr.palette(0,s.bpp)
print("pal", [(i,c) for i,c in enumerate(cols[:16])])
for cell in (0,4,6,12,15):
    w,h,idx,ref=s.canvas(cell)
    print(f"--- cell{cell} {w}x{h}")
    for y in range(h):
        print(f"{y:2d} |"+''.join('.' if v==0 else str(v%16 if v<16 else v%10) for v in idx[y])+"|")
