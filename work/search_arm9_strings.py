import struct

rom = "Style Book - Cinnamoroll (Japan).nds"
data = open(rom, "rb").read()
print("rom size", len(data))

# NDS header: arm9 offset at 0x0A (4 bytes), arm9 size at 0x0E (4 bytes),
# arm7 offset at 0x0C, etc. Read arm9 offset/size.
arm9_off = struct.unpack_from("<I", data, 0x0A)[0]
arm9_size = struct.unpack_from("<I", data, 0x0E)[0]
arm7_off = struct.unpack_from("<I", data, 0x0C)[0]
arm7_size = struct.unpack_from("<I", data, 0x10)[0]
print("arm9_off", hex(arm9_off), "arm9_size", arm9_size)
print("arm7_off", hex(arm7_off), "arm7_size", arm7_size)

arm9 = data[arm9_off:arm9_off + arm9_size]
print("arm9 len", len(arm9))

# arm9 load address: typically 0x02000000 for NDS. The strings_arm9_bin.txt
# addresses (0x0908F0 etc.) are runtime addresses. If arm9 loads at 0x02000000,
# then file offset = runtime_addr - 0x02000000 + arm9_off... but wait, the
# runtime address space for arm9 is 0x02000000..0x020FFFFF (or larger if relocated).
# Actually the strings at 0x09xxxxxx are in the arm9 address space above 0x08000000?
# In NDS, arm9 runs at 0x02000000 (ITCM/DTCM aside). 0x0908F0 is well above 0x02000000,
# which suggests these are NOT arm9 addresses but rather addresses in a different
# segment... Hmm. Let me instead just search the raw bytes.

import codecs

def sjis(s):
    return codecs.encode(s, "shift_jis")

targets = [
    ("はじめまして！", "intro1 bubble line1"),
    ("ボク、シナモンです！", "intro1 bubble line2"),
    ("これからスタイルブックを", "intro2 bubble line1"),
    ("つかうために", "intro2 bubble line2"),
    ("メンバーズカードを", "intro3 bubble line1"),
    ("つくります。", "intro3 bubble line2"),
    ("カンタンなしつもんに", "intro4 bubble line1"),
    ("答えてもらうね！", "intro4 bubble line2"),
    ("すぐにおわるから！", "intro4 bubble line3"),
    ("さいしょにおしえて！", "intro5 bubble line1"),
    ("キミは右きき？", "intro5 bubble line2"),
    ("それとも左きき？", "intro5 bubble line3"),
    ("キミはどちらの手で", "intro5 bubble2 line1"),
    ("文字をかきますか？", "intro5 bubble2 line2"),
    ("画面にタッチしてね！", "bottom prompt"),
    ("画面にタッチしてね", "bottom prompt no-excl"),
    ("タッチしてね！", "touch prompt excl"),
    ("タッチしてね", "touch prompt"),
    ("みょうじ", "intro5 label"),
    ("なまえ", "intro5 label"),
    ("せいねんがっぴ", "intro5 label"),
    ("せいねん", "intro5 label partial"),
    ("がっぴ", "intro5 label partial"),
    ("ひだり", "intro5 button"),
    ("みぎ", "intro5 button"),
    ("右きき", "intro5 partial"),
    ("左きき", "intro5 partial"),
    ("どちらの手", "intro5 partial"),
    ("文字をかきますか", "intro5 partial"),
]

print("\n=== search in arm9 ===")
for s, label in targets:
    b = sjis(s)
    off = arm9.find(b)
    if off >= 0:
        run_addr = 0x02000000 + off
        print(f"FOUND arm9: {label}  ({s!r})  bytes={b.hex()}  arm9_file_off={off}  run_addr≈{hex(run_addr)}")
    else:
        print(f"NOT in arm9: {label}  ({s!r})")

print("\n=== search in full ROM ===")
for s, label in targets:
    b = sjis(s)
    off = data.find(b)
    if off >= 0:
        print(f"FOUND ROM: {label}  ({s!r})  rom_off={off}  hex={hex(off)}")
    else:
        print(f"NOT in ROM: {label}  ({s!r})")
