# Intro dialogue — English demo

The game's opening dialogue (intro 1–5, the parts that are real ARM9 text rather
than baked-into-image text). 19 strings, 19 of 19 translated.

## Files

| file | what |
| --- | --- |
| `tools/intro_text.py` | extract / check / build / dump |
| `work/intro_text/strings.json` | extracted JP strings + their pointer words (generated) |
| `work/intro_text/intro_en.json` | the English, per bubble (edit this) |
| `work/out/stylebook_intro_en_demo.nds` | playable demo build |

## Commands

```sh
python tools/intro_text.py extract   # rescan ROM (only after changing REGION)
python tools/intro_text.py check     # line count, line width, glyph coverage
python tools/intro_text.py build     # writes work/out/stylebook_intro_en_demo.nds
python tools/intro_text.py dump --rom work/out/stylebook_intro_en_demo.nds
```

`build` refuses to run when `check` fails, and after writing it re-opens the ROM
and verifies every pointer, every string and that nothing else in ARM9, ARM7 or
the filesystem changed.

## Why the text is fullwidth Shift-JIS, not ASCII

The renderer's converter is `func_02010eb4` (ARM9 `0x02010eb4`). It handles:

* `0x0A` → line break (glyph code `0xFE`)
* `0x0D` → dropped
* `0xFD` → escape: emits `0xFF` plus the *next byte* verbatim
* `0x81–0x9F`, `0xE0–0xFD` lead byte → two-byte Shift-JIS lookup → font code

Any other byte (i.e. all of ASCII) takes the two-byte path's reject branch at
`.L_02010fa0`, which stores `r7` **without ever setting it** — the previous
glyph is repeated. So an ASCII overwrite cannot render — an earlier in-place
attempt looked like garbage and was deleted, which is why the strings are
relocated and encoded as fullwidth Shift-JIS.

Font codes implied by that function:

| input | code | input | code |
| --- | --- | --- | --- |
| `0x8140` (space) | `0xFD` | `０-９` `0x824F-58` | 1–10 |
| `0x8143` `，` | `0x8F` | `Ａ-Ｚ` `0x8260-79` | 11–36 |
| `0x8144` `．` | `0xDF` | `ａ-ｚ` `0x8281-9A` | 37–62 |
| `0x8148` `？` | `0xE6` | `0x817C` `－` | `0xF8` |
| `0x8149` `！` | `0xE7` | | |

The ASCII apostrophe (`0x8166`) is **not** mapped, so the English avoids it
("What is your", "Hi! I am", "Let us make", "I will ask").

## Why the strings are relocated

Fullwidth text is 2 bytes per character: the 19 strings need 875 bytes, but
in-place only ~700 are free (the widest span is 63 usable bytes; the intro block
also holds live asset names such as `prof_bg`, `touch02`, `i_15`, `prof_07`,
`i_06`, `prof_06`). So `build`:

1. writes all 19 strings as one 896-byte block at **RAM `0x02291EA0`** — the end
   of `.bss` per the BuildInfo block the autoloader uses (`rom 0x4B5C`:
   bss `0x02095280`–`0x02291EA0`). The autoloader clears BSS *below* it, so the
   text survives boot;
2. **raises the main-heap base to `0x02292300`** (ARM9 `0x663F8`, the word
   `func_02066328(0)` returns; `func_020665e4` starts arena 0's bump cursor
   there). That address *is* the end of `.bss`, so without this step the first
   allocation overwrote the block: the string became empty, the bubble had
   nothing to size itself to and vanished. The cost is 0x460 bytes of arena 0's
   1.3 MB. The other word holding `0x02291EA0` (`rom 0xB5C`, the BuildInfo bss
   end) must stay untouched;
3. rewrites the 19 absolute pointers (each string has exactly one, verified);
4. zero-pads the ARM9 image up to the new block (image `0x955D8` → `0x292220`)
   and rebuilds the ROM with `ndspy`, which re-lays out ARM7/FNT/FAT/banner and
   updates the header + header CRC.

The original JP strings are left untouched in place — nothing is lost.

## Limits

* Line width is 12 cells (the widest original line, `これからスタイルブックを`),
  and line count must match the Japanese so bubbles keep their layout.  A
  bubble with a narrower text area pins its own limit with `"max_cells"`
  in `intro_en.json` (an int, or a list of per-line limits).
* Only A–Z a–z 0–9 space `! ? . , - :` are drawable.
* `verify` checks 19/19 pointers, the text readback, the arena-base word and
  that no other ARM9 byte changed.
* Render confirmed in melonDS: English draws in the bubbles.  Lines of 12
  cells were cut at the bubble edge, then 11-cell lines lost their `?`, so
  the narrow bubbles now stay at 10 cells per line.
* The square confirm bubbles (birthday, nickname/family name/first name
  `Is it OK?`, face `Is this / your face?`) and the intro 5 bottom bubble
  (`Which hand / writes?`) are ~10.9 cells wide: the last cell is partly
  cut, so an 11-cell line loses its final glyph (`?`).  They all carry
  `"max_cells": 10`.
* `"max_cells"` may also be a list, one limit per line.  The intro 5 top
  bubble holds 12 cells on lines 1-2 but only ~10.2 on line 3, where the
  little DS doodle sits in the bottom-right corner: `[12, 12, 10]`.  Its
  line 3 is `left hand?` so the `?` stops short of the doodle.
