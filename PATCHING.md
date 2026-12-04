# Patching the ROM (step by step)

You need two things: the Japanese ROM you own, and `xdelta3`.

## 1. Check your ROM

| property | must be |
|---|---|
| file name | `Style Book - Cinnamoroll (Japan).nds` |
| size | 16,777,216 bytes |
| sha1 | `0d6303819b4ce160fc4a2f608f89bd2ae4d4faa8` |

On Windows, `certutil -hashfile "Style Book - Cinnamoroll (Japan).nds" SHA1` prints
the hash. Any other hash means a trimmed, bad dump or a different region, and the
patch will refuse to apply.

## 2. Get xdelta3

Download the release for your OS from
<https://github.com/jmacd/xdelta-gpl/releases> and put the executable somewhere
on your PATH (Windows: `xdelta3-3.1.0-x86_64.exe`, rename it to `xdelta3.exe`).

## 3. Apply the patch

Command line, from the folder holding both files:

    xdelta3 -d -s "Style Book - Cinnamoroll (Japan).nds" stylebook_en.xdelta "Style Book - Cinnamoroll (EN).nds"

`-d` = decode (apply), `-s` = the clean ROM it patches from.

The result must be 16,777,216 bytes with sha1
`dac06a303ce85e90deb9ee526959fbc6e483fc7d`.

## 4. Play it

Open the patched `.nds` in melonDS (or a flashcart). The emulator writes its save
file next to the ROM.

## If it fails

`xdelta3: target window checksum mismatch: XD3_INVALID_INPUT` means the ROM you
supplied is not the one the patch was built from - re-check the sha1 above rather
than trying to force it.

Graphical option: **Flips** or **Delta Patcher** can apply xdelta patches if you
prefer clicking to typing.
