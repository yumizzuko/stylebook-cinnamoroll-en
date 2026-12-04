import sys
sys.path.insert(0,'tools'); sys.path.insert(0,'work')
import ndspy.rom, patch_art
r=ndspy.rom.NintendoDSRom(open("Style Book - Cinnamoroll (Japan).nds",'rb').read())
l={}
for i,n in enumerate(r.filenames.files): l.setdefault(n.lower(),i)
def sp(name):
    return patch_art.SpriteSet(bytes(r.files[l[name+'.ncer']]),bytes(r.files[l[name+'.ncgr']]),bytes(r.files[l[name+'.nclr']]))

for name in ('nyu_02','nyu_03'):
    s=sp(name)
    print(f"===== {name} tiles={len(s.tiles)} cells={len(s.ncer.cells)}")
    for cell in range(len(s.ncer.cells)):
        objs=s.objects(cell)
        tr=[]
        for o in objs:
            tw=o['w']//8
            tr.append((o['tile'], o['tile']+ (o['h']//8)*tw))
        w,h,idx,ref=s.canvas(cell)
        print(f" cell{cell} {w}x{h} objs={[(o['x'],o['y'],o['w'],o['h']) for o in objs]} tiles={tr}")

print("===== nyu_03 cell10 art")
s=sp('nyu_03')
w,h,idx,ref=s.canvas(10)
print("size",w,h,"objs",[(o['x'],o['y'],o['w'],o['h'],o['tile'],o['pal']) for o in s.objects(10)])
for y in range(h):
    print(f"{y:2d} |"+''.join('.' if v==0 else (str(v%10) if v<10 else chr(ord('A')+v-10)) for v in idx[y])+"|")

print("===== nyu_02 cell2/3/4/5 art")
s=sp('nyu_02')
for cell in (2,3,4,5):
    w,h,idx,ref=s.canvas(cell)
    print(f"--- cell{cell} {w}x{h}")
    for y in range(h):
        print(f"{y:2d} |"+''.join('.' if v==0 else (str(v%10) if v<10 else chr(ord('A')+v-10)) for v in idx[y])+"|")
