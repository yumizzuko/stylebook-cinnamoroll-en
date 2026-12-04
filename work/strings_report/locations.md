# Where the `to translate/` strings live (ROM + ARM9 map)

ROM: `Style Book - Cinnamoroll (Japan).nds` (16,777,216 B)
ARM9: ROM `0x4000` .. `0x995D8`, loaded at RAM `0x02000000` -> `ARM9 = ROM - 0x4000 + 0x02000000`
All 1155 FAT files are **uncompressed** (no LZ77/LZ11/HLZ; first byte histogram: 1140 x `0x52`), so a raw ROM byte search covers the whole game.

Text format in this game: **Shift-JIS, NUL-terminated**, `0x0A` line breaks (unlike the intro bubbles, which use `0xFE` and their own code page).
Messages are referenced through 32-bit pointers, e.g. the erase-confirm message has a pointer at ARM9 `0x2088364`.

## Result per screenshot

| # | Screenshot | Japanese | Kind | Location |
|---|---|---|---|---|
| 1 | `...201629.png` | `画面にタッチしてね！` | **graphic** (bold rounded art) | not a string; see below |
| 2 | `...201642.png` | `ひだり` / `みぎ` | **graphic** (circle buttons) | not a string; see below |
| 3 | `...201711.png` | `あと 8 文字` | **graphic** (counter bar) | not a string; see below |
| 4 | `...201824.png` | `クリア` / `こうほ` | **graphic** (button labels) | not a string; see below |
| 5 | `...201833.png` | `クリア` / `こうほ` (greyed) | **graphic** | same as #4 |
| 6 | `...201842.png` | `クリア` / `こうほ` (greyed) | **graphic** | same as #4 (duplicate of #5) |
| 7 | `...201917.png` | `けす` / (icons) / `アイテム` | **graphic** (toolbar) | not a string; see below |
| 8 | `...201931.png` | `もどる` | **graphic** (back button) | not a string as a label |
| 9 | `...201946.png` | 4-line erase confirm | **TEXT - verified** | ROM `0x8CCCC` / ARM9 `0x2088CCC` |

## 9 - the only text string of this batch (verified)

`ROM 0x8CCCC` / `ARM9 0x2088CCC`, 87 bytes + NUL, pointer at `ARM9 0x2088364` -> `0x2088CCC`.
Decoded straight from the ROM:

```
今まで書いた文字が\nきえちゃってもいいのなら\nもういちどもどるボタンを\nタッチしてください
```

Matches screenshot #9 exactly (4 lines, same wording). Byte-level check:

```
8d a1 82 dc 82 c5 8f 91 82 a2 82 bd 95 b6 8e 9a 82 aa           今まで書いた文字が
0a
82 ab 82 a6 82 bf 82 e1 82 c1 82 c4 82 e0 82 a2 82 a2 82 cc 82 c8 82 e7 きえちゃってもいいのなら
0a
82 e0 82 a4 82 a2 82 bf 82 c7 82 e0 82 c7 82 e9 83 7b 83 5e 83 93 82 f0 もういちどもどるボタンを
0a
83 5e 83 62 83 60 82 b5 82 c4 82 ad 82 be 82 b3 82 a2 00              タッチしてください
```

No free bytes after it (the next bytes are binary data), so an English rewrite needs relocation, exactly like the intro batch.

## Neighbouring text that the screenshots reference

| ARM9 address | Bytes | Japanese | Relevance |
|---|---|---|---|
| `0x2088C38` | 63 | `文字数が\nオーバーしています！\nこれ以上の文字は\n記録できません！` | character-limit warning (related to #3) |
| `0x2091738` | 54 | `ぼくらのだれが\n一番スキかなぁ？\nがめんをタッチしてね！` | the ROM's own "touch the screen" message - note it says **がめん** (kana), not 画面 |
| `0x2091758` | 22 | `がめんをタッチしてね！` | 3rd line of the above |
| `0x2093730` | 56 | `サインへんこうする時は\n右下のもどるボタンを\nタッチしてね` | talks about the もどる button of #8 |
| `0x2093380` / `0x2093390` | - | `あと１回だよ！` / `あと２回だよ！` | the only `あと` strings in the game |

## Why 1-8 are not text

* `画面` - the kanji does not occur anywhere in the ROM (cp932, UTF-16, EUC all 0 hits). A `画面にタッチしてね！` string therefore cannot exist.
* `ひだり`, `みぎ`, `こうほ` - 0 hits in the whole ROM.
* `クリア` - 5 hits, all save-data wording (`１年前のデータはクリア`, `ホントにクリア\nしていいですか？`, ...), none is a button label.
* `けす` - 0 hits as text (one byte-coincidence inside file 685, not text).
* `アイテム` - 9 hits, all inside sentences (`見たいアイテムを\nえらんで\nタッチしてね！`, ...).
* `もどる` - 2 hits, both inside messages (`ARM9 0x2088D02`, `0x209374D`); no standalone label string.
* `あと 8 文字` - no `あと%d文字` / `あと…文字` format exists; the only `あと` strings are `あと１回だよ！`/`あと２回だよ！`.

Font check: the message font `1414.bin` (file 0, 4034 glyphs, 16x16 1bpp) is a **thin** alnum/kana font
(rendered: `work/strings_report/renders/font1414_first64.png`), while the labels in #1/#2/#7 are **bold,
rounded, white-outlined** glyphs. So those labels are graphic glyphs, not text drawn from `1414.bin`.

Candidate asset for the bold glyphs: `t_i_01` (file 1109 NCGR / 1110 NCLR / 1108 NCER) and
`t_i_02` (1113 / 1114 / 1112); `t_i_02`'s palette holds both the pink (30,19,24) and the blue
(10,18,30) used on these screens, and its tileset renders as pink+blue bold glyph sprites
(`work/strings_report/renders/t_i_02.png`). Screens 1/2 backgrounds are `touch01`/`touch02`
(NCGR+NSCR, sky + clouds only - rendered `work/strings_report/renders/screen_touch01.png` / `screen_touch02.png`).

## Patch plan

1. **Text (screenshot #9, and the messages above)** - same pipeline as the intro batch
   (`tools/intro_text.py`): append the English bytes past the current relocated block
   (intro text sits at RAM `0x02291EA0`, 856 B, arena base word raised to `0x02292200`), rewrite the
   32-bit pointer(s), and raise the arena-base word again so the heap never overlaps.
   Line breaks must stay `0x0A`, one `0x0A` per JP line, count preserved (4 lines).
   Watch the length: `今まで書いた文字が` is 20 B, its English line is ~2x, so the message grows;
   relocation makes that free.
2. **Graphic labels (#1-#8)** - needs tile work, not string work:
   decode the NCER/NANR cell list of the owning sprite set, redraw the glyph tiles as English
   (same 16x16-ish cell footprint, same palette indices), and blank the tiles that English no
   longer needs. `ひだり` -> `Left` fits the 3-glyph circle; `クリア` -> `Clear` fits 3 cells;
   `こうほ` -> `Hint`/`Options` needs a check of the button width; `アイテム` -> `Items`fits.

## Open points before patching graphics

* Confirm which NCGR/NCER pair owns each label (the flat tile dump of `t_i_02` is scrambled because
  sprite sheets store tiles out of visual order - needs the NCER cell map).
* Check whether the bold labels are (a) fixed cells per label or (b) glyph-index strings;
  (b) would let us patch text instead of art.
* `あと 8 文字` - find how the counter composes number + unit (glyph sprites vs a `%d` string).
