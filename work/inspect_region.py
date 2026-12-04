"""Inspect the ARM9 intro string region byte by byte.

Prints a hexdump with ASCII/CP932 annotations and lists every NUL-terminated
string found between START and END so we can derive exact in-place patch
budgets (bytes available per string, including terminator + any padding).
"""
import sys

ROM = "Style Book - Cinnamoroll (Japan).nds"
START = 0x948C0
END = 0x94BD0

data = open(ROM, "rb").read()
region = data[START:END]

print(f"ROM size: {len(data)} bytes (0x{len(data):X})")
print(f"region: 0x{START:X}..0x{END:X} = {len(region)} bytes\n")

# hexdump
for off in range(0, len(region), 16):
    chunk = region[off:off + 16]
    hexs = " ".join(f"{b:02X}" for b in chunk)
    # render as cp932 where possible, otherwise '.'
    try:
        text = chunk.decode("cp932")
    except UnicodeDecodeError:
        text = "".join(chr(b) if 0x20 <= b < 0x7F else "." for b in chunk)
    text = text.replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
    print(f"{START + off:08X}  {hexs:<47}  |{text}|")

print("\n--- NUL-terminated CP932 strings in region ---")
i = 0
while i < len(region):
    if region[i] == 0:
        i += 1
        continue
    j = i
    while j < len(region) and region[j] != 0:
        j += 1
    raw = region[i:j]
    try:
        dec = raw.decode("cp932")
    except UnicodeDecodeError as e:
        dec = f"<decode error: {e}>"
    print(f"0x{START + i:06X}  len={len(raw):2d}B  term@0x{START + j:06X}  "
          f"gap_after={region[j:j + 8].count(0)}  bytes={raw.hex(' ')}")
    print(f"            jp: {dec}")
    i = j + 1
