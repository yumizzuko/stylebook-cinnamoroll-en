import sys
sys.path.insert(0,'tools'); sys.path.insert(0,'work')
import ndspy.rom, patch_art
from PIL import Image, ImageDraw
r=ndspy.rom.NintendoDSRom(open("Style Book - Cinnamoroll (Japan).nds",'rb').read())
files=r.filenames.files
l={}
for i,n in enumerate(files): l.setdefault(n.lower(),i)
def load(base):
    try:
        return patch_art.SpriteSet(bytes(r.files[l[base+'.ncer']]),bytes(r.files[l[base+'.ncgr']]),bytes(r.files[l[base+'.nclr']]))
    except KeyError: return None
cands=[]
for n in files:
    if not n.lower().endswith('.ncer'): continue
    base=n[:-5].lower(); s=load(base)
    if s is None: continue
    for c in range(len(s.ncer.cells)):
        try: w,h,idx,ref=s.canvas(c)
        except Exception: continue
        if 30<=w<=64 and 16<=h<=32:
            cands.append((base,c,w,h,idx,s))
print("candidates",len(cands))
cols=8; cw,chh=90,50
rows=(len(cands)+cols-1)//cols
sheet=Image.new('RGB',(cols*cw,rows*chh),(25,25,25)); d=ImageDraw.Draw(sheet)
for i,(base,c,w,h,idx,s) in enumerate(cands):
    im=s.image(idx); bg=Image.new('RGBA',im.size,(255,255,255,255)); bg.alpha_composite(im)
    x=(i%cols)*cw; y=(i//cols)*chh
    sheet.paste(bg,(x+2,y+12),bg)
    d.text((x+2,y+1),f"{base[:9]}:{c}",fill=(255,255,0))
sheet.save("work/strings_report/views/contact_buttons.png")
print("saved", sheet.size)
for base,c,w,h,_,_ in cands[:60]: print(base,c,w,h)
