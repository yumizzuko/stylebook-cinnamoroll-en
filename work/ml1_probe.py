import zlib, sys

p = r"D:/-- translation projects/style book - cinnamoroll/bugs and errors/stylebook_en_demo.ml1"
d = open(p, 'rb').read()
print('size', len(d), 'magic', d[:4], 'ver', int.from_bytes(d[4:8], 'little'),
      'total', int.from_bytes(d[8:16], 'little'))

def try_stream(off):
    try:
        o = zlib.decompressobj()
        out = o.decompress(d[off:off + 40 * 1024 * 1024])
        return out, o.unused_data
    except Exception as e:
        return None, str(e)

for off in (0x14, 0x18, 0x1C):
    out, rest = try_stream(off)
    if out is None:
        print(hex(off), 'fail', rest)
    else:
        print(hex(off), 'ok ->', len(out), 'bytes, remaining', len(rest))
        open(p + f'.blk_{off:x}.bin', 'wb').write(out)
