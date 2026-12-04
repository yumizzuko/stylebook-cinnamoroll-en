# Where the text lives — Style Book - Cinnamoroll (ABSJ)

Short answer: **both**. Dialogue is plain Shift-JIS text files you can edit
directly; menus, help pages, buttons and stage cards are painted pixels inside
graphics files; and there is one real bitmap font used to draw the text-file
strings at runtime.

---

## 1. Extraction check (everything parsed)

| Layer | Result |
|---|---|
| ROM header / arm9 / arm7 / banner / ITCM / DTCM | extracted, sizes match header |
| NDS filesystem | 1,155 files, 0 empty, names from the ROM's own file-name table |
| NCGR (tiles) | 330 / 330 parsed, 0 failures |
| NCLR (palettes) | 331 / 331 parsed, 0 failures |
| NSCR (screens) | 181 / 181 parsed, 0 failures |
| NCER (cells) | 149 / 149 parsed, 0 failures |
| NANR (animations) | 149 / 149 parsed, 0 failures |
| SDAT (sound) | 6 SSEQ + 2 SBNK + 2 SWAR + 37 sample blobs |
| ARM9 disassembly | 610,944 bytes covered, 4,143 symbols |

Every Nitro-2D asset in the ROM opens without error, so nothing is missing from
the asset layer. (Sprite cells are parsed but not rendered to PNG — documented
in README.md.)

---

## 2. Text source A — the dialogue files (directly editable)

```
decompiled/text/csv_utf8/comment00.csv … comment12.csv     (13 files)
extracted/files/comment00.csv …                           (originals, Shift-JIS)
```

* Format: quoted CSV, **6 columns per row, 501 rows total**, CRLF line endings.
* Encoding: **Shift-JIS (CP932)** — the UTF-8 copies are for editing; the copies
  in `extracted/files/` are the bytes the game reads.
* Line breaks inside a cell are literal `\n` and are the on-screen line breaks —
  the game does not word-wrap, so keep each line within the original width.
* Placeholder tokens that the engine substitutes at runtime — keep them:
  * `友達ニックネーム` → the friend's nickname
  * trailing single characters `笑`, `片`, `ばぶ` → emotion markers
  * `　` (U+3000 ideographic space) used as spacing
* No control bytes (0x00-0x1F) appear in the CSVs.

Each file is a pool of comment variants for one situation; the row index and
column correspond to the variant the game picks.

How the game loads them (from the disassembly):

```
0x02094728  "comment%1d%1d.csv"     -> referenced by func_0205438c
func_0205461c                       -> string scanner; 0xFD + byte = inline
                                       control code, 0xFD 0x80+ = 2-byte skip
```

---

## 3. Text source B — baked into graphics (not editable as text)

Two different kinds of pixel text exist in the game, and they need different
editing models.

### 3a. Pre-baked UI text — edit the PNG and reimport over its NCGR/NCLR/NSCR

Menus, the tutorial, help pages, stage/rule cards, help-menu buttons and the
title screen are **drawn pixels inside NCGR tilesets / NSCR screens**, with no
string table behind them. Each such graphic is one extracted file that you can
edit as a PNG and re-import over its NCGR/NCLR pair — the standard workflow.

Evidence (already decoded in `decompiled/graphics/screens/`):

* `helpmenu.png` — the help-topic list, legible Japanese, read straight off the
  tilemap.
* `help025b.png` — a full help page of dense Japanese body text, 1024 tiles.
* `help001a/b`, `help002a/b` … `help025a/b` — 25 help pages, all pre-rendered.

For these, the rule is: find the screen PNG that contains the text, edit it,
and re-import it over the matching NCGR/NCLR (and NSCR if the screen's tilemap
is what holds the layout).

### 3b. Runtime font-composite text — baked pixels, but no standalone reimportable file

Some visible text is **also** pixels, but it is **not** stored in any extracted
file as a standalone graphic. The opens sequence (intro 1–5) is the example:

* the bottom prompt `画面にタッチしてね！` (intro 1–4)
* the round buttons `ひだり` / `みぎ` (intro 5)
* the form labels on the orange bars (intro 5)

For these, you can see the text on screen and you can paint English into a crop
of the frame, but there is **no extracted file you can point to** as "the prompt
text PNG" or "the button text PNG". That is not because it was missed — a pixel
sweep over all 181 decoded screens and all tilesets found the prompt's pink-text
signature in **none** of them. `touch02` (the backdrop the prompt sits on) is
confirmed textless: sky gradient + 6 white clouds + solid black bottom band.

What these actually are: the label/backdrop is pre-baked (e.g. `touch02` for the
prompt; the intro-5 striped bottom-screen composite for the buttons/labels), and
the pink text on top is drawn at runtime from the bitmap font `1414.bin` + its
palette `font_c.NCLR`. So the text exists only as a runtime composite — inside
the captured intro frames (`sequences/intro 1.png` … `intro 5.png`) — not as a
reimportable source graphic.

Consequence: you cannot translate these by "edit a PNG and reimport over its
NCGR/NCLR/NSCR", because there is no such source file for the text. To make
English show up you must supply the text pixels yourself at the point the screen
is composed — i.e. replace the whole bottom-screen composite the game draws
during the intro (backdrop **and** your English text together), or replace the
font glyphs so the engine draws your English with the same palette/position.
Both are a different problem than the standard pre-baked-UI path, and both need
the actual screen-composite or glyph-replacement method, not a simple NCGR/
NCLR/NSCR reimport.

(This is why `touch02` alone is textless and why no single file in the project
holds the composited prompt text.)

---

## 4. The font — `1414.bin` (the reason 3b exists)

This is the font the game uses to draw CSV dialogue strings at runtime, and it
is also the reason the intro prompt/buttons/labels (section 3b) are not
standalone reimportable graphics: those texts are rendered from this same font
at runtime onto a backdrop, not stored as pre-baked PNGs. The font lives in
`extracted/files/1414.bin` (referenced by the ARM9 as `/1414.bin`, 129,088
bytes).

* **4,034 glyphs, 16×16 pixels, 1 bpp**, 32 bytes per glyph, MSB-first rows.
* Glyph order follows the Japanese character-set order (JIS X 0208 rows): ASCII
  and JIS punctuation first, then digits/latin, hiragana, katakana, symbols, and
  a kanji block at the end (glyph ~0xD98 onward).
* Palette for text comes from `font_c.NCLR` (16-colour palette file, loaded by
  `func_0201ba38`).
* Shift-JIS → glyph index conversion is done in code (`func_02010eb4`), which
  folds character ranges onto the internal code space (e.g. full-width digits
  `0x824F..0x8258` → 1..10, `A-Z` `0x8260..0x8279` → 11..36, hiragana
  `0x829F..0x82F1` → 0x4FF.., katakana `0x8340..0x837E` → 0x5EE..).

Rendered for you:

```
decompiled/font/font_sheet.png       all 4,034 glyphs, 32 per row
decompiled/font/font_rows_XXXX.png   same sheet in 16-row strips
```

Latin letters (both ASCII and full-width) and digits are present in the font,
so an English patch can be drawn with existing glyphs — no new font has to be
authored unless you want a different typeface.

---

## 5. Practical consequences for translation

1. Dialogue: edit `comment*.csv`, keep Shift-JIS, keep 6 columns and the `\n`
   line breaks, keep the placeholder tokens. This is 100% of the scripted
   conversational text.
2. Pre-baked UI/help/card/title text: edit the matching PNG from
   `decompiled/graphics/screens/` (or the raw tileset in
   `decompiled/graphics/tiles/`) and re-import it over its NCGR/NCLR (and NSCR
   if the tilemap is the layout source). This is the standard path.
3. The intro prompt + intro-5 buttons + intro-5 form labels are **not** on this
   path. They are runtime font composites (backdrop + font-drawn text), and there
   is no extracted source file you can reimport to put English back — the prompt
   text sits on the textless `touch02` backdrop, the button/label text is
   font-drawn onto the intro-5 bottom-screen composite. To translate these you
   edit the frame crops in `work/intro_baked_text/` (or the full intro frames)
   as pixel art, and reinject at the **screen-composite level** (replace the
   composite screen the game shows, backdrop + your English together), or
   substitute font glyphs. That is the fix for "paint English and have it display
   back" here — not a PNG reimport over an NCGR/NCLR/NSCR.
4. Because the engine draws CSV text with a fixed 16×16 font, an English line
   must fit the same number of characters per line as the Japanese original —
   check the line lengths in the CSV (they are already line-broken for you).
5. Nothing else in the ROM contains Japanese text: a full Shift-JIS scan of
   arm9, arm7, the SDAT and all graphics found the strings only in the CSVs.
