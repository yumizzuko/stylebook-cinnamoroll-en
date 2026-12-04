import sys, os
sys.path.insert(0,'tools'); sys.path.insert(0,'work')
from sprite_decode import romset, cell_image
from nitro2d import NCER, NCGR, NCLR
from PIL import Image, ImageDraw

lines=open('work/strings_report/filelist.txt').read().splitlines()
bases=[l.split('\t')[1][:-5] for l in lines if l.split('\t')[1].upper().endswith('.NCER')]
bases=sorted(set(bases))

def strip(base, maxw=300, maxh=90):
    s=romset(base)
    if not s: return None
    try:
        ncer=NCER(s['NCER']); ncgr=NCGR(s['NCGR']); nclr=NCLR(s['NCLR'])
    except Exception:
        return None
    imgs=[]
    for i in range(len(ncer.cells)):
        try: im,objs=cell_image(ncer,ncgr,nclr,i)
        except Exception: continue
        if im and im.width>2 and im.height>2: imgs.append(im)
    if not imgs: return None
    W=min(max(i.width for i in imgs), maxw)
    H=min(sum(i.height for i in imgs)+2*len(imgs), maxh)
    sheet=Image.new('RGBA',(W,H),(80,80,80,255))
    y=0
    for im in imgs:
        if y>=H: break
        sheet.alpha_composite(im.crop((0,0,min(im.width,W),min(im.height,H-y))),(0,y))
        y+=im.height+2
    return sheet

per=int(sys.argv[1]) if len(sys.argv)>1 else 40
outbase=sys.argv[2] if len(sys.argv)>2 else 'work/strings_report/renders/allscan'
chunks=[bases[i:i+per] for i in range(0,len(bases),per)]
for ci,chunk in enumerate(chunks):
    strips=[]
    for b in chunk:
        st=strip(b)
        if st: strips.append((b,st))
    W=340; H=sum(st.height+4 for _,st in strips)
    sh=Image.new('RGB',(W,H),(25,25,25)); d=ImageDraw.Draw(sh)
    y=0
    for b,st in strips:
        d.text((2,y+2), b, fill=(255,230,0))
        sh.paste(st,(90,y),st)
        y+=st.height+4
    p=f"{outbase}_{ci}.png"; sh.save(p); print(p, sh.size, [b for b,_ in strips])
