# `to translate/` — extracted text & translations

Source images: `D:\-- translation projects\style book - cinnamoroll\to translate\` (9 PNGs, 2026-11-30 screenshots).
Renamed, PNG-delivered copies for editing: **`images_to_translate/`** (with `images_to_translate/README.md`).

| # | Image | Japanese (as seen) | English | Notes |
|---|---|---|---|---|
| 1 | `Capture d'écran 2026-11-30 201629.png` | `画面にタッチしてね！` | `Touch the screen!` | Title/attract prompt, **pink** variant (sunset sky). |
| 2 | `Capture d'écran 2026-11-30 201642.png` | `画面にタッチしてね！` | `Touch the screen!` | Same prompt, **blue** variant (day sky). |
| 3 | `Capture d'écran 2026-11-30 201711.png` | `ひだり` / `みぎ` | `Left` / `Right` | Hand-selection round buttons. |
| 4 | `Capture d'écran 2026-11-30 201824.png` | `あと 8 文字` | `8 LEFT` | Character-counter bar; `8` is variable, sits in a white box between the two words. |
| 5 | `Capture d'écran 2026-11-30 201833.png` | `クリア` / `こうほ` | `Clear` / `Cand.` | Write-screen buttons, active state. こうほ = 候補 (candidates). |
| 6 | `Capture d'écran 2026-11-30 201842.png` | `クリア` / `こうほ` | `Clear` / `Cand.` | Same buttons, greyed/disabled state. |
| 7 | `Capture d'écran 2026-11-30 201917.png` | `けす` / (back arrow) / (dashed box) / `アイテム` | `Erase` / (Back) / (Select) / `Items` | Orange toolbar; middle two slots are icons and stay unchanged. |
| 8 | `Capture d'écran 2026-11-30 201931.png` | `もどる` | `Back` | Round back/return button, bottom-right. |
| 9 | `Capture d'écran 2026-11-30 201946.png` | `今まで書いた文字が`<br>`きえちゃってもいいのなら`<br>`もういちどもどるボタンを`<br>`タッチしてください` | `If it's OK to erase`<br>`what you wrote,`<br>`touch the Back button`<br>`one more time.` | 4-line confirmation dialog. |

## Notes

- Transcription verified against the game's own data: rows 1-8 are graphic labels, row 9 is the string at ROM `0x8CCCC`.
- #5 and #6 are the same wording in active vs disabled state (two screenshots kept on purpose: the art has a palette variant per state).
- `Suggest` for `こうほ` is also possible but is one glyph wider than こうほ.

## Where each one lives in the ROM

See `work/strings_report/locations.md` (full offsets, byte proof and patch plan).

- **#9 only** is a real text string: ROM `0x8CCCC` / ARM9 `0x2088CCC`, 87 bytes, pointer `ARM9 0x2088364`. JP verified byte-for-byte.
- **#1-#8** are drawn as bold rounded glyph art, not with the message font: `画面`, `ひだり`, `みぎ`, `こうほ`, `けす` do not occur as text anywhere in the ROM, and `クリア` / `アイテム` / `もどる` only occur inside sentences. Candidate sprite set: `t_i_01` / `t_i_02` (files 1108-1114).
