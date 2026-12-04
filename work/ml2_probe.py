"""Try to decode the melonDS .ml2 savestate and find sprite/OAM data."""
import collections
import gzip
import lzma
import struct
import zlib

P = r"D:/-- translation projects/style book - cinnamoroll/bugs and errors/stylebook_en_demo.ml2"
d = open(P, 'rb').read()
print("size", len(d))
print("header", d[:16].hex(), "magic", d[:4], "ver", struct.unpack('<I', d[4:8])[0])
print("u64@8", struct.unpack('<Q', d[8:16])[0])
print("zeros", d.count(0), f"{d.count(0) / len(d):.3f}")
print("distinct bytes", len(set(d)))

# entropy of 4 KiB blocks
import math
ents = []
for off in range(0, len(d), 65536):
    blk = d[off:off + 65536]
    h = collections.Counter(blk)
    e = -sum(c / len(blk) * math.log2(c / len(blk)) for c in h.values())
    ents.append((off, round(e, 2)))
print("entropy sample", ents[:10], "... tail", ents[-3:])

for off in (0x14, 0x18, 0x1C, 0x20):
    for name, fn in (("zlib", lambda b: zlib.decompress(b)),
                     ("gzip", lambda b: gzip.decompress(b)),
                     ("lzma", lambda b: lzma.decompress(b))):
        try:
            out = fn(d[off:])
            print(f"  {name}@{off:#x}: {len(out)} bytes")
        except Exception as e:
            pass

# printable strings in the first 4 KB
s = ''.join(chr(c) if 32 <= c < 127 else '.' for c in d[:4096])
print("head strings:", s[:400])
