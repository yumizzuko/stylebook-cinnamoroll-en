# Credits

## Project

**yumizzuko** — project lead (also known as yamizzuko, yumi, yami and yamzz).

* **Text hunting**: finding where the game keeps each piece of Japanese text.
* **All graphical changes**: every label, button, banner, stamp, member card
  and how-to-play page whose text is baked into the game's image data was
  repainted by hand in **IbisPaint**. The build only writes those finished PNGs
  back into the ROM's tiles; it does not redraw them.
* **English editing and proof-reading**: adjusting the wording, fixing syntax
  and smoothing lines that read stiffly, before they went into the build.
* **Testing**: playing the patched ROM in melonDS and reporting what still
  looked wrong, which is what drove most of the fixes.
* Translation decisions and review.

**Buffy (the Codebuff AI agent)** — everything else.

* Reverse engineering the ROM: ARM9 disassembly, pointer tables, tile and
  sprite formats, the text converter.
* All of the code: the build, the asset importers, the relocation arena and
  every helper script in `tools/` and `work/`.
* Writing the English text (the 1,568 diary entries, menus, intro, schedule,
  shop, profiles and help bubbles) from the model's own Japanese knowledge — no
  machine translation, no existing fan translation, no online dictionary — and
  encoding/relocating it to fit the game's font and fixed slots.
* Building, verifying and packaging the translation, and writing this
documentation.

This was done with free software freely available online — ndspy, Pillow,
xdelta3, dsd, Capstone, Python and melonDS; they are credited below.

## Tools and libraries

This translation was produced with, and would not exist without, the following
software. Each entry is credited to its author(s) and license.

| Tool | Author / project | License | Used for |
|---|---|---|---|
| [ndspy](https://github.com/RoadrunnerWMC/ndspy) 4.2.0 | RoadrunnerWMC and contributors | MIT | Reading the ROM and rebuilding its filesystem (file table, FAT, arm9/arm7, banner) |
| [Pillow](https://python-pillow.org) 13.0.0 (PIL) | Jeffrey A. Clark, Alex Clark and the Pillow contributors | HPND | Loading and saving the painted PNGs, indexed-colour and palette handling |
| [xdelta3](https://github.com/jmacd/xdelta-gpl) 3.1.0 | Josh MacDonald | GPL-2.0 | The released patch format (`stylebook_en.xdelta`); binary is not distributed |
| [dsd](https://github.com/AetiasHax/dsd) | Aetias and contributors | MIT | Unpacking the clean ROM (`extracted/`) and producing the ARM9 disassembly (`disasm/`) used for research |
| [Capstone](https://www.capstone-engine.org) 5.0.9 | Nguyen Anh Quynh and contributors | BSD-3-Clause | ARM/Thumb disassembly in the one-off analysis scripts |
| [Python](https://www.python.org) 3.12 | Python Software Foundation | PSF-2.0 | Runtime for the build and all helper scripts |
| [melonDS](https://melonds.kuribo64.net) | Arisotura and the melonDS contributors | GPL-3.0 | Emulator used to test the patched ROM |
| [IbisPaint](https://ibispaint.com) | Ibis Inc. | proprietary (free app) | Hand-repainting every baked-image label and page |

The code in `tools/` and `work/` was written for this project. The low-level
format readers (`tools/nitro2d.py`), the tile/sprite painters (`work/paint.py`,
`work/patch_art.py`) and the 5x7 pixel font (`work/pixelfont.py`) are original
work released under the MIT license in [`LICENSE`](LICENSE).

## Game and trademarks

*Style Book - Cinnamoroll* (ニンテンドーDS, Japan) and all of its characters,
artwork, music and text are © **Sanrio Co., Ltd.** and the game's respective
developers and publishers. All rights reserved.

Cinnamoroll, Sanrio and the related character names are trademarks of Sanrio
Co., Ltd. Nintendo DS is a trademark of Nintendo.

This is a non-commercial fan translation. It contains no game data and no ROM:
the repository ships only original tooling, original English text, repainted
artwork made for this project, and a patch that must be applied to a copy of
the game you legally own.

## Thanks

* RoadrunnerWMC, for ndspy and for documenting the DS ROM format so clearly.
* Aetias, for dsd, which made the ARM9 analysis tractable.
* The melonDS team, for a DS emulator accurate enough to trust while testing.
