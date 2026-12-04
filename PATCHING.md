# Patching the ROM (step by step)

You need two things: the Japanese ROM you own, and a patcher — Delta Patcher
(the easy, graphical way) or `xdelta3` (the command line).

## 1. Check your ROM

| property | must be |
|---|---|
| file name | `Style Book - Cinnamoroll (Japan).nds` |
| size | 16,777,216 bytes |
| format | **decrypted** |
| sha1 | `0d6303819b4ce160fc4a2f608f89bd2ae4d4faa8` |

On Windows, `certutil -hashfile "Style Book - Cinnamoroll (Japan).nds" SHA1` prints
the hash. Any other hash means a trimmed, bad dump or a different region, and the
patch will refuse to apply.

The No-Intro set has two entries for this game. This patch needs the **decrypted**
one (the hash above). The encrypted dump has SHA1
`1e01a6e3171625daa3c21afac4780cabfc3892af` and is a different file; decrypt it
first, or use the decrypted dump, and the patch will apply.

## 2. Apply it without the command line (recommended)

**Delta Patcher** is a free, open-source GUI that has xdelta3 built in, so there
is nothing to install and no terminal to open. It runs on Windows, macOS and
Linux.

1. Download it from <https://github.com/marco-calautti/DeltaPatcher/releases>
   (or <https://deltapatcher.net>) and unzip it.
2. Run `DeltaPatcher.exe`. It opens in **apply** mode.
3. **Original file:** your Japanese `Style Book - Cinnamoroll (Japan).nds`.
4. **XDelta patch:** `stylebook_en.xdelta`.
5. **Output file:** pick a name such as `Style Book - Cinnamoroll (EN).nds`.
6. Click **Apply patch** and wait a few seconds.

Use **Delta Patcher 3.1.5 or newer**. This patch is LZMA-compressed, and the
older 3.0.x builds cannot read that. Checksum checking is on by default: if you
see a checksum/"source file" error, the ROM is not the one listed above.

Two things that trip people up: extract the ROM from its `.zip` first (patch the
`.nds`, not the archive), and keep the patch's `.xdelta` extension — Delta
Patcher's file picker only offers `.xdelta` files.

On **Android**, [UniPatcher](https://f-droid.org/en/packages/org.emunix.unipatcher/)
applies xdelta patches on the phone. On **macOS**, [MultiPatch](https://projects.sappharad.com/multipatch)
also works.

## 2b. Or use the command line

Download xdelta3 for your OS from
<https://github.com/jmacd/xdelta-gpl/releases> and put the executable somewhere
on your PATH (Windows: `xdelta3-3.1.0-x86_64.exe`, rename it to `xdelta3.exe`).

## 3. Apply it with xdelta3 (command line)

From the folder holding both files:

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

**Flips** cannot apply this patch: it only handles IPS and BPS. Use Delta
Patcher (above) or xdelta3 itself.
