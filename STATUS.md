# Translation status and known limitations

## Done

* comment/diary corpus - 1,568 entries
* intro, title, menus, tools, connection screens
* profiles: name entry, zodiac, blood type, favourites, birthday picker
* schedule: all bubbles and the date format lines (the on-screen field labels are still art - see the limitations)
* shop: item names, descriptions, buy dialog, points messages, gift bags
* member card: smile points, all eleven rank names
* how-to-play pages help001a-006b (repainted art)

## Known limitations

* **Schedule field labels.** The day view and the entry editor keep their
  labels (TIME, DETAILS, TODAY, CALENDAR, BIRTHDAY, DIARY, DAY/WEEK/MONTH,
  TITLE, START, END, NOTE, H/M) in the tile art. Exports ready to paint are in
  `images_to_translate/schedule/`, but no painted PNG is imported by the build
  yet, so those labels stay Japanese.
* **Money book units.** `%d万` and `%d億` are format strings the code reads in
  place and they still print Japanese units; the carry-over row (`くりこしきん`)
  and twelve `円` labels (`0x8FA9C`-`0x8FAC8`) are untranslated for the same
  reason.
* **Schedule header numbers.** The month view prints `12` and the day view `12/4`
  above the bubble on their own line. That number comes from a formatter inside
  the ARM9 code rather than a translatable string, so it stays. The bubble text
  is arranged so the number reads as a date label.
* **Bubble font limits.** The UI font has no apostrophe, slash or percent glyph,
  so text avoids them (`This month` rather than `This month's`, `Smile pts:`).
* **Item name width.** The shop list fits about 9-13 characters per row; longer
  names are shortened (`PLUM PEN`, `CAFE SEAL`, `MUFFIN`).
* **Help page edges.** A few hand-painted pages, help004b most of all, carry light
  colour speckle on glyph edges because the page palettes are 16 colours per tile
  bank; painting with colours sampled from the page's own palette removes it.
* **Stamps.** Six of the ten stamp tiles are repainted; the rest keep their
  Japanese kana.
* **Holiday names.** The calendar's holiday labels are still Japanese.
* **132 diary comments.** 132 non-empty cells (131 in the sixth column, plus
  `comment03.csv` row 34 column 2) are stored without quotes, and
  `tools/comment_csv.py` only rewrites quoted fields, so those cells stay
  Japanese. They also have no English entry yet. See `translation/README.md`;
  `translation/japanese_strings.csv` lists them with `status = untranslated`.
