from PIL import Image
YELLOW=(255,246,106); WHITE=(255,255,255); BLUE=(16,139,255)
for n in ("yellow japan","yellow english"):
    im=Image.open(f"bugs and errors/{n}.png").convert("RGB")
    W,H=im.size; px=im.load()
    print("=====",n,im.size)
    def near(c,t,tol=40): return all(abs(a-b)<=tol for a,b in zip(c,t))
    # rows: find the row band with yellow
    rows=[y for y in range(H) if sum(1 for x in range(W) if near(px[x,y],YELLOW))>10]
    if not rows: print("no yellow"); continue
    y0,y1=rows[0],rows[-1]+1
    ymid=(y0+y1)//2
    cols_y=[x for x in range(W) if near(px[x,ymid],YELLOW)]
    print(" yellow rows",y0,y1,"colspan",min(cols_y),max(cols_y))
    # classify columns along a row through the middle: Y yellow, W white, B blue, . other
    def cls(x,y):
        c=px[x,y]
        if near(c,YELLOW): return 'Y'
        if near(c,WHITE,20): return 'W'
        if near(c,BLUE,60): return 'B'
        return '.'
    for y in (ymid-6, ymid, ymid+6):
        s=''.join(cls(x,y) for x in range(W))
        print(f" y={y}: {s}")
    # white gap spans
    xs=[x for x in range(W) if near(px[x,ymid],WHITE,20)]
    print(" white cols at mid:",xs[:1],xs[-1:] if xs else None, "count",len(xs))
