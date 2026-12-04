# Japanese strings for retranslation

`japanese_strings.csv` is every Japanese text string the game draws, plus the
English the current patch ships for it. It exists so a Japanese speaker can
check or redo the translation without touching the build.

Regenerate it after changing the translation tables:

```bash
python tools/export_text_csv.py
```

## Columns

| Column | Meaning |
|---|---|
| `area` | Where the string appears: intro, speech bubble, shop item, diary comment, calendar holiday, money book, save/system, ... |
| `id` | `arm9:0x...` = its address in the ARM9 binary; `commentNN.csv rNN cN` = the comment file, row and column; `item ...` = the shop record field |
| `japanese` | The original text, byte-for-byte. Line breaks are real newlines inside the cell. |
| `english_current` | What the patch shows today. Empty when nothing has been translated. |
| `status` | `translated` or `untranslated` |
| `jp_line_widths` | Characters per line of the Japanese, e.g. `4+9` = two lines of 4 and 9. This is the space the game reserves. |
| `notes` | Which screen or character uses it, and the width or byte limit that applies. |

Rows are grouped by area and sorted by id. The file is UTF-8 with a BOM, so
Excel opens the Japanese correctly; LibreOffice, Numbers, VS Code and pandas
read it too.

## What is in it

2301 rows: 2062 translated, 239 untranslated.

* **1700 diary comments** from the 13 `commentNN.csv` files, 1568 translated.
* **207 shop item strings** (list name, detail name, description for 69 records).
* **158 speech bubbles**, 19 intro lines, 158 profile/member-card values,
  13 date format strings, 47 pal profile fields, 11 rank names.
* **132 untranslated diary comments and 107 untranslated ARM9 strings** - these
  are described below.

## Width rules (important)

The game has no proportional font. A character is a fixed cell, and the English
is written as fullwidth Shift-JIS because the text renderer only maps
double-byte characters.

* **Speech bubbles:** 12 cells per line maximum. Line count should stay the
  same as the Japanese so the box still fits.
* **Shop items:** list name 13 cells, detail name 8 per line, description 8 per
  line (the Japanese uses 7).
* **Diary comments:** each line has its own fixed byte budget; the padding is
  what keeps the file size unchanged. `jp_line_widths` is the budget. Keep the
  same number of lines, and do not exceed the Japanese width of each line.
* **Fixed slots** (pals' cards, ranks, "EMPTY.", dates): the note gives the
  byte size. English must fit the slot; it cannot move.
* The UI font has no apostrophe, slash or percent glyph. Write around them
  (`do not` rather than `don't`), and only `space ! ? . , - :` are available.

## Untranslated strings the survey found

These are real Japanese strings still reachable in the code but not covered by
`build_demo.py`. They are listed with an empty `english_current`:

* **Calendar holidays** at `0x8EF88`-`0x8F0B8` (休日, 元日, 海の日, ...) and the
  substitute-holiday names at `0x8F170`/`0x8F180`. The calendar still shows
  these in Japanese.
* **Money book units** `くりこしきん`, and the `%d万` / `%d億` format strings.
* **Profile registration dialogue** at `0x90890`-`0x90B88` (the first-run
  questions and reactions). The same lines also exist translated in the intro
  block at `0x94874`; these copies are separate and currently Japanese.
* **Save/data management and system messages** at `0x93E00`-`0x95260`: memory
  warnings, "clear the save data?", DS card errors, name-length warnings.
* **Small confirmation lines** such as `まちがい！`, `このアイテムを\nつかいますか？`,
  `シールは\nこのいちでいいかな？` and `なにもありません` copies with leading
  spaces.
* A few entries like `ください` / `きました` are fragments the game assembles
  into longer messages; translate them in context.

## Diary comment caveat

The corpus has 1700 non-empty comment cells, but only 1568 are translated. The
missing 132 are all in the **sixth column**, which is stored **without quotes**
in the CSV. `tools/comment_csv.py` only rewrites quoted fields, so those cells
are left as Japanese and there is no English for them in `comment_en.py`. Any
retranslation of them needs a matching change in the rewriter as well.

## What is not in this file

Text baked into graphics is not a string and cannot be exported here:

* schedule field labels (`c_day`, `sche01`), calendar holiday labels, menu
  pills, help page labels and six of the ten stamps;
* the 25-row help menu, `prof_01`/`prof_06`/`prof_07`, `memory01`-`03`,
  `pocket_02`-`05`, `help001a`-`help006b`.

Their exports and paint-ready PNGs are in `images_to_translate/`; see
`WORKSPACE.md` §3 for how they are painted and imported.

## Using it

1. Filter `status = untranslated` for the gaps, or work area by area.
2. Replace or correct `english_current`, respecting `jp_line_widths` and the
   note.
3. Send the CSV back (issue, pull request, or just the edited file). The tables
   in `build_demo.py` and `comment_en.py` are the source of truth; the CSV is
   regenerated from them.

## Licences and credit

The Japanese text is © Sanrio / the game's rights holders and is included only
as reference for translation. This project ships no ROM data: the patch applies
to a ROM the user supplies. See `CREDITS.md` and `LICENSE`.
