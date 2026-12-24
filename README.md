# 🪽 Style Book - Cinnamoroll / スタイルブック ～シナモロール～ — English fan translation 🪽

an English translation of **Style Book - Cinnamoroll** - a Japanese-only release now available for all in English, delivered as an
xdelta patch that is applied to your own copy of the retail Japanese ROM ! ꒰১  ິ໒꒱

> This repository contains **no ROM data**. You need to supply the Japanese ROM
> yourself. If you do not own a cartridge you cannot legally obtain one from us.

## how to patch the game ꩜

```
stylebook_en.xdelta      xdelta3 patch (147 KB)
```

1. get the Japanese ROM:
   - name: `Style Book - Cinnamoroll (Japan).nds`
   - size: `16,777,216` bytes
   - format: **decrypted**
   - sha1: `0d6303819b4ce160fc4a2f608f89bd2ae4d4faa8`
   - ROM code `ABSJ`, title `STYLEBOOK-CN`, maker `B2`

   The No-Intro set lists this game twice. Use the **decrypted** dump above.
   The encrypted dump (`1e01a6e3171625daa3c21afac4780cabfc3892af`) is a different
   file and the patch will refuse it.
2. apply the patch. easiest way is **Delta Patcher**, a free GUI with xdelta3 built
   in (<https://github.com/marco-calautti/DeltaPatcher/releases>): pick the ROM
   as *Original file*, `stylebook_en.xdelta` as *XDelta patch*, choose an output
   name and click **Apply patch**. Android users can use **UniPatcher**.

   or install `xdelta3` (<https://github.com/jmacd/xdelta-gpl/releases>) and run:

   ```bash
   xdelta3 -d -s "Style Book - Cinnamoroll (Japan).nds" stylebook_en.xdelta "Style Book - Cinnamoroll (EN).nds"
   ```

3. the result must be `16,777,216` bytes with sha1 `275424d573fa8105880b652f08eed1d2e5630d04`.

see [`PATCHING.md`](PATCHING.md) for a slower walkthrough with the GUI option ꩜

## what is translated ꩜

| Area | State |
|---|---|
| DIARY / FRIEND messages — all 1,568 entries | translated |
| INTRO, title screen, main menus and toolbar (MENU and SEARCH) | translated |
| PROFILES: field labels, zodiac, blood type, favourites | translated |
| SCHEDULE bubbles and date lines | translated |
| SHOP: item names, descriptions and dialogs | translated |
| TOOLS and CONNECT screens and dialogues | translated |
| HELP menu and how-to-play pages (help001–006) | translated / repainted |
| Member card, smile points, all eleven ranks | translated |
| Diary stamps | 6 of 10 repainted; the other 4 still need to be repainted (in-progress !) |
| MEMBER CARD, smile points and all eleven rank names | translated |
| Prompt buttons (Back, Yes, No) | translated |
| and probably other stuff | _still gotta figure it out_ |

everything below that is still Japanese, plus the cosmetic limitations (the
header date the schedule draws from code, the bubble font's missing glyphs, the
item-name width and the speckle on some help pages), is listed in
[`STATUS.md`](STATUS.md). how the build works internally — the three text
mechanisms, the data tables, the painting rules and the gotchas — is written up
in [`WORKSPACE.md`](WORKSPACE.md).

## what isn't translated yet / known bugs (that i know of) ꩜

| Area | State |
|---|---|
| Schedule on-screen field labels (TIME, DETAILS, TODAY, CALENDAR, DAY/WEEK/MONTH, TITLE, START/END, NOTE, H/M) | not translated (in progress) |
| Calendar holiday names | not translated |
| 4 of the 10 diary stamps | not translated (in progress) |
| Money book 万 / 億 units and the carry-over row | not translated |
| A little colour speckle on some repainted help pages | idk how to fix those... |
| HELP tutorial images (from 007 to 025...) | not translated (in progress) |
| ... and probably more (especially all of the Wireless DS Connection dialogue) | _still gotta figure it out_ |

## what remains and will remain unchanged ꩜

some things are left Japanese on purpose — they are not bugs and they will not
change in later releases:

| Item | Why it stays |
|---|---|
| Voice clips, music and sound effects | all audio is untouched: the Japanese voice clips, the background music and every jingle stay exactly as shipped |
| The yen sign (`円`) | money amounts still use the Japanese `円` mark instead of `¥` |
| The game's original logo | the *Style Book - Cinnamoroll* logo on the starting screen is kept exactly as it is, not repainted |

## help review the English ! ꩜

this translation has not been checked by a native speaker, and it is **greatly
encouraged** that a native or genuinely skilled Japanese speaker reads back
through it. if a line sounds off, choppy or just unlike something a person
would say, please open an issue or a pull request — both accuracy and the way
the English reads are fair game, and the build verifies that a replacement still
fits its box before it can be merged ! ໒꒰ྀིᵔ ᵕ ᵔ ꒱ྀི১

## retranslate from the Japanese ꩜

[`translation/japanese_strings.csv`](translation/japanese_strings.csv) has every
Japanese string the game stores as text — 2,296 rows from the intro, menus,
speech bubbles, shop, profiles, save messages and the 1,700 diary comments —
next to the English the current patch shows, where the line appears and its
width limit. A full scan of ARM9 and every ROM file found no text outside those
sources; text painted into graphics is not a string and is not listed. Filter
`status = untranslated` to see what is still Japanese. The
[`translation/README.md`](translation/README.md) explains the columns, the
fixed-width rules, the coverage check and the gaps the survey found. Regenerate
it with `python tools/export_text_csv.py`.

## build it yourself ꩜

everything is rebuilt from the clean ROM by one script, which also writes the
hand-painted PNGs back into the ROM's tiles:

```bash
python -m pip install -r requirements.txt
python tools/build_demo.py        # writes work/out/stylebook_en_demo.nds
```

the build prints `file sizes unchanged: True` and `verify: OK` when the result is
sound; every edited file keeps its original size.

what each tool does:

| Path | Purpose |
|---|---|
| `tools/build_demo.py` | the whole build: strings, art, checks |
| `tools/intro_text.py` | fullwidth encoding + relocation arena |
| `tools/nitro2d.py` | NCGR / NCLR / NSCR / NCER readers |
| `tools/bg_image.py` | write a painted PNG back into a screen's tiles |
| `tools/stamp_sheet.py` | export / import the diary stamp picker |
| `tools/comment_csv.py` | comment table checks (`check`, `todo`, `coverage`) |
| `tools/export_text_csv.py` | export every Japanese string + current English to `translation/japanese_strings.csv` |
| `work/` | one-off scripts used to research and convert the data |

`extracted/` (the unpacked ROM) is not in the repository — regenerating it is a
local step, and it contains retail data.

Before you push a change to GitHub, run the privacy check:
`python tools/check_private.py` — see [CHECK.md](CHECK.md).

## where the translation comes from ꩜

the Japanese was read straight out of the game — the Shift-JIS strings in ARM9,
the `commentNN.csv` friend messages and the text painted into the help pages —
and translated by the AI agent from its own knowledge of Japanese. no
machine-translation service, no pre-existing fan translation and no script dump
from elsewhere was used, and no online dictionary was queried while writing it:
the readings come from the model's trained language knowledge, with the game's
own context (who is speaking, which screen, which kana are used) settling the
ambiguous cases.

that is also why the review call above matters. afterwards **I (yumizzuko)** went over
the English: proof-reading, adjusting wording, repairing syntax and smoothing
lines that read stiffly before they went into the build 🧸ྀི

## credits ꩜

**yumizzuko (me)** — also known as yamizzuko, yumi, yami and yamzz — project lead: text hunting, testing in melonDS, English editing
and proof-reading (wording, syntax and a smoother read), translation decisions,
and every graphical change. Each label, button, banner, stamp, member
card and help page whose text is baked into the game's images was repainted by
hand in **IbisPaint**.

**Buffy, the Codebuff AI agent** — everything else: the reverse engineering, all
of the code, the English text, the build and this documentation, written with
free tools available online.

the build stands on other people's work — ndspy, Pillow, xdelta3, dsd, Capstone,
Python, melonDS and IbisPaint are credited with their authors and licenses in
[`CREDITS.md`](CREDITS.md), together with the game's copyright notice.

## legal ꩜

Fan translation, non-commercial, no ROM included. *Style Book - Cinnamoroll* and
all of its characters and artwork belong to Sanrio and the game's developers and
publishers. The source code of the translation tools is MIT licensed (see
`LICENSE`); the translated text and repainted art are shared for use with a
legally owned copy of the game only. Full attributions are in [`CREDITS.md`](CREDITS.md).

⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣀⣤⡤⠤⠤⠤⣤⣄⣀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⡤⠞⠋⠁⠀⠀⠀⠀⠀⠀⠀⠉⠛⢦⣤⠶⠦⣤⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⢀⣴⠞⢋⡽⠋⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠃⠀⠀⠙⢶⣄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⣰⠟⠁⠀⠘⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢰⡀⠀⠀⠉⠓⠦⣤⣤⣤⣤⣤⣤⣄⣀⠀⠀⠀
⠀⠀⠀⠀⣠⠞⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣴⣷⡄⠀⠀⢻⡄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠻⣆⠀
⠀⠀⣠⠞⠁⠀⠀⣀⣠⣏⡀⠀⢠⣶⣄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠹⠿⡃⠀⠀⠀⣧⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠸⡆
⢀⡞⠁⠀⣠⠶⠛⠉⠉⠉⠙⢦⡸⣿⡿⠀⠀⠀⡄⢀⣀⣀⡶⠀⠀⠀⢀⡄⣀⠀⣢⠟⢦⣀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣸⠃
⡞⠀⠀⠸⠁⠀⠀⠀⠀⠀⠀⠀⢳⢀⣠⠀⠀⠀⠉⠉⠀⠀⣀⠀⠀⠀⢀⣠⡴⠞⠁⠀⠀⠈⠓⠦⣄⣀⠀⠀⠀⠀⣀⣤⠞⠁⠀
⣧⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣼⠀⠁⠀⢀⣀⣀⡴⠋⢻⡉⠙⠾⡟⢿⣅⠀⠀⠀⠀⠀⠀⠀⠀⠀⠉⠉⠙⠛⠉⠉⠀⠀⠀⠀
⠘⣦⡀⠀⠀⠀⠀⠀⠀⣀⣤⠞⢉⣹⣯⣍⣿⠉⠟⠀⠀⣸⠳⣄⡀⠀⠀⠙⢧⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠈⠙⠒⠒⠒⠒⠚⠋⠁⠀⡴⠋⢀⡀⢠⡇⠀⠀⠀⠀⠃⠀⠀⠀⠀⠀⢀⡾⠋⢻⡄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢸⡇⠀⢸⡀⠸⡇⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⠀⠀⢠⡇⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠘⣇⠀⠀⠉⠋⠻⣄⠀⠀⠀⠀⠀⣀⣠⣴⠞⠋⠳⠶⠞⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠳⠦⢤⠤⠶⠋⠙⠳⣆⣀⣈⡿⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠉⠉⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
