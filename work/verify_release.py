"""Verify the release patch: decode it, compare it with the clean and built ROM,
and prove the built ROM adds no files and no unexpected bytes.

    python work/verify_release.py
"""
import hashlib
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ndspy.rom  # noqa: E402

CLEAN = os.path.join(ROOT, "Style Book - Cinnamoroll (Japan).nds")
PATCH = os.path.join(ROOT, "stylebook_en.xdelta")
BUILT = os.path.join(ROOT, "stylebook_en_demo.nds")
OUT = os.path.join(ROOT, "work", "out", "verify_patch.nds")
XDELTA = os.path.join(ROOT, "work", "bin", "xdelta3-3.1.0-x86_64.exe")

CLEAN_SHA1 = "0d6303819b4ce160fc4a2f608f89bd2ae4d4faa8"
BUILT_SHA1 = "275424d573fa8105880b652f08eed1d2e5630d04"


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ok = True
    for path, want in ((CLEAN, CLEAN_SHA1), (BUILT, BUILT_SHA1)):
        got = sha1(path)
        size = os.path.getsize(path)
        print(f"{os.path.basename(path)}: {size} bytes sha1 {got}")
        if got != want:
            print(f"  !! expected {want}")
            ok = False
    print(f"patch: {os.path.getsize(PATCH)} bytes sha1 {sha1(PATCH)}")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if os.path.exists(OUT):
        os.remove(OUT)
    subprocess.run([XDELTA, "-f", "-d", "-s", CLEAN, PATCH, OUT], check=True)
    got = sha1(OUT)
    print(f"decoded patch: {os.path.getsize(OUT)} bytes sha1 {got}")
    if got != BUILT_SHA1:
        print("  !! patch does not reproduce the build")
        ok = False

    # a patch applied to the wrong source must fail
    bad = os.path.join(ROOT, "work", "out", "wrong_source.nds")
    with open(CLEAN, "rb") as f:
        blob = bytearray(f.read())
    blob[0x2000] ^= 0xFF
    with open(bad, "wb") as f:
        f.write(blob)
    bad_out = bad + ".out"
    r = subprocess.run([XDELTA, "-f", "-d", "-s", bad, PATCH, bad_out],
                       capture_output=True)
    print(f"patch on a modified source: exit {r.returncode} "
          f"({'rejected' if r.returncode else '!! ACCEPTED'})")
    if r.returncode == 0:
        ok = False
    for p in (bad, bad_out, OUT):
        if os.path.exists(p):
            os.remove(p)

    # file tables and per-file diffs
    a = ndspy.rom.NintendoDSRom(open(CLEAN, "rb").read())
    b = ndspy.rom.NintendoDSRom(open(BUILT, "rb").read())
    names_a = [n.lower() for n in a.filenames.files]
    names_b = [n.lower() for n in b.filenames.files]
    print(f"files: clean {len(names_a)}, build {len(names_b)}")
    if names_a != names_b:
        print("  !! file list changed")
        print("  only in clean:", sorted(set(names_a) - set(names_b))[:10])
        print("  only in build:", sorted(set(names_b) - set(names_a))[:10])
        ok = False

    changed = []
    for i, name in enumerate(names_a):
        if a.files[i] != b.files[i]:
            changed.append((name, len(a.files[i]), len(b.files[i])))
    print(f"changed files: {len(changed)}")
    for name, sa, sb in changed:
        print(f"  {name}: {sa} -> {sb} bytes")
        if sa != sb:
            print("    !! size changed")
            ok = False

    # nothing weird hiding in the ROM bytes
    with open(BUILT, "rb") as f:
        data = f.read()
    print(f"build length {len(data)} (0x{len(data):X})")
    if len(data) != 16 * 1024 * 1024:
        print("  !! not the retail ROM size")
        ok = False
    for magic in (b"RTCS", b"SAVE", b"SRAM", b"EEPROM"):
        print(f"  {magic.decode()}: {data.count(magic)} occurrences")

    print("RESULT:", "OK" if ok else "PROBLEMS FOUND")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
