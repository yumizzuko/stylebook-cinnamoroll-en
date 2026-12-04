import sys
sys.path.insert(0, "D:/-- translation projects/style book - cinnamoroll/tools")
from nitro2d import NCGR, NCLR, NSCR, screen_png
from PIL import Image

files = "D:/-- translation projects/style book - cinnamoroll/extracted/files"

def load(name, ext):
    p = f"{files}/{name}.{ext}"
    return open(p, "rb").read()

for name in ("touch01", "touch02"):
    try:
        ncgr = NCGR(load(name, "NCGR"))
        nclr = NCLR(load(name, "NCLR"))
        nscr = NSCR(load(name, "NSCR"))
        img = screen_png(nscr, ncgr, nclr)
        out = f"D:/-- translation projects/style book - cinnamoroll/decompiled/graphics/screens/{name}_render_check.png"
        img.save(out)
        print("rendered", name, "->", out, "size", img.size)
        # dump the NSCR tilemap entries for this screen
        entries = nscr.entries
        print("  nscr entries:", len(entries), "w", nscr.width, "h", nscr.height, "bpp", ncgr.bpp)
        # find any tile index references; print unique palette-0 tile refs as a quick fingerprint
        uniq = sorted(set(e & 0x3FF for e in entries))
        print("  unique tile indices:", uniq[:200])
    except Exception as e:
        print("FAIL", name, e)
