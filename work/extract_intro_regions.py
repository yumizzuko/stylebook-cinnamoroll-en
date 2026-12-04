from PIL import Image
import os

seq = "sequences"
frames = [f"intro {i}.png" for i in range(1, 6)]
for f in frames:
    p = os.path.join(seq, f)
    im = Image.open(p).convert("RGB")
    print(f, im.size, "mode", im.mode)
    # crude: count strongly-colored (non-gray, non-white, non-black) pixels per row band to locate text
    W, H = im.size
    bands = 8
    bh = H // bands
    for b in range(bands):
        y0 = b * bh
        y1 = y0 + bh
        cnt = 0
        for y in range(y0, y1, 2):
            for x in range(0, W, 2):
                r, g, b2 = im.getpixel((x, y))
                mx = max(r, g, b2)
                mn = min(r, g, b2)
                # colored pixel: saturation-ish
                if mx - mn > 40 and mx > 60:
                    cnt += 1
        print(f"  band {b} y[{y0}:{y1}] colored_px~{cnt}")
    print()
