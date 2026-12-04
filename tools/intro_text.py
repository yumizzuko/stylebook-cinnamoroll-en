"""intro_text.py - extract, validate and build a playable English demo of
"Style Book - Cinnamoroll (Japan)" intro dialogue (ARM9 strings).

WHY THIS TOOL LOOKS THE WAY IT DOES
-----------------------------------
1. The intro bubbles are plain Shift-JIS strings in ARM9, at ROM 0x94874.
2. The engine's text converter is func_02010eb4 (ARM9 0x02010eb4).  Reading it
   shows it only understands *two-byte* Shift-JIS:
     - 0x0A -> line break (glyph code 0xFE)
     - 0x0D -> dropped
     - 0xFD -> escape: writes 0xFF then the next raw glyph code
     - 0x81..0x9F / 0xE0..0xFD lead byte -> two-byte lookup, maps to a font code
     - anything else (i.e. every single-byte ASCII char) falls through to the
       store instruction *without setting r7*, so it repeats the previous glyph.
   => single-byte ASCII cannot be rendered.  English therefore has to be written
   as fullwidth Shift-JIS (Ａ-Ｚ, ａ-ｚ, ０-９, ！？．，－ and U+3000 space).
3. Fullwidth text is 2 bytes/char, which does NOT fit the original in-place
   spans (the widest string has 63 usable bytes; its English needs 69).
   Each of the 19 strings has exactly one absolute pointer in ARM9, so the demo
   relocates every string to unused RAM past the end of .bss (0x02291EA0, taken
   from the BuildInfo block that the autoloader uses to clear BSS) and rewrites
   the pointers.  Nothing in .text/.data references that RAM range.
4. 0x02291EA0 is also the base of the game's main heap: func_02066328(0)
   returns that literal (ARM9 0x663F8) and func_020665e4 starts arena 0's bump
   cursor there, so the first allocation overwrote the text - the bubbles then
   came up empty.  The build therefore also raises the arena 0 base just above
   the text block (the same literal; nothing else reads it).
5. The ARM9 image has to cover the new text, so the image is zero-padded up to
   it and the ROM is rebuilt with ndspy (all offsets recomputed by the library).

Pure stdlib + ndspy.  Usage:
    python tools/intro_text.py extract
    python tools/intro_text.py check
    python tools/intro_text.py build
    python tools/intro_text.py dump  [--rom path.nds]
"""
import argparse
import json
import os
import struct
import sys

ROM = "Style Book - Cinnamoroll (Japan).nds"
OUT_DIR = "work/intro_text"
OUT_ROM_DIR = "work/out"
ARM9_ROM_BASE = 0x4000
REGION = (0x94874, 0x94BB0)          # first/last intro string, exclusive end
MAX_LINE_CELLS = 12                  # widest original line: これからスタイルブックを
BSS_END = 0x02291EA0                 # BuildInfo: autoloader clears bss up to here
ARENA0_LITERAL = 0x663F8             # ARM9 offset of the word func_02066328(0) returns
RAM_END = 0x02400000
ROM_SIZE = 0x1000000


# --------------------------------------------------------------- encoding
# Only characters func_02010eb4 actually maps.  Everything else (notably the
# ASCII apostrophe) has no glyph and is rejected by `check`.
WIDE = {}
for _c in "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz":
    WIDE[_c] = chr(ord(_c) + 0xFEE0)
WIDE.update({
    " ": "\u3000",   # 0x8140 -> glyph 0xFD
    "!": "\uff01",   # 0x8149
    "?": "\uff1f",   # 0x8148
    ".": "\uff0e",   # 0x8144
    ",": "\uff0c",   # 0x8143
    "-": "\uff0d",   # 0x817C
    ":": "\uff1a",   # 0x8146
})


def encode(text):
    """English -> fullwidth Shift-JIS bytes the engine can draw."""
    out = []
    for ch in text:
        if ch == "\n":
            out.append("\n")
        elif ch in ("\x01", "\x02"):
            # the engine's formatter scans for a plain ASCII "%s" / "%d" and
            # drops the count in, so those placeholders stay ASCII
            out.append("%s" if ch == "\x01" else "%d")
        elif ch in WIDE:
            out.append(WIDE[ch])
        else:
            raise ValueError(f"no glyph for {ch!r}")
    return "".join(out).encode("cp932")


# -------------------------------------------------------------- discovery
def find_strings(data, start, end):
    """NUL-terminated runs in [start, end) plus the span each one owns."""
    runs = []
    i = start
    while i < end:
        if data[i] == 0:
            i += 1
            continue
        j = i
        while j < end and data[j] != 0:
            j += 1
        k = j + 1
        while k < end and data[k] == 0:
            k += 1
        runs.append({"offset": i, "raw": data[i:j], "next": k,
                     "truncated": j == end})
        i = k
    return runs


def is_translatable(raw):
    if not any(b >= 0x80 for b in raw):
        return False
    if any(b < 0x20 and b != 0x0A for b in raw):
        return False
    try:
        raw.decode("cp932")
    except UnicodeDecodeError:
        return False
    return True


def find_pointers(data, rom_offset):
    """Every 4-byte little-endian ARM9 pointer to `rom_offset`."""
    value = 0x02000000 + rom_offset - ARM9_ROM_BASE
    hits = []
    i = data.find(struct.pack("<I", value))
    while i != -1:
        hits.append(i)
        i = data.find(struct.pack("<I", value), i + 1)
    return hits, value


def load_rom(path=None):
    path = path or ROM
    if not os.path.exists(path):
        sys.exit(f"ROM not found: {path}")
    return open(path, "rb").read()


def extract():
    data = load_rom()
    strings = []
    for run in find_strings(data, *REGION):
        if run["truncated"]:
            print(f"! skipping truncated run at 0x{run['offset']:06X} "
                  f"(region ends mid-string; widen REGION)")
            continue
        if not is_translatable(run["raw"]):
            continue
        ptrs, ram = find_pointers(data, run["offset"])
        if len(ptrs) != 1:
            print(f"! 0x{run['offset']:06X}: {len(ptrs)} pointers, skipping")
            continue
        jp = run["raw"].decode("cp932")
        strings.append({
            "id": f"0x{run['offset']:06X}",
            "offset": run["offset"],
            "ram": ram,
            "pointer_at": ptrs[0],
            "span": run["next"] - run["offset"],
            "max_bytes": run["next"] - run["offset"] - 1,
            "jp": jp,
            "jp_lines": jp.split("\n"),
        })
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "strings.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"region": REGION, "max_line_cells": MAX_LINE_CELLS,
                   "strings": strings}, f, ensure_ascii=False, indent=2)
    print(f"{len(strings)} translatable strings -> {path}\n")
    for s in strings:
        print(f"{s['id']}  ptr@0x{s['pointer_at']:06X}  "
              f"span={s['span']:2d}B  lines={len(s['jp_lines'])}  {s['jp']!r}")
    return strings


# ------------------------------------------------------------ translation
def load_strings():
    path = os.path.join(OUT_DIR, "strings.json")
    if not os.path.exists(path):
        sys.exit("run `extract` first")
    with open(path, encoding="utf-8") as f:
        return {s["id"]: s for s in json.load(f)["strings"]}


def load_en():
    path = os.path.join(OUT_DIR, "intro_en.json")
    if not os.path.exists(path):
        sys.exit(f"missing {path}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)["strings"]


def check(verbose=True):
    strings = load_strings()
    doc = load_en()
    ok = True
    rows = []
    missing = [sid for sid in strings if sid not in doc]
    extra = [sid for sid in doc if sid not in strings]
    for sid in missing:
        ok = False
        if verbose:
            print(f"!! {sid}: extracted but not translated")
    for sid in extra:
        ok = False
        if verbose:
            print(f"!! {sid}: translated but not in strings.json (stale entry)")
    for sid, meta in doc.items():
        s = strings.get(sid)
        if s is None:
            continue
        en = meta["en"]
        errs = []
        if en.count("\n") + 1 != len(s["jp_lines"]):
            errs.append(f"line count {en.count(chr(10)) + 1} != "
                        f"{len(s['jp_lines'])} (bubble layout)")
        # MAX_LINE_CELLS is the widest original line overall; a bubble whose
        # own text area is narrower can pin its limit with "max_cells" in
        # intro_en.json: an int for every line, or a list of per-line limits
        # (the intro 5 card bubble draws 12 cells on lines 1-2 but only 10 on
        # line 3, where the little DS doodle sits).
        raw = meta.get("max_cells", MAX_LINE_CELLS)
        lines = en.split("\n")
        limits = raw if isinstance(raw, list) else [raw] * len(lines)
        if len(limits) != len(lines):
            errs.append(f"max_cells has {len(limits)} entries for "
                        f"{len(lines)} lines")
            limits = (limits + [MAX_LINE_CELLS] * len(lines))[:len(lines)]
        for n, line in enumerate(lines, 1):
            limit = min(MAX_LINE_CELLS, limits[n - 1])
            if len(line) > limit:
                errs.append(f"line {n} is {len(line)} cells > {limit}")
        try:
            blob = encode(en)
        except (UnicodeEncodeError, ValueError) as e:
            errs.append(f"encode: {e}")
            blob = b""
        if errs:
            ok = False
        rows.append(("ERR" if errs else "OK ", sid, len(blob), en, errs))
    if verbose:
        print(f"check {'PASSED' if ok else 'FAILED'}  "
              f"({len(doc)}/{len(strings)} strings translated)\n")
        for status, sid, nbytes, en, errs in rows:
            first = en.split("\n")[0]
            print(f"[{status}] {sid}  {nbytes:3d}B  {first!r}")
            for e in errs:
                print(f"        - {e}")
    return ok


# ------------------------------------------------------------------- build
def build(out_name="stylebook_intro_en_demo.nds"):
    if not check():
        sys.exit("refusing to build: translations do not pass `check`")
    import ndspy.rom

    original = load_rom()
    rom = ndspy.rom.NintendoDSRom(original)
    arm9 = bytearray(rom.arm9)
    strings = load_strings()
    doc = load_en()

    # Lay every string out after .bss, in one block.
    blob = bytearray()
    placed = {}
    for sid in strings:
        placed[sid] = BSS_END + len(blob)
        blob += encode(doc[sid]["en"]) + b"\x00"
        while len(blob) % 4:
            blob.append(0)
    if BSS_END + len(blob) > RAM_END - 0x10000:
        sys.exit(f"text block too big: {len(blob)}B")

    place_off = BSS_END - 0x02000000              # offset inside the ARM9 image
    if len(arm9) > place_off:
        sys.exit("ARM9 image already extends past the chosen placement")
    arm9 = arm9 + b"\x00" * (place_off - len(arm9)) + blob

    # Rewrite every pointer (same 4-byte word that was found at `pointer_at`).
    for sid, s in strings.items():
        rel = s["pointer_at"] - ARM9_ROM_BASE
        if arm9[rel:rel + 4] != struct.pack("<I", s["ram"]):
            sys.exit(f"{sid}: pointer at 0x{s['pointer_at']:06X} moved")
        arm9[rel:rel + 4] = struct.pack("<I", placed[sid])

    # The text sits at the bottom of the main heap: arena 0's bump cursor starts
    # at the same address, so the first allocation would erase it.  Start the
    # arena just above the block instead (costs a few hundred bytes of a 1.3 MB
    # arena).  This is the only other word holding 0x02291EA0 (0xb5c is the
    # BuildInfo bss end and must stay).
    arena_base = (BSS_END + len(blob) + 0xFF) & ~0xFF
    if arm9[ARENA0_LITERAL:ARENA0_LITERAL + 4] != struct.pack("<I", BSS_END):
        sys.exit("arena 0 base literal (0x663F8) is not 0x02291EA0")
    arm9[ARENA0_LITERAL:ARENA0_LITERAL + 4] = struct.pack("<I", arena_base)

    rom.arm9 = bytes(arm9)
    out = rom.save()
    if len(out) < ROM_SIZE:
        out = out + b"\xff" * (ROM_SIZE - len(out))
    os.makedirs(OUT_ROM_DIR, exist_ok=True)
    out_path = os.path.join(OUT_ROM_DIR, out_name)
    with open(out_path, "wb") as f:
        f.write(out)
    print(f"\nwrote {out_path}  ({len(out):,} bytes, "
          f"{len(blob)}B of text at RAM 0x{BSS_END:08X}, "
          f"arena 0 base raised to 0x{arena_base:08X})")
    verify(out_path, strings, placed, arena_base, len(blob))
    return out_path


def verify(path, strings, placed, arena_base=None, blob_len=0):
    import ndspy.rom

    rom = ndspy.rom.NintendoDSRom(open(path, "rb").read())
    orig = ndspy.rom.NintendoDSRom(load_rom())
    en = load_en()
    bad = 0
    for sid, s in strings.items():
        off = s["pointer_at"] - ARM9_ROM_BASE
        addr = struct.unpack_from("<I", rom.arm9, off)[0]
        if addr != placed[sid]:
            print(f"  !! {sid}: pointer 0x{addr:08X} != 0x{placed[sid]:08X}")
            bad += 1
            continue
        raw = rom.arm9[addr - 0x02000000:].split(b"\x00")[0]
        if raw != encode(en[sid]["en"]):
            print(f"  !! {sid}: text does not read back")
            bad += 1
    if arena_base is None:
        arena_base = (BSS_END + blob_len + 0xFF) & ~0xFF
    at = struct.unpack_from("<I", rom.arm9, ARENA0_LITERAL)[0]
    if at != arena_base:
        print(f"  !! arena 0 base is 0x{at:08X}, expected 0x{arena_base:08X}")
        bad += 1
    if arena_base < BSS_END + blob_len:
        print("  !! arena 0 base overlaps the text block")
        bad += 1
    if rom.arm7 != orig.arm7:
        print("  !! ARM7 changed")
        bad += 1
    if rom.files != orig.files:
        print("  !! filesystem changed")
        bad += 1
    # Everything up to the old end of the image must be untouched, except the
    # 19 pointer words the build deliberately rewrote.
    n = len(orig.arm9)
    patched = bytearray(orig.arm9)
    for s in strings.values():
        rel = s["pointer_at"] - ARM9_ROM_BASE
        patched[rel:rel + 4] = rom.arm9[rel:rel + 4]
    patched[ARENA0_LITERAL:ARENA0_LITERAL + 4] = \
        rom.arm9[ARENA0_LITERAL:ARENA0_LITERAL + 4]
    if rom.arm9[:n] != bytes(patched):
        print("  !! ARM9 bytes outside the pointer table changed")
        bad += 1
    print("verify:", "OK" if bad == 0 else f"{bad} problem(s)")
    if bad:
        sys.exit(1)


# -------------------------------------------------------------------- dump
def dump(rom_path=None):
    path = rom_path or ROM
    data = open(path, "rb").read()
    arm9_at = struct.unpack_from("<I", data, 0x20)[0]      # ARM9 ROM offset
    base = struct.unpack_from("<I", data, 0x28)[0]         # ARM9 load address
    strings = load_strings()
    print(f"{path}\n")
    for sid, s in strings.items():
        addr = struct.unpack_from("<I", data, s["pointer_at"])[0]
        start = arm9_at + (addr - base)
        raw = data[start:start + 256].split(b"\x00")[0]
        try:
            cur = raw.decode("cp932")
        except UnicodeDecodeError:
            cur = raw.decode("cp932", "replace")
        print(f"{sid}  ptr->0x{addr:08X}  [{len(raw)}B]")
        print(f"   jp : {s['jp']}")
        print(f"   now: {cur!r}")
        print()
    print("(patched ROM: bytes are fullwidth Shift-JIS, not ASCII)")


# -------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["extract", "check", "build", "dump"])
    ap.add_argument("--rom", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    if args.cmd == "extract":
        extract()
    elif args.cmd == "check":
        sys.exit(0 if check() else 1)
    elif args.cmd == "build":
        build(args.out or "stylebook_intro_en_demo.nds")
    elif args.cmd == "dump":
        dump(args.rom)


if __name__ == "__main__":
    main()
