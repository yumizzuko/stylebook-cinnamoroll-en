# Workspace: how the translation is built

Internal documentation for this project. The user-facing readme is `README.md`;
this file explains the pipeline, the data tables and the gotchas.

Everything here was produced from the untouched retail ROM:

```
Style Book - Cinnamoroll (Japan).nds
size    16,777,216 bytes
format  decrypted  (encrypted dump sha1 1e01a6e3171625daa3c21afac4780cabfc3892af)
sha1    0d6303819b4ce160fc4a2f608f89bd2ae4d4faa8
code    ABSJ   title "STYLEBOOK-CN"   maker B2
```

The ROM layer was unpacked with `dsd-windows-x86_64.exe` (in the parent folder).
Everything Nitro-2D / SDAT related is decoded by the scripts in `tools/`.

## Setup on a new machine

```bash
winget install -e --id Python.Python.3.12
python -m pip install -r requirements.txt
```

Building needs only Python, `ndspy` and `Pillow`. `extracted/` (the unpacked
filesystem) is not in the repository: regenerate it with `dsd` from the clean
ROM before building.

## Folder layout

| Path | Contents |
|---|---|
| `extracted/` | raw ROM layer: header, `arm9/`, `arm7/`, `banner/`, `files/` = the whole NDS filesystem with names preserved |
| `tools/` | the build and its libraries |
| `work/` | one-off research/conversion scripts, plus `work/out/` renders |
| `images_to_translate/` | PNG exports of baked art, painted by hand and read back |
| `translated images/help and stamps/` | the finished painted PNGs |
| `sequences/` | extracted text/csv dumps used during the survey |
| `bugs and errors/` | screenshots of problems found while testing |
| `stylebook_en_demo.nds` | the current build (same file as `work/out/stylebook_en_demo.nds`) |
| `stylebook_en.xdelta` | xdelta3 patch from the clean ROM to the build |

Ignored by git: all ROMs and saves, `extracted/`, `decompiled/`, `disasm/`,
`work/out/`, `images_to_translate/`, screenshots.

## How the text is stored

Three different mechanisms, and the section you are translating decides which
one applies. This table is the short version — one row per screen, listing every
mechanism that screen actually needs.

### Which mechanism a screen uses

| Section | Relocated string | Fixed-slot string (in place) | Baked art |
|---|---|---|---|
| Intro | intro dialogue, `intro_text.py` (`0x94874`–`0x94BB0`) | — | `t_i_02` "TOUCH HERE!" prompt, "LOOK UP / READ IT" banner (`paint_note`) |
| Profile | `ZODIAC` (table `0x91708`), `FAV_VALUES` (table `0x91774`) | six pal records at `0x90C24` (nickname, likes 1–3, hobby, talent, self intro); FAV CHARA name; SIGN SETTING on/off (`0x91824`, `0x9182C`) | `prof_01` member card, `prof_06` face select, `prof_07` birthday picker; field tabs/labels (`paint_prof_fields`); FRIENDS buttons and signature menu (`paint_prof_buttons`, `paint_signature`); `prof_10` category table (`paint_fav_table`) |
| Schedule | the six `BUBBLES` entries (month view, day view, start/end time) | `SCHED_DATES` (two `%4d年%2d月%2d日(%s)` copies), `SCHED_NUMS` (lone `月` → `/`) | **not done yet:** `c_day` and `sche01` label maps — TIME, DETAILS, TODAY, CALENDAR, BIRTHDAY, DIARY, DAY/WEEK/MONTH, TITLE, START, END, NOTE, H/M. Exports wait in `images_to_translate/schedule/`; no PNG is read by the build |
| Shop | all 69 `ITEMS` records (`0x7662C`, stride `0x18`); shop `BUBBLES` (welcome, pick item, confirm, got it, no more, not enough points, gift-bag halves, who for, `Wrong!`, smile points) | — | `shop_i` / `shop_i4` header plates (`paint_diary_art`); `SHOP` pill (`PILLS`) |
| Tools | tool picker, save-data menu, CONNECT/memory bubbles (`BUBBLES`) | — | `paint_commu_pills` buttons, stop button, status panel (`patch_commu_panel`), CONNECT cards (`paint_connect_art`), `memory01`–`03` / `pocket_02`–`05`, `apr_01` picker buttons |
| Help | the guide bubble on every page (`BUBBLES`, table `0x5B71C`) | — | 25-row `helpmenu` (`paint_help_menu`); pages `help001a`–`help006b` (`BG_IMAGES`); six of ten stamps (`stamp_sheet.py`) |
| Diary, lists, money book | diary bubbles, portal status lines (`BUBBLES`); `DATE_ARM9`, `WEEKDAY_ARM9` | `commentNN.csv` (fixed byte budget, see §4); `EMPTY.` placeholders (`0x9078A`, `0x94E7E`, `0x950BE`); `MONEY_DATES`, `MONEY_LABELS` | `diary_i3` / `diary_i4` buttons and item-menu plate (`paint_diary_art`); `diary10_2`; stamps |

How to decide for a string you found:

* a pointer in ARM9 leads to it → relocated string (§1);
* the code addresses a fixed field directly, or a `%d` format string → in place
  (§2), and the slot must be long enough;
* there is no string at all, and kana is visible in an NSCR/NCGR/NCER → baked
  art (§3), exported with `bg_image.py` or `stamp_sheet.py`;
* it is one row of a `commentNN.csv` → the byte-budgeted corpus (§4).

### 1. ARM9 string, relocated and repointed

Most UI text lives in ARM9 as plain Shift-JIS, NUL-terminated, with a 32-bit
pointer to it in a table somewhere in ARM9. The text converter is
`func_02010eb4`, and it only maps **two-byte** Shift-JIS: a single ASCII byte
falls through and repeats the previous glyph, so English has to be written
fullwidth (`Ａ-Ｚ`, `！？．，－`, `U+3000`). `tools/intro_text.py`:

* converts ASCII to the fullwidth glyphs the font actually has (`WIDE`),
* relocates each translated string past `.bss` (`BSS_END = 0x02291EA0`) into
  arena 0, which `func_02066328(0)` hands out — the literal at ARM9 `0x663F8`
  is checked to still point there,
* maps the placeholders `\x01` → `%s` and `\x02` → `%d` because the engine's
  formatter scans for ASCII conversions.

The pointer is then rewritten to the new address. `build_demo.py` keeps these in
lists of `(pointer_field, jp_offset, japanese, english)`:

| list | what |
|---|---|
| `BUBBLES` | every speech bubble (tools, help guide, shop, schedule, erase dialogs) |
| `ZODIAC` | the twelve zodiac names, pointer table at `0x91708` |
| `FAV_VALUES` | the favourite rows' values |
| `ITEMS` | the shop/item records, `(icon, list name, detail name, description)` |
| `PAL_TEXTS`, `INPLACE_TEXT` | strings the engine reads from fixed slots |

Width rules baked into the data, learned the hard way:

* bubbles wrap at **12 characters** per line; the build refuses a longer line
* the item description column wraps at **7 characters**; list names fit ~13
* the UI font has **no apostrophe, slash or percent glyph** — only
  `space ! , - . : ?` exist, so text is written to avoid them
  (`This month`, not `This month's`)
* line count is kept where the box height matters (speech bubbles)

### 2. Fixed-slot text, rewritten in place

Some strings are read from a fixed-size slot, so they are overwritten where they
stand and the leftover bytes are zero-padded. The slot must be at least as long
as the English:

| list | what |
|---|---|
| `MONEY_DATES`, `MONEY_LABELS` | money book dates and the first row's label |
| `SCHED_DATES` | the schedule's `%4d年%2d月%2d日(%s)` copies |
| `SCHED_NUMS` | the lone `月` separator in the day header |
| `LEVELS` | the eleven member-card rank names (table at `0x94810`) |
| `DATE_ARM9`, `WEEKDAY_ARM9` | "today is" line and `Mon`…`Sun` |

### 3. Text baked into art

Labels drawn into tiles are repainted: the screen is exported as a PNG, painted
in IbisPaint, and written back.

* `tools/bg_image.py export|check <set>` — whole background screens at 2×, for
  `BG_IMAGES` in `build_demo.py` (`prof_01`, `memory01..03`, `diary10_2`,
  `pocket_02..05`, `help001a..help006b`)
* `tools/stamp_sheet.py export|check` — the ten diary stamps, one PNG per cell
  at 8×, in `images_to_translate/stamps/`
* `BGS` — small rectangular labels painted from a font (buttons, field units)
* `RECTS`, `CIRCLES`, `PILLS`, `PORTAL_PILLS` and the `paint_*()` helpers —
  sprite-cell labels repainted glyph by glyph, each with its own palette index
  so the runtime palette swap still looks right

Painting rules: keep the original fill and border, take colours from the
screen's own palette (the importer snaps anything else to the nearest entry, and
a 16-colour tile bank with two close shades produces visible speckle), and keep
the painted PNG at the exported size so the tile count still fits the map.

### 4. The comment corpus

`commentNN.csv` in the filesystem holds the "from a friend" messages, one row
per day, six quoted fields, `\n` inside the quotes for line breaks. The kana
font costs two bytes per character, so:

* every entry keeps the same line count,
* every line stays inside its original byte budget (fullwidth cells),
* the rest is padded with full-width spaces (`\x81\x40`),
* icon glyphs (笑 心 泣 汗 贈 驚 片 ♪ ～ 雪 …) stay on their original lines.

`tools/comment_csv.py check|todo|preview|coverage` audits that, and
`work/add_trans.py --dry` validates a batch against real slots before it is
merged into `tools/comment_en.TABLE`.

## The build

```bash
python tools/build_demo.py
```

`main()` runs, in order:

1. load the clean ROM, compute the file-name lookup
2. relocate and repoint every `BUBBLES` / `ZODIAC` / `FAV_VALUES` / `ITEMS`
   string, plus the fixed-slot tables
3. rewrite the comment CSVs from `comment_en.TABLE`
4. repaint sprite and background art (`paint_*` helpers, `RECTS`, `BGS`,
   `BG_IMAGES`, stamps)
5. write `work/out/stylebook_en_demo.nds`
6. re-read the result and check every pointer, string and file size

Expected tail of a good run:

```
changed files: [...]
file sizes unchanged: True
verify: OK
```

`file sizes unchanged` is a hard requirement: the ROM's file table stores a size
per file, and every edited file must keep its original length. `verify` re-reads
the built ROM and confirms each rewritten pointer resolves to the English text.

## Patching

```bash
xdelta3 -f -e -9 -B 33554432 -s "Style Book - Cinnamoroll (Japan).nds" \
        stylebook_en_demo.nds stylebook_en.xdelta
xdelta3 -f -d -s "Style Book - Cinnamoroll (Japan).nds" \
        stylebook_en.xdelta patched.nds        # sha1 453790d5… when it matches
```

The patch is ~147 KB even though 15 M bytes differ: the build re-packs the
filesystem, so most of the difference is content that moved rather than changed.

## Verifying a release

`python work/verify_release.py` checks the patch before it is published:

* hashes the clean ROM and the build against the values in this file;
* decodes `stylebook_en.xdelta` and requires the result to be the build;
* applies the patch to a deliberately corrupted source and requires xdelta3 to
  refuse it;
* compares both ROMs file by file: same 1,155 names, same size for every file,
  and only the 93 translated game files differ.

A patch is a VCDIFF binary diff, so it cannot add a file, a save or an appended
blob: the decoded target is the build, byte for byte. The script prints
`RESULT: OK` only when all of that holds.

## Facts worth not rediscovering

* ARM9 is 611,800 bytes with VA base `0x02000000`; strings sit at file offsets
  like `0x8F284` (VA `0x0208F284`), **not** `0x022xxxxx`.
* Searching only `rom.files` (the filesystem) misses every ARM9 string — that
  produced a wrong "this text is baked" conclusion early on.
* No compressed files (LZ77/Huffman/RLE counts are all 0) and no ARM9 overlays.
* The installed `ndspy` has no `ndspy.nds` module; use `tools/nitro2d.py` for
  Nitro-2D parsing.
* The schedule header prints its month/day number from code, not from a string,
  so `12` / `12/4` stay in front of those bubbles by design (see `STATUS.md`).
* Bash heredocs mangle `\n` inside Python string literals — write such files
  with an editor tool, not a heredoc.
* `git` needs `safe.directory` for this folder (the drive does not record
  ownership).

## Status

See `STATUS.md` for what is translated and the known limitations.
