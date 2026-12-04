from PIL import Image
import os, shutil

SRC = "sequences"
OUT = "work/intro_baked_text"

# Copy originals into the work folder
for i in range(1, 6):
    src = os.path.join(SRC, f"intro {i}.png")
    dst = os.path.join(OUT, f"intro_{i}_full.png")
    shutil.copyfile(src, dst)

# touch01 / touch02 layers (rendered earlier)
touch01 = "decompiled/graphics/screens/touch01_render_check.png"
touch02 = "decompiled/graphics/screens/touch02_render_check.png"
if os.path.exists(touch01):
    shutil.copyfile(touch01, os.path.join(OUT, "touch01_bubble_outline.png"))
if os.path.exists(touch02):
    shutil.copyfile(touch02, os.path.join(OUT, "touch02_backdrop.png"))

# Frame layout (top screen ~ top half, bottom screen ~ bottom half).
# From the vision descriptions and band analysis, approximate pixel boxes.
# intro 1..4 share bottom prompt region; intro 5 differs (form + buttons + bubble).

def crop_and_save(frame, box, name):
    im = Image.open(os.path.join(SRC, frame)).convert("RGB")
    W, H = im.size
    # expand box with padding, clamped to frame
    x0, y0, x1, y1 = box
    x0 = max(0, x0 - 12)
    y0 = max(0, y0 - 12)
    x1 = min(W, x1 + 12)
    y1 = min(H, y1 + 12)
    c = im.crop((x0, y0, x1, y1))
    out = os.path.join(OUT, name)
    c.save(out)
    print("wrote", out, c.size, "from", frame, "box", box)

# Intro 1 (screen split ~ y=421 is the division; top screen 0..421, bottom 421..842)
# Top bubble text region: bubble sits in upper top screen; from description the bubble
# contains "はじめまして！ / ボク、シナモンです！" near top of top screen.
# Approximate: top screen region y 100..315, x 60..500 for the bubble text area.
crop_and_save("intro 1.png", (70, 110, 495, 300), "intro_1_bubble_hajimemashite.png")
# Bottom prompt region: "画面にタッチしてね！" center of bottom screen
crop_and_save("intro 1.png", (90, 430, 472, 620), "intro_1_bottom_touch_prompt.png")

# Intro 2
crop_and_save("intro 2.png", (70, 110, 495, 300), "intro_2_bubble_korekara_stylebook.png")
crop_and_save("intro 2.png", (90, 430, 472, 620), "intro_2_bottom_touch_prompt.png")

# Intro 3
crop_and_save("intro 3.png", (70, 110, 495, 300), "intro_3_bubble_memberscard.png")
crop_and_save("intro 3.png", (90, 430, 472, 620), "intro_3_bottom_touch_prompt.png")

# Intro 4
crop_and_save("intro 4.png", (70, 110, 495, 300), "intro_4_bubble_kantan_shitsumon.png")
crop_and_save("intro 4.png", (90, 430, 472, 620), "intro_4_bottom_touch_prompt.png")

# Intro 5 (different layout)
# First bubble (top screen): "さいしょにおしえて！ / キミは右きき？ / それとも左きき？"
crop_and_save("intro 5.png", (70, 110, 495, 300), "intro_5_bubble_saisho_otoshieta.png")
# Form labels: "みょうじ", "なまえ", "せいねんがっぴ" — orange bars on left, ~ band 2-4
#  みょうじ ~ top bar, なまえ ~ middle, せいねんがっぴ ~ bottom bar
crop_and_save("intro 5.png", (90, 250, 472, 360), "intro_5_form_myouji_namae_gappi.png")
# Buttons: "ひだり" (left), "みぎ" (right) — bottom of bottom screen
crop_and_save("intro 5.png", (90, 640, 472, 790), "intro_5_buttons_hidari_migi.png")
# Second bubble (bottom screen left): "キミはどちらの手で / 文字をかきますか？"
crop_and_save("intro 5.png", (40, 430, 360, 600), "intro_5_bubble_dochira_no_te.png")

print("done")
