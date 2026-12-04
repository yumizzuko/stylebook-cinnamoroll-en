#!/usr/bin/env python3
"""Pull text out of the ROM: Shift-JIS CSVs -> UTF-8, plus binary string scans."""
import glob
import os
import re
import sys


def decode_sjis(blob):
    return blob.decode("shift_jis", "replace")


def csv_to_utf8(files_dir, outdir):
    os.makedirs(outdir, exist_ok=True)
    n = 0
    for f in sorted(glob.glob(os.path.join(files_dir, "*.csv"))):
        base = os.path.basename(f)
        raw = open(f, "rb").read()
        text = decode_sjis(raw)
        with open(os.path.join(outdir, base), "w", encoding="utf-8",
                  newline="") as fh:
            fh.write(text)
        n += 1
    print("csv -> utf8: %d files" % n)


SJIS_RUN = re.compile(
    rb"(?:[\x20-\x7e\xa1-\xdf]|[\x81-\x9f\xe0-\xfc][\x40-\xfc\xa1-\xdf]){4,}")
JP_RUN = re.compile(
    rb"(?:[\x81-\x9f\xe0-\xfc][\x40-\xfc]|[\x20-\x7e]){4,}")


def scan_strings(path, outpath, min_jp=1):
    d = open(path, "rb").read()
    seen = []
    for m in JP_RUN.finditer(d):
        raw = m.group(0)
        # require at least one double-byte (Japanese) character
        jp = sum(1 for b in raw if b >= 0x81)
        if jp < min_jp:
            continue
        try:
            s = raw.decode("shift_jis")
        except UnicodeDecodeError:
            continue
        if not any("\u3040" <= ch <= "\u30ff" or "\u4e00" <= ch <= "\u9fff"
                   or "\uff00" <= ch <= "\uffef" for ch in s):
            continue
        off = m.start()
        seen.append("0x%06X\t%s" % (off, s.replace("\n", "\\n")))
    with open(outpath, "w", encoding="utf-8") as fh:
        fh.write("\n".join(seen) + ("\n" if seen else ""))
    print("%s: %d strings -> %s" % (os.path.basename(path), len(seen), outpath))


def main(files_dir="extracted/files", outdir="decompiled/text"):
    csv_to_utf8(files_dir, os.path.join(outdir, "csv_utf8"))
    targets = []
    for extra in ("extracted/arm9/arm9.bin", "extracted/arm7/arm7.bin"):
        if os.path.exists(extra):
            targets.append(extra)
    for pat in ("*.bin", "*.sdat"):
        targets += sorted(glob.glob(os.path.join(files_dir, pat)))
    os.makedirs(outdir, exist_ok=True)
    for t in targets:
        name = os.path.basename(t).replace(".", "_")
        scan_strings(t, os.path.join(outdir, "strings_%s.txt" % name))


if __name__ == "__main__":
    main(*sys.argv[1:])
