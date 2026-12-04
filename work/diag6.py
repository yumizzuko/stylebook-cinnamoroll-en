import sys, hashlib
sys.path.insert(0,'tools'); sys.path.insert(0,'work')
import ndspy.rom, patch_art
r=ndspy.rom.NintendoDSRom(open("Style Book - Cinnamoroll (Japan).nds",'rb').read())
files=r.filenames.files
l={}
for i,n in enumerate(files): l.setdefault(n.lower(),i)
def sp(name):
    return patch_art.SpriteSet(bytes(r.files[l[name+'.ncer']]),bytes(r.files[l[name+'.ncgr']]),bytes(r.files[l[name+'.nclr']]))

# nyu_01 cells 4..7
s=sp('nyu_01')
print("nyu_01 cells",len(s.ncer.cells),"tiles",len(s.tiles))
for c in range(len(s.ncer.cells)):
    w,h,idx,ref=s.canvas(c)
    print(f" cell{c} {w}x{h} objs={[(o['x'],o['y'],o['w'],o['h'],o['tile'],o['pal']) for o in s.objects(c)]}")

# hash of nyu_02 cell2/3 tile data, then search all NCGR for the same block
def cellhash(s,c):
    w,h,idx,ref=s.canvas(c)
    tiles=sorted({t for row in ref for rs in row for (t,_,_) in rs})
    data=b''.join(bytes(s.tiles[t]) for t in tiles)
    return hashlib.sha1(data).hexdigest()[:12], tiles[0], tiles[-1], data
h2,a2,b2,d2=cellhash(sp('nyu_02'),2)
h3,a3,b3,d3=cellhash(sp('nyu_02'),3)
print("nyu_02 c2",h2,a2,b2,"c3",h3,a3,b3)
targets={h2:d2,h3:d3}
hits=[]
for i,n in enumerate(files):
    if not n.lower().endswith('.ncgr'): continue
    data=bytes(r.files[i])
    for h,pat in targets.items():
        j=data.find(pat)
        if j>=0: hits.append((n,h,j))
print("duplicate tile blocks:",hits)
