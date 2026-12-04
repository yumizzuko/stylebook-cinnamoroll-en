import sys, os
sys.path.insert(0,'tools'); sys.path.insert(0,'work')
from sprite_decode import romset, cell_image
from nitro2d import NCER, NCGR, NCLR
from PIL import Image, ImageDraw

def strip(base, maxw=260):
    s=romset(base)
    if not s: return None
    try:
        ncer=NCER(s['NCER']); ncgr=NCGR(s['NCGR']); nclr=NCLR(s['NCLR'])
    except Exception as e:
        return None
    imgs=[]
    for i in range(len(ncer.cells)):
        im,objs=cell_image(ncer,ncgr,nclr,i)
        if im and im.width>2 and im.height>2:
            imgs.append(im)
    if not imgs: return None
    H=sum(i.height for i in imgs)+3*len(imgs)
    W=max(i.width for i in imgs)
    sheet=Image.new('RGBA',(min(W,maxw),H),(70,70,70,255))
    y=0
    for im in imgs:
        sheet.alpha_composite(im.crop((0,0,min(im.width,sheet.width),im.height)),(0,y))
        y+=im.height+3
    return sheet

bases=sys.argv[2:]
out=sys.argv[1]
strips=[]
for b in bases:
    st=strip(b)
    if st: strips.append((b,st))
W=max(st.width for _,st in strips)+90
H=sum(st.height+6 for _,st in strips)
sheet=Image.new('RGB',(W,H),(30,30,30))
d=ImageDraw.Draw(sheet)
y=0
for b,st in strips:
    d.text((2,y+2), b, fill=(255,255,0))
    sheet.paste(st,(86,y),st)
    y+=st.height+6
sheet.save(out)
print(out, sheet.size, len(strips))
