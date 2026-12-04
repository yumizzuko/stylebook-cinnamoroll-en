#!/usr/bin/env python3
"""Extract a Nintendo DS SDAT sound archive.

Writes raw SSEQ/SSAR/SBNK files and decodes wave archives into WAV files.
"""
import os
import struct
import sys

from PIL import Image  # noqa: F401  (keeps this script's deps explicit)


def u8(d, o):
    return d[o]


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def s16(d, o):
    return struct.unpack_from("<h", d, o)[0]


def read_name(d, off):
    if off <= 0 or off >= len(d):
        return None
    end = d.find(b"\x00", off)
    if end < 0:
        return None
    try:
        return d[off:end].decode("shift_jis", "replace")
    except Exception:
        return None


IMA_INDEX = [
    -1, -1, -1, -1, 2, 4, 6, 8,
    -1, -1, -1, -1, 2, 4, 6, 8,
]
IMA_STEP = [
    7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31,
    34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143,
    157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544,
    598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707,
    1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871,
    5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635,
    13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767,
]


def decode_ima(data):
    """DS IMA-ADPCM: 4-byte header + 32 data bytes = 64 samples per block."""
    out = []
    pos = 0
    while pos + 36 <= len(data):
        pred = s16(data, pos)
        index = data[pos + 2]
        if index > 88:
            index = 88
        pos += 4
        for _ in range(32):
            byte = data[pos]
            pos += 1
            for nib in (byte & 0xF, byte >> 4):
                step = IMA_STEP[index]
                diff = step >> 3
                if nib & 1:
                    diff += step >> 2
                if nib & 2:
                    diff += step >> 1
                if nib & 4:
                    diff += step
                pred += -diff if (nib & 8) else diff
                pred = max(-32768, min(32767, pred))
                index += IMA_INDEX[nib]
                index = max(0, min(88, index))
                out.append(pred)
    return out


def parse_swav(data, base=0):
    """Return (codec, loop, rate, loop_off, pcm16_list)."""
    if data[base:base + 4] != b"SWAV":
        return None
    size = u32(data, base + 8)
    declared = u32(data, base + 0x14)
    codec = u8(data, base + 0x18)
    loop = u8(data, base + 0x19)
    rate = u16(data, base + 0x1A)
    loop_off = u16(data, base + 0x1E)
    start = base + 0x24
    payload = data[start:base + max(size, declared + 0x18)]
    if codec == 0:      # PCM8
        pcm = [(b - 128) * 256 for b in payload]
    elif codec == 1:    # PCM16
        pcm = [s16(payload, i) for i in range(0, len(payload) - 1, 2)]
    elif codec == 2:    # IMA-ADPCM
        pcm = decode_ima(payload)
        loop_off = 0
    else:
        pcm = None
    return {"codec": codec, "loop": loop, "rate": rate or 32768,
            "loop_offset": loop_off * 4, "pcm": pcm}


def write_wav(path, pcm, rate):
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        import array
        a = array.array("h", pcm)
        w.writeframes(a.tobytes())


def split_swar(data):
    """Return (variant, [(abs_offset, size)]) for a SWAR wave archive.

    This ROM stores samples *headerless*: no SWAV magic, no per-sample codec
    field.  The layout is: DATA block, then u32 sample count at DATA+0x20 and
    u32 offsets (relative to DATA) at DATA+0x24.  Sample sizes are implied by
    the following offset.
    """
    if data[0:4] != b"SWAR":
        return None, []
    data_off = 0x10
    if data[data_off:data_off + 4] != b"DATA":
        return None, []
    std_count = u16(data, data_off + 8)
    if std_count:
        out = []
        for i in range(std_count):
            rec = data_off + 12 + i * 4
            if rec + 4 > len(data):
                break
            off, size = u16(data, rec), u16(data, rec + 2)
            out.append((data_off + off, size))
        return "swav-table", out
    base = data_off + 8          # DATA payload start
    if len(data) < base + 0x28:
        return None, []
    count = u32(data, base + 0x20)
    if not 0 < count < 4096:
        return None, []
    offs = [u32(data, base + 0x24 + 4 * i) for i in range(count)]
    out = []
    for i, off in enumerate(offs):
        end = offs[i + 1] if i + 1 < len(offs) else len(data) - base
        if end > off:
            out.append((base + off, end - off))
    return "headerless", out


def main(path, outdir):
    d = open(path, "rb").read()
    assert d[0:4] == b"SDAT", "not an SDAT"
    filesize = u32(d, 8)
    nblk = u16(d, 14)
    # block table at 0x10: (offset, size) pairs
    block_off = [u32(d, 0x10 + i * 8) for i in range(nblk)]
    block_size = [u32(d, 0x14 + i * 8) for i in range(nblk)]
    blocks = {}
    for i in range(nblk):
        if block_off[i] + 4 > len(d):
            continue
        magic = d[block_off[i]:block_off[i] + 4].decode("ascii", "replace")
        blocks[magic] = (block_off[i], block_size[i])
    print("SDAT size=%d blocks=%s" % (filesize, ", ".join(
        "%s@0x%X+%d" % (k, v[0], v[1]) for k, v in blocks.items())))

    symb, _ = blocks.get("SYMB", (0, 0))
    info, _ = blocks.get("INFO", (0, 0))
    fat, _ = blocks.get("FAT ", (0, 0))

    # ---- SYMB names
    names = {}

    def name_table(rel, kind):
        if not rel:
            return
        base = symb + rel
        if base + 1 > len(d):
            return
        count = u8(d, base)
        for i in range(count):
            e = base + 4 + i * 4
            if e + 4 > len(d):
                break
            off = u32(d, e)
            n = read_name(d, symb + off)
            names[(kind, i)] = n

    name_table(u32(d, symb + 8), "seq")
    name_table(u32(d, symb + 12), "seqarc")
    name_table(u32(d, symb + 16), "bank")
    name_table(u32(d, symb + 20), "wavearc")

    # ---- FAT: 16-byte records, offsets are absolute in the SDAT
    n_files = u32(d, fat + 8)
    fat_recs = []
    for i in range(n_files):
        o = fat + 12 + i * 16
        off = u32(d, o)
        size = u32(d, o + 4)
        fat_recs.append((off, size) if size else None)

    # ---- INFO: u8 count + u32 offset list, each record starts with file id
    def info_table(rel):
        if not rel:
            return []
        base = info + rel
        count = u8(d, base)
        out = []
        for i in range(count):
            ro = u32(d, base + 4 + i * 4)
            if info + ro < len(d):
                out.append(u8(d, info + ro))
        return out

    seqs = info_table(u32(d, info + 8))
    banks = info_table(u32(d, info + 0x10))
    wavearcs = info_table(u32(d, info + 0x14))

    for kind, sub in (("seq", "sequences"), ("bank", "banks"),
                      ("wavearc", "wavearchives")):
        os.makedirs(os.path.join(outdir, "raw", sub), exist_ok=True)
    os.makedirs(os.path.join(outdir, "wav"), exist_ok=True)

    index = ["type,index,name,file_id,size,note"]

    def dump(kind, sub, entries, ext):
        for i, fid in enumerate(entries):
            if fid >= len(fat_recs) or fat_recs[fid] is None:
                continue
            off, size = fat_recs[fid]
            nm = names.get((kind, i)) or "%s_%03d" % (kind, i)
            safe = "".join(c if c.isalnum() or c in "-_. " else "_" for c in nm)
            fn = "%03d_%s.%s" % (i, safe, ext)
            with open(os.path.join(outdir, "raw", sub, fn), "wb") as fh:
                fh.write(d[off:off + size])
            index.append("%s,%d,%s,%d,%d," % (kind, i, nm, fid, size))
            if kind == "wavearc":
                blob = d[off:off + size]
                variant, entries_sw = split_swar(blob)
                os.makedirs(os.path.join(outdir, "samples"), exist_ok=True)
                for j, (soff, ssize) in enumerate(entries_sw):
                    sample = blob[soff:soff + ssize]
                    base = "%03d_%s_%03d" % (i, safe, j)
                    # standard archives: SWAV with header -> decode to WAV
                    parsed = parse_swav(sample) if sample[0:4] == b"SWAV" else None
                    if parsed and parsed["pcm"]:
                        write_wav(os.path.join(outdir, "wav", base + ".wav"),
                                  parsed["pcm"], parsed["rate"])
                        index.append("swav,%d,%s,%d,%d,wav" % (
                            j, base, fid, ssize))
                        continue
                    with open(os.path.join(outdir, "samples", base + ".bin"),
                              "wb") as fh:
                        fh.write(sample)
                    index.append("sample,%d,%s,%d,%d,headerless" % (
                        j, base, fid, ssize))

    dump("seq", "sequences", seqs, "sseq")
    dump("bank", "banks", banks, "sbnk")
    dump("wavearc", "wavearchives", wavearcs, "swar")

    # ---- anything in the FAT that the INFO tables did not name (streamed
    # music lives only in the FAT; the game references it by file id).
    known = set(seqs) | set(banks) | set(wavearcs)
    seqarcs = info_table(u32(d, info + 0x0C))
    known |= set(seqarcs)
    kind_by_magic = {b"SSEQ": ("sequences", "sseq"),
                     b"SSAR": ("seqarcs", "ssar"),
                     b"SBNK": ("banks", "sbnk"),
                     b"SWAR": ("wavearchives", "swar"),
                     b"STRM": ("streams", "strm")}
    extra = 0
    for fid, rec in enumerate(fat_recs):
        if rec is None or fid in known:
            continue
        off, size = rec
        magic = d[off:off + 4]
        if magic not in kind_by_magic:
            continue
        sub, ext = kind_by_magic[magic]
        os.makedirs(os.path.join(outdir, "raw", sub), exist_ok=True)
        fn = "%03d_%s.%s" % (fid, magic.decode("ascii"), ext)
        with open(os.path.join(outdir, "raw", sub, fn), "wb") as fh:
            fh.write(d[off:off + size])
        index.append("stream,%d,%s,%d,%d," % (fid, magic.decode("ascii"),
                                              fid, size))
        extra += 1
    print("extra FAT files: %d" % extra)

    with open(os.path.join(outdir, "index.csv"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(index) + "\n")
    wavs = len([f for f in os.listdir(os.path.join(outdir, "wav"))])
    print("sequences=%d banks=%d wavearchives=%d wavs=%d" % (
        len(seqs), len(banks), len(wavearcs), wavs))


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "extracted/files/sound_data.sdat"
    out = sys.argv[2] if len(sys.argv) > 2 else "decompiled/sound"
    main(src, out)
