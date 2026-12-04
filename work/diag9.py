import sys, hashlib
sys.path.insert(0,'tools'); sys.path.insert(0,'work')
import ndspy.rom, patch_art
from PIL import Image, ImageDraw
r=ndspy.rom.NintendoDSRom(open("Style Book - Cinnamoroll (Japan).nds",'rb').read())
files=r.filenames.files
l={}
for i,n in enumerate(files): l.setdefault(n.lower(),i)
def sp(name):
    return patch_art.SpriteSet(bytes(r.files[l[name+'.ncer']]),bytes(r.files[l[name+'.ncgr']]),bytes(r.files[l[name+'.nclr']]))
s=sp('nyu_01')
cw,chh=140,50
sheet=Image.new('RGB',(3*cw,4*chh),(30,30,30)); d=ImageDraw.Draw(sheet)
for c in range(12):
    w,h,idx,ref=s.canvas(c)
    im=s.image(idx); bg=Image.new('RGBA',im.size,(255,255,255,255)); bg.alpha_composite(im)
    x=(c%3)*cw; y=(c//3)*chh
    sheet.paste(bg.resize((w*1,h*1),Image.NEAREST),(x+2,y+12),bg.resize((w,h),Image.NEAREST))
    d.text((x+2,y+1),f"cell {c}",fill=(255,255,0))
sheet.save("work/strings_report/views/nyu01_orig_cells.png")
print("wrote nyu01 contact")

# per-tile hash search for the nyu_02 label tiles in every NCGR
s2=sp('nyu_02')
w,h,idx,ref=s2.canvas(2)
label={}
for y in range(h):
    for x in range(w):
        for (t,sx,sy) in ref[y][x]:
            label[t]=bytes(s2.tiles[t])
print("label tiles",sorted(label))
found={}
for i,n in enumerate(files):
    if not n.lower().endswith('.ncgr'): continue
    data=bytes(r.files[i])
    for t,blob in label.items():
        if blob.count(0)==64: continue
        j=data.find(blob)
        if j>=0:
            found.setdefault(n,set()).add(t)
print("tiles found elsewhere:", {k:sorted(v) for k,v in found.items()})
