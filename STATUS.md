# Translation status and known limitations

## Done

* comment/diary corpus - 1,568 entries
* intro, title, menus, tools, connection screens
* profiles: name entry, zodiac, blood type, favourites, birthday picker
* schedule: month view, day view, editor, all bubbles
* shop: item names, descriptions, prices, buy dialog, points messages, gift bags
* member card: smile points, all eleven rank names
* how-to-play pages help001a-006b (repainted art)

## Known limitations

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
