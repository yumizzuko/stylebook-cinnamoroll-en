import sys, os
sys.path.insert(0,'tools'); sys.path.insert(0,'work')
import ndspy.rom, patch_art
from PIL import Image, ImageDraw
r=ndspy.rom.NintendoDSRom(open("Style Book - Cinnamoroll (Japan).nds",'rb').read())
files=r.filenames.files
l={}
for i,n in enumerate(files): l.setdefault(n.lower(),i)
names=[n for n in files if n.lower().endswith('.ncer')]
print("ncer count",len(names))
def load(name):
    base=name[:-5].lower()
    try:
        return patch_art.SpriteSet(bytes(r.files[l[base+'.ncer']]),bytes(r.files[l[base+'.ncgr']]),bytes(r.files[l[base+'.nclr']]))
    except KeyError:
        return None
tiles=[]
for name in names:
    s=load(name)
    if s is None: continue
    try: ncells=len(s.ncer.cells)
    except Exception: continue
    for c in range(ncells):
        try:
            w,h,idx,ref=s.canvas(c)
        except Exception: continue
        if (w,h) in ((48,24),(48,40)):
            im=s.image(idx)
            bg=Image.new('RGBA',im.size,(255,255,255,255)); bg.alpha_composite(im)
            tiles.append((name[:-5],c,bg.resize((w*2,h*2),Image.NEAREST)))
print("candidates",len(tiles))
cols=6; cw,ch=110,64
rows=(len(tiles)+cols-1)//cols
sheet=Image.new('RGB',(cols*cw,rows*ch),(30,30,30))
d=ImageDraw.Draw(sheet)
for i,(n,c,im) in enumerate(tiles):
    x=(i%cols)*cw; y=(i//cols)*ch
    sheet.paste(im,(x+2,y+12),im)
    d.text((x+2,y+1),f"{n}:{c}",fill=(255,255,0))
sheet.save("work/strings_report/views/contact_48x24.png")
print("wrote contact")
for n,c,im in tiles[:0]: pass
