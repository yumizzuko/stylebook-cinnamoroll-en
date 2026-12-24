"""Build the English demo.

  intro + dialog text (relocated into ARM9 padding)
  baked sprite labels repainted:  title prompt, LEFT, CLEAR/WORDS/CANCEL,
  toolbar DEL/ITEM, counter bar, BACK

Run:  python tools/build_demo.py
Out:  work/out/stylebook_en_demo.nds
"""
import collections
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'work'))

import intro_text as IT          # noqa: E402
import patch_art                 # noqa: E402
import bg_image                  # noqa: E402
import patch_bg                  # noqa: E402
import stamp_sheet               # noqa: E402
import paint                     # noqa: E402
import ndspy.rom                 # noqa: E402
from PIL import Image            # noqa: E402

OUT_NAME = "stylebook_en_demo.nds"

# --- the erase-confirmation message ---------------------------------------
DIALOG_PTR_ARM9 = 0x2088364
DIALOG_STR_ARM9 = 0x2088CCC
DIALOG_EN = "You will lose\nall you wrote.\nTap Back once\nto confirm."

# --- the member card's level names -----------------------------------------
# The card prints the player's rank from an 11-entry pointer table at ARM9
# 0x94810 (RAM 0x02094810); entry 0 is ポップレベル, the rank a new card shows.
# Ranks are drawn through the same Shift-JIS converter as the bubbles, so plain
# ASCII comes out as the previous glyph repeated: every rank is relocated into
# the text block as fullwidth English, one pointer each, exactly like the
# bubbles.  Names stay within 11 fullwidth glyphs, the widest the card line
# holds next to the SP value.
LEVEL_TABLE_ARM9 = 0x94810
LEVEL_JP_RAM = 0x02094760
LEVELS = [(0x94750, "セレブレベル", "CELEB LEVEL"),
          (0x94760, "ポップレベル", "POP LEVEL"),
          (0x94770, "マジカルレベル", "MAGIC"),
          (0x94780, "ミラクルレベル", "MIRACLE"),
          (0x94790, "プリティレベル", "PRETTY"),
          (0x947a0, "キュートレベル", "CUTE LEVEL"),
          (0x947b0, "スィートレベル", "SWEET LEVEL"),
          (0x947c0, "プチセレブレベル", "PETIT CELEB"),
          (0x947d4, "ゴージャスレベル", "GORGEOUS"),
          (0x947e8, "プレミアムレベル", "PREMIUM"),
          (0x947fc, "プチキュートレベル", "PETIT CUTE")]

# --- speech bubbles drawn with the UI font --------------------------------
# Every Tools (commu) message and the help screen's guide bubble is one
# Shift-JIS string with \n line breaks, referenced by exactly one pointer in
# ARM9 (pointer tables at 0x93A48, 0x93AE4, 0x4BB40, 0x4AB8C, 0x94884 and
# 0x5B71C).  The engine's converter (func_02010eb4) only maps *two-byte*
# Shift-JIS: a single-byte ASCII character falls through and repeats the
# previous glyph, so English has to be written fullwidth (Ａ-Ｚ, ！？．，－ and
# U+3000) - which is also what the intro dialogue uses.  Fullwidth doubles the
# byte count, so every string here is relocated into the block past .bss and
# its pointer is rewritten, exactly like the intro text.  Largest line is 12
# characters, the widest that fits these bubbles.
# --- the zodiac field's values -------------------------------------------
# The profile's zodiac row keeps its names in a 12-entry pointer table at ARM9
# 0x91708 and prints them with the same font as the bubbles, so they are
# relocated the same way (fullwidth, one pointer each).  The ざ that followed the
# name is not a string: it is baked into prof_05's art and is erased there.
# Names stop at 7 letters: the value is drawn from x 56 in a box about 125 px
# wide, and a fullwidth glyph is 16 px, so eight letters already reach the rim.
# The three signs whose Latin name is longer than the box use the shortened
# name (first letters plus a full stop), not a description: AQUAR. / SAGIT. /
# CAPRI.
ZODIAC = [
    (0x91708, 0x91398, "おひつじ", "ARIES"),
    (0x9170C, 0x9133C, "おうし", "TAURUS"),
    (0x91710, 0x91344, "ふたご", "GEMINI"),
    (0x91714, 0x9132C, "かに", "CANCER"),
    (0x91718, 0x912DC, "しし", "LEO"),
    (0x9171C, 0x9136C, "おとめ", "VIRGO"),
    (0x91720, 0x913D4, "てんびん", "LIBRA"),
    (0x91724, 0x9135C, "さそり", "SCORPIO"),
    (0x91728, 0x912E4, "いて", "SAGIT."),
    (0x9172C, 0x91334, "やぎ", "CAPRI."),
    (0x91730, 0x913E0, "みずがめ", "AQUAR."),
    (0x91734, 0x9131C, "うお", "PISCES"),
]

# --- the favourite row's value -------------------------------------------
# The name printed next to the LIKES label is not the picker's art: it is a
# string from a 21-entry pointer table at ARM9 0x91774, in the same order as
# prof_10's cells, drawn with the UI font.  Values are 7 characters at most: the
# row prints them from x 104 and the orange tab ends at x 214, so a longer word
# would run off it ("ACCESSORY" and "CHARACTER" therefore use JEWELRY / CHARA,
# the shorthand this game already uses on its FAV CHARA row).
FAV_VALUES = [
    (0x91774, 0x913F8, "スポ－ツ", "SPORTS"),
    (0x91778, 0x91404, "きょうか", "SUBJECT"),
    (0x9177C, 0x91454, "ファッション", "FASHION"),
    (0x91780, 0x91474, "テレビばんぐみ", "TV SHOW"),
    (0x91784, 0x91428, "おとこの子", "BOYS"),
    (0x91788, 0x91464, "アクセサリ－", "JEWELRY"),
    (0x9178C, 0x9137C, "えいが", "MOVIES"),
    (0x91790, 0x91410, "おんなのこ", "GIRLS"),
    (0x91794, 0x913C8, "ブランド", "BRAND"),
    (0x91798, 0x91364, "マンガ", "MANGA"),
    (0x9179C, 0x9138C, "せんせい", "TEACHER"),
    (0x917A0, 0x91374, "ゲーム", "GAMES"),
    (0x917A4, 0x913EC, "たべもの", "FOOD"),
    (0x917A8, 0x913A4, "タレント", "STAR"),
    (0x917AC, 0x91434, "キャラクタ－", "CHARA"),
    (0x917B0, 0x913B0, "のみもの", "DRINK"),
    (0x917B4, 0x91444, "ア－ティスト", "ARTIST"),
    (0x917B8, 0x913BC, "どうぶつ", "ANIMAL"),
    (0x917BC, 0x912B4, "本", "BOOK"),
    (0x917C0, 0x914AC, "スポ－ツせんしゅ", "ATHLETE"),
    (0x917C4, 0x9141C, "こんちゅう", "INSECT"),
]

# --- text the engine reads out of fixed slots -------------------------------
# Not every label is reached through a pointer.  Two are read straight out of a
# fixed-size field, so they are edited in place instead of relocated:
#
#  * the FAV CHARA row prints the chosen pal's name out of that pal's character
#    record: six records of 0xFC bytes at ARM9 0x90C24, the name being the first
#    field, 0x11 bytes (eight fullwidth glyphs + NUL).  The names are the six
#    pals in roster order.
#  * the SIGN SETTING row prints one of two little strings the code addresses
#    directly (0x91824 off / 0x9182C on), each with eight bytes to itself.
#
# Nothing moves, so every slot must be long enough for the new text; the build
# stops if it is not.  Cappuccino is the one casualty: "CAPPUCCINO" needs 21
# bytes and the field allows eight glyphs, so the record spells it CAPUCINO.
INPLACE_TEXT = [
    (0x91824, 0x08, "オフ", "OFF"),
    (0x9182C, 0x08, "オン", "ON"),
    # the diary / friend lists' "nothing here" line: three copies, all read in
    # place and each with 17 bytes to itself (eight fullwidth glyphs + NUL).
    # "EMPTY." is six glyphs, so it fits without relocating.
    (0x9078A, 0x11, "なにもありません", "EMPTY."),
    (0x94E7E, 0x11, "なにもありません", "EMPTY."),
    (0x950BE, 0x11, "なにもありません", "EMPTY."),
]

# --- the pals' profile cards ------------------------------------------------
# Each pal record (0xFC bytes) is the same field list the player's own card
# uses, so its labels are already English: they are the `prof_05` tabs (CHARM
# POINT, HOBBY, TALENT, the three LIKES rows, SELF INTRO).  Only the values are
# strings, and every one of them lives in a fixed slot inside the record:
#
#     0x00  17  nickname          0x84  17  charm point
#     0x11  17  surname (--)      0x95  17  hobby
#     0x22  17  name (--)         0xA6  17  talent
#     0x40  20  likes 1           0xB7  17  dream (--)
#     0x58  20  likes 2           0xC8  52  self intro (two 12-wide lines)
#     0x70  20  likes 3
#
# A 17-byte slot holds eight fullwidth glyphs and a 20-byte slot nine, which is
# why the English is clipped to that measure (CURLY, WHITE, FUZZ).  The dashes
# in the surname / name / dream slots are the game's "not set" mark and stay.
PAL_TEXTS = [
    (0x90C24, [
        (0x00, 0x11, "シナモン", "CINNAMON"),
        (0x40, 0x14, "シナモンロ－ル", "CINNAROLL"),
        (0x58, 0x14, "エスプレッソ", "ESPRESSO"),
        (0x70, 0x14, "シナモンティ－", "CINNA-TEA"),
        (0x84, 0x11, "クルクルしっぽ", "CURLY"),
        (0x95, 0x11, "そらをとぶこと", "FLYING"),
        (0xA6, 0x11, "テラスでおひるね", "NAP TIME"),
        (0xC8, 0x34, "ぼくシナモン！\nよろしくね！", "Hi! I am\nCinnamon!"),
    ]),
    (0x90D20, [
        (0x00, 0x11, "カプチ－ノ", "CAPUCINO"),
        (0x40, 0x14, "なんでも", "ANYTHING"),
        (0x58, 0x14, "カプチ－ノ", "CAPUCINO"),
        (0x84, 0x11, "しろいおはな", "WHITE"),
        (0x95, 0x11, "ねながらおへんじ", "SLEEPY"),
        (0xA6, 0x11, "おひるね", "NAPS"),
        (0xC8, 0x34, "おひるね\nだいすき！", "I love\nnaps!"),
    ]),
    (0x90E1C, [
        (0x00, 0x11, "モカ", "MOCHA"),
        (0x40, 0x14, "リボン", "RIBBONS"),
        (0x58, 0x14, "インテリアえらび", "INTERIOR"),
        (0x70, 0x14, "モカ", "MOCHA"),
        (0x84, 0x11, "おはなのリボン", "ROSE BOW"),
        (0x95, 0x11, "おしゃれ", "FASHION"),
        (0xA6, 0x11, "おしゃべり", "CHATTING"),
        (0xC8, 0x34, "なかよく\nしましょうね！", "Let us be\nfriends!"),
    ]),
    (0x90F18, [
        (0x00, 0x11, "シフォン", "CHIFFON"),
        (0x40, 0x14, "サ－フィン", "SURFING"),
        (0x58, 0x14, "ソリあそび", "SLEDDING"),
        (0x70, 0x14, "シフォンケ－キ", "CHIFFON"),
        (0x84, 0x11, "ふわふわのおみみ", "FLUFFY"),
        (0x95, 0x11, "いつもげんき", "CHEERY"),
        (0xA6, 0x11, "あそぶこと", "PLAYING"),
        (0xC8, 0x34, "かけっこなら\nまけないよ", "I never\nlose a race!"),
    ]),
    (0x91014, [
        (0x00, 0x11, "エスプレッソ", "ESPRESSO"),
        (0x40, 0x14, "なんでもよむよ", "READING"),
        (0x58, 0x14, "おねえさん", "BIG SIS"),
        (0x70, 0x14, "エスプレッソ", "ESPRESSO"),
        (0x84, 0x11, "モ－ツアルトヘア", "MOZART"),
        (0x95, 0x11, "えいご", "ENGLISH"),
        (0xA6, 0x11, "ドライブ", "DRIVING"),
        (0xC8, 0x34, "ともだちに\nなってね", "Be my\nfriend!"),
    ]),
    (0x91110, [
        (0x00, 0x11, "みるく", "MILK"),
        (0x40, 0x14, "ホットミルク", "HOT MILK"),
        (0x58, 0x14, "シナモン", "CINNAMON"),
        (0x70, 0x14, "シナモンロ－ル", "CINNAROLL"),
        (0x84, 0x11, "おでこのうぶげ", "FUZZ"),
        (0x95, 0x11, "ミルクいっきのみ", "CHUGGING"),
        (0xA6, 0x11, "おてつだい", "HELPING"),
        (0xC8, 0x34, "ばぶぶ－！\nばぶばぶ！", "Goo goo ga!\nGoo goo!"),
    ]),
]

# (pointer word, string, japanese, english)
BUBBLES = [
    # Tools menu
    (0x93AE4, 0x93B40, "お友だちの\nスタイルブックと\nつうしんしてみよう！",
     "Connect with\nyour friends\nStyle Books!"),
    # profile exchange: what it does, then who does what
    (0x93A48, 0x93B10, "自分とお友だちの\nプロフィールを\nこうかんするよ",
     "You and your\nfriend swap\nprofiles!"),
    (0x93A4C, 0x93B74, "まず、こうかんする\nお友だちとあなたで\nプロフィールを",
     "First, pick\na friend to\nswap with!"),
    (0x93A50, 0x93AB8, "「あげる人」と\n「もらう人」に\nわかれてね",
     "One of you\ngives, one\nreceives!"),
    (0x93AF4, 0x93C6C,
     "プロフィールこうかんする\nお友だちに「もらう人」\nになってもらってね",
     "Have your\nfriend tap\nTake!"),
    (0x93AF8, 0x93CB0,
     "プロフィールこうかんする\nお友だちに「あげる人」\nになってもらってね",
     "Have your\nfriend tap\nGive!"),
    # diary sharing
    (0x93AFC, 0x93BAC, "あたらしいお友だちを\nフレンドリストで\nかくにんしてみてね",
     "Check new\nfriends in\nthe list!"),
    (0x93B00, 0x93BE8,
     "「つうしん」きのうを\nつかって、にっきを\nお友だちにみてもらうよ",
     "Share your\ndiary with\nfriends!"),
    (0x93AEC, 0x93C28,
     "フレンドリストに空きが\nなくて、お友だちを\nとうろくできませ－ん！",
     "No room in\nyour friend\nlist, sorry!"),
    (0x93AF0, 0x93A54, "DSワイヤレス通信を\nONにします",
     "Turning on\nDS wireless"),
    (0x93B08, 0x93A74, "DSワイヤレス通信が\nできません。",
     "DS wireless\nnot working"),
    (0x93B04, 0x93A94, "本体をとじても\nだいじょうぶだよ〜",
     "Time to shut\nthe lid now!"),
    # wireless prompt / giver-or-receiver / delete data
    (0x4BB40, 0x93CF4, "DSワイヤレスつうしん\nをONにしますか？",
     "Turn on DS\nwireless?"),
    # the yellow speech bubble on the exchange screen keeps full caps
    (0x4AB94, 0x93D4C, "あなたは　あげる人？\nそれとも　もらう人？",
     "GIVING OR\nGETTING?"),
    (0x4AB8C, 0x93D78, "お友だちの\nデ－タをけしていい？",
     "Delete your\nfriend data?"),
    # friend search (the status bubbles on the same screen)
    (0x5B71C, 0x94F40, "にっきをこうかいしてる\nお友だちをさがしまーす",
     "Looking for\nyour friends"),
    (0x5B728, 0x94F00, "つうしんしていまーす",
     "Connecting"),
    (0x5B724, 0x94F18, "DSワイヤレスつうしん\nをONにしますか？",
     "Turn on DS\nwireless?"),
    (0x5B778, 0x94E5C, "にっきをまっていまーす",
     "Waiting for\ndiaries"),
    (0x5B73C, 0x94EE8, "にっきをまっていまーす",
     "Waiting for\ndiaries"),
    (0x5B76C, 0x94E90, "にっきがこうかいされてないよー",
     "Diary not\nshared!"),
    (0x5B7C8, 0x94E40, "コメントを\nおくっていまーす",
     "Sending your\ncomments..."),
    # help screen's guide bubble (same converter, same table)
    (0x94884, 0x948A0, "気になるこうもくを\nタッチしてね！",
     "Pick a topic\nto read on!"),

    # ---- ALARM section ---------------------------------------------------
    (0x941E0, 0x94268, "アラームが\nセットされています",
     "Alarm is\nall set!"),
    (0x941DC, 0x94288, "アラームじかんが\nすぎましたよー",
     "The alarm\nwent off!"),
    (0x51B50, 0x942A8, "タッチすると\nアラームが止まります",
     "Touch to\nstop alarm"),
    (0x51B44, 0x942CC, "これでアラームを\nセットするよ！",
     "That sets\nthe alarm!"),
    (0x511BC, 0x942EC, "おしらせ音を\nえらんでね",
     "Pick an\nalarm sound!"),
    (0x51194, 0x94304, "アラームのじかんを\nセットしてね",
     "Set alarm\ntime, okay?"),

    # ---- FRIENDS section -------------------------------------------------
    # menu bubble (0x8FE70) and the profile screen's two guide bubbles
    (0x8FE44, 0x8FE70,
     "自分のプロフィ－ルと\n友だちのプロフィ－ルを\n見ることができるよ！",
     "See your own\nand friend\nprofiles!"),
    # member card guide: メンバーズカードに タッチするとくわしい
    # プロフィールが見れるよ
    (0x918A8, 0x918C4,
     "メンバーズカードに\nタッチするとくわしい\nプロフィールが見れるよ",
     "Touch MEMBER\nCARD to see\nthe profile"),
    (0x90BC4, 0x90BF8, "友だちの\nプロフィールを\nみることができるよ",
     "You can see\nyour friend\nprofiles!"),
    (0x917C8, 0x916E0, "プロフィールを\nかえることもできるよ！",
     "You can also\nchange it!"),
    # profile edit: one prompt per field, from the table at 0x917C8
    (0x917CC, 0x91614, "友だちの\nプロフィールだよ！",
     "Here is your\nfriend info!"),
    (0x917D0, 0x916B8, "友だちの\nプロフィールを\n入力してね！",
     "Enter your\nfriend info\nright here!"),
    (0x917D4, 0x915A4, "ニックネームを\n教えてね！",
     "What is your\nnickname?"),
    (0x917D8, 0x9158C, "にがおえを\nえらんでね！",
     "Pick a face\nyou like!"),
    (0x917DC, 0x914C0, "名字を教えてね！", "Surname?"),
    (0x917E0, 0x914D4, "名前を教えてね！", "First name?"),
    (0x917E4, 0x915C0, "たんじょう日を\n教えてね！",
     "When is your\nbirthday?"),
    (0x917E8, 0x915DC, "けつえきがたを\n教えてね！",
     "What is your\nblood type?"),
    (0x917EC, 0x915F8, "しんちょうは\nいくつかな？",
     "What is your\nheight?"),
    (0x917F0, 0x91630, "チャームポイントは\n何かな？",
     "What is your\ncharm point?"),
    (0x917F4, 0x91484, "とくぎを教えて？", "Your talent?"),
    (0x917F8, 0x91498, "しゅみを教えて？", "Your hobby?"),
    (0x917FC, 0x91544, "スキなことって\nなぁに？",
     "What do you\nlike?"),
    (0x91800, 0x9155C, "スキなことって\nなぁに？",
     "What do you\nlike?"),
    (0x91804, 0x91574, "スキなことって\nなぁに？",
     "What do you\nlike?"),
    (0x91808, 0x914FC, "それの\n何がスキなの？",
     "What part do\nyou like?"),
    (0x9180C, 0x91514, "それの\n何がスキなの？",
     "What part do\nyou like?"),
    (0x91810, 0x9152C, "それの\n何がスキなの？",
     "What part do\nyou like?"),
    (0x91814, 0x9164C, "しょうらいの夢を\n教えてほしいな？",
     "What is your\ndream?"),
    (0x91818, 0x91694, "じこしょうかいを\n聞かせてほしいな！",
     "Introduce\nyourself!"),
    (0x9181C, 0x91738,
     "ぼくらのだれが\n一番スキかなぁ？\nがめんをタッチしてね！",
     "Who do you\nlike best?\nTap a pal!"),
    (0x91820, 0x91670, "サインロックの\nせっていをします！",
     "Sign lock\nsettings!"),
    # sign-lock sub-menu dialogs (its own table at 0x93560); 0x934B8 repeats
    # the "no signature" question that 0x93490 also holds
    (0x93560, 0x93448, "サインロックの\nせっていをします！",
     "Sign lock\nsettings!"),
    (0x93564, 0x93428, "サインロックを\nオフにしますか？",
     "Turn off\nthe lock?"),
    (0x93568, 0x93490, "サインがありません\nとうろくしますか？",
     "No sign\nyet. Add?"),
    (0x9356C, 0x933E8, "サインロックを\nオフにしました！",
     "Sign lock\nis off!"),
    (0x93574, 0x93508, "サインをいれて\nけっていをタッチ\nしてね！",
     "Sign,\nthen tap\nOK!"),
    (0x93584, 0x933C8, "サインはとうろく\nされました！",
     "Signature\nis saved!"),
    (0x9358C, 0x93408, "サインロックを\nオンにしますか？",
     "Turn on\nthe lock?"),
    (0x93590, 0x93534, "サインロックをオフに\nします\u3000いいですか？",
     "Sign lock\noff, okay?"),
    (0x93594, 0x934B8, "サインがありません\nとうろくしますか？",
     "No sign\nyet. Add?"),
    # the signature tutorial: its own ten-entry table at 0x933A0.  These
    # bubbles are roomy (the Japanese runs to twelve cells on one line), and
    # the two vertical buttons they talk about are AGAIN and OK.
    # the sign pad's own feedback and correction prompts: their pointers sit in
    # the same table area, and the strings are inline in it rather than pooled
    (0x93340, 0x93350, "せいかい！",
     "Correct!"),
    (0x93370, 0x93380, "あと１回だよ！",
     "1 more!"),
    (0x9336C, 0x93390, "あと２回だよ！",
     "2 more!"),
    (0x93368, 0x935B8, "サインを書いたら\n「けってい」を\nタッチしてね",
     "Once you\nwrite it,\ntap OK!"),
    (0x93818, 0x93834, "せいかい！",
     "Correct!"),
    (0x9386C, 0x9384C, "サインがちがいます",
     "Wrong sign."),
    (0x93860, 0x93890, "サインを入力して\nロックを\nかいじょしてください！",
     "Enter your\nsign to\nunlock it!"),
    (0x1B6C0, 0x8F510, "サインがちがいます",
     "Wrong sign."),
    (0x949EC, 0x949C4, "せいかいです！",
     "Correct!"),
    (0x949F0, 0x949D4, "ふせいかいです。",
     "Try again."),
    (0x933A0, 0x9346C, "では、サインを\nとうろくしましょう！",
     "Now, let us\nsign you up!"),
    (0x933A4, 0x93684, "下がめんのワクの中に\nあらかじめサインが\n書いてあるので",
     "The box\nbelow has\na sign."),
    (0x933A8, 0x9376C, "まず「もういっかい」に\nタッチしてから自分の\nサインを書いちゃおう",
     "First tap\nAGAIN, then\nwrite it!"),
    (0x933AC, 0x936BC, "やりなおしたい時には\n「もういっかい」を\nタッチしてね！",
     "To start\nover, tap\nAGAIN!"),
    (0x933B0, 0x93650, "サインがきまったら\n「けってい」を\nタッチしよう！",
     "Happy\nwith it?\nTap OK!"),
    (0x933B4, 0x935E8, "これからとうろくした\nサインの\nれんしゅうをするよ",
     "Time to\npractice\nyour sign!"),
    (0x933B8, 0x9361C, "下がめんのワクの\n中に今きめた\nサインを書いてね！",
     "Draw the\nsign you\njust made!"),
    (0x933BC, 0x936F4, "３回れんぞくで\nせいこうしたらサインが\nとうろくされるよ！",
     "Three in\na row and\nit is saved!"),
    (0x933C0, 0x93730, "サインへんこうする時は\n右下のもどるボタンを\nタッチしてね",
     "To change\nit, tap\nBACK."),
    (0x933C4, 0x934E0, "ではサインのれんしゅうを\nはじめてみよう",
     "Let us\npractice!"),
    # NOT done yet: the zodiac names (table 0x91708) and the baked ざ / がた
    # suffixes of those two rows.  The suffixes sit in the screen's second
    # palette bank, inside the same cells the game writes the value into, so
    # they need a per-cell tile copy rather than a repaint - see README.
    # friend list full
    (0x23C0C, 0x8FEC4,
     "フレンドリストが\nいっぱいです。先に\nさくじょしてください",
     "Friend list\nis full, so\ndelete some!"),

    # ---- CONNECT / tools / save-data section -----------------------------
    # tool picker (the three buttons beside it are apr_01 art)
    (0x8FC4C, 0x8FC78, "つかいたいツールを\nえらんでね！",
     "Pick a tool\nto use!"),
    # save-data menu
    (0x53CB8, 0x943E8, "セーブデータを\nどうしますか？",
     "Save data:\nwhat to do?"),
    (0x53CD4, 0x94504,
     "「はい」をえらぶと\n今までのデータが全て\nなくなっちゃうよ",
     "Tap Yes and\nyour data is\nall gone!"),
    (0x53CD8, 0x94540, "それでもクリア\nしていいですか？",
     "Clear it\nanyway?"),
    # friend list with no friends (the TOUCH HERE art below it is already English)
    (0x919C0, 0x919C4, "友だちが\nとうろくされて\nいないよ！",
     "No friends\nregistered\nyet!"),
    # diary deletion list
    # the bubble is a fixed balloon and does not wrap our lines, so the word
    # is split into short lines that sit inside it (the old kana were 5 wide)
    (0x73320, 0x950EC, "どのにっきを\nけしますか？",
     "Which\ndiary?"),
    # the diary-erase screen has a second copy of the same bubble
    (0x72194, 0x95108, "どのにっきを\nけしますか？",
     "Which\ndiary?"),
    # the pocket-money tutorial (four screens; the SET one has two copies)
    (0x206EC, 0x8FB40, "はじめて\nおこづかいちょうを\nつかうのね",
     "First time\nwith your\nmoney book!"),
    (0x206F0, 0x8FB68,
     "まずさいしょにあなたの\nげんざいのてもちの\n金額をおしえてね",
     "First tell\nme how much\nyou have!"),
    (0x206F4, 0x8FBA4,
     "金額がわからない\nときは０円のままで\nいいわよ",
     "No idea?\nLeave it at\n0 yen then!"),
    (0x1DD74, 0x8FA04,
     "金額をあわせて\nＳＥＴボタンを\nタッチしてね",
     "Set the sum\nthen tap the\nSET button!"),
    (0x206F8, 0x8FBD4,
     "金額をあわせて\nＳＥＴボタンを\nタッチしてね",
     "Set the sum\nthen tap the\nSET button!"),
    # the money book's entry table and calendar guides
    (0x1DD2C, 0x8F958,
     "まず「かもく」をきめて\n「うちわけ」「きんがく」のじゅんで入力してね",
     "Type first,\nthen note,\nthen amount!"),
    (0x1E598, 0x8FA30,
     "見たい日をタッチすると\nその日の内容を\n見ることができるのよ",
     "Tap a day,\nthen look at\nthat day!"),
    (0x1DD30, 0x8F99C,
     "お金をつかった\nりゆうを\nえらびましょう",
     "What did you\nspend it on?\nPick one!"),
    (0x1DD38, 0x8F9C4,
     "「うちわけ」の\n内容を８文字以内で\nきめてね",
     "Name it in\n8 letters\nor less!"),
    # the month number is printed before this string, so it opens on a space
    (0x1E5A4, 0x8FA6C,
     "月の\nおこづかいは\nこんな感じでした",
     " month:\nsee all your\nsavings!"),

    # ---- DIARY section ---------------------------------------------------
    # the corner's own guide, its one-a-day rule, the title prompt and the
    # page prompts; the balloons are the same 12-cell ones as elsewhere
    (0x8FF40, 0x8FF4C, "にっきの\nコーナーだよ！",
     "Your diary\ncorner!"),
    (0x8FF44, 0x8FF64, "にっきは１日に\n１回しかかけませんよ",
     "One entry\na day!"),
    (0x901E8, 0x900B8, "１ページ目をかこう！",
     "Write page\n1!"),
    (0x901F0, 0x900D0, "２ページ目をかこう！",
     "Write page\n2!"),
    (0x901E4, 0x900E8, "にっきのタイトルは\nこれでいい？",
     "Is the title\nokay?"),
    (0x901E0, 0x901B0, "にっきのタイトルを\n８文字以内で\nきめましょう",
     "Pick a title\n8 letters\nor less!"),
    (0x90200, 0x90108, "つかいたい\nアイテムを\nタッチしてね！",
     "Tap the item\nyou want\nto use!"),
    (0x90218, 0x90130, "つかいたい\nアイテムを\nタッチしてね！",
     "Tap the item\nyou want\nto use!"),
    (0x90208, 0x90158, "シールを\nはりたいばしょを\nタッチしてね！",
     "Tap where\nyou want the\nsticker!"),
    (0x90220, 0x90184, "シールを\nはりたいばしょを\nタッチしてね！",
     "Tap where\nyou want the\nsticker!"),
    (0x2F278, 0x90690, "シールを\nはりたいばしょを\nタッチしてね！",
     "Tap where\nyou want the\nsticker!"),
    # page / item confirmations
    (0x27920, 0x9024C, "１ページ目は\nこれでいいかな？",
     "Page 1\nokay?"),
    (0x27928, 0x9026C, "２ページ目は\nこれでいいかな？",
     "Page 2\nokay?"),
    (0x2792C, 0x9028C, "このにっきを友だち\nにも見てもらう？",
     "Share with\nfriends?"),
    (0x27930, 0x902B0, "このにっきで\nかえたいところは？",
     "What will\nyou change?"),
    (0x27944, 0x902FC, "このアイテムを\nつかいますか？",
     "Use this\nitem?"),
    (0x27CB8, 0x902FC, "このアイテムを\nつかいますか？",
     "Use this\nitem?"),
    (0x27980, 0x90340, "シールは\nこのいちでいいかな？",
     "Sticker\nhere?"),
    (0x27984, 0x90360, "このデザインに\nしてもいいかな？",
     "Use this\ndesign?"),
    (0x27988, 0x903C8, "文字の色を\nかえてもいいかな？",
     "Change the\ntext color?"),
    (0x27998, 0x903F8, "シールは\nこのいちでいいかな？",
     "Sticker\nhere?"),
    (0x2799C, 0x90418, "このリーフを\nつかってもいいかな？",
     "Use this\nleaf?"),
    (0x279A0, 0x90484, "文字の色を\nかえてもいいかな？",
     "Change the\ntext color?"),
    (0x2FDA0, 0x905F4, "このリーフを\nつかってもいいかな？",
     "Use this\nleaf?"),
    (0x2F2F4, 0x90618, "文字の色を\nかえてもいいかな？",
     "Change the\ntext color?"),
    (0x29ABC, 0x907D0, "どのにっきを\n見ましょうか",
     "Which\none?"),
    # the comment count is substituted into the %s, so the string keeps the
    # ASCII placeholder the engine's formatter looks for (\x01 in encode)
    (0x2DF70, 0x90764, "コメントが%s件\nありますよ〜",
     "\x01 comments\nfor you!"),
    # the same bubble again, from the count formatter the diary screen uses
    (0x4EDD4, 0x940E0, "コメント%dコ\nあります\n",
     "\x02 comments\nfor you!"),
    # the main-menu bubble stacks every status message into one buffer; the
    # Japanese original ended with a newline, which is what separates this
    # message from whatever is printed after it.
    (0x4EDD0, 0x940C4, "スケジュ－ル%dコ\nあります\n",
     "\x02 event\n"),
    # the erase pair: the "done" bubble is the small oval, the question one
    # is the wide balloon, so their lines are 7 and 9 cells
    (0x7376C, 0x9507C, "にっきを\nけしました",
     "Diary\nerased!"),
    (0x73760, 0x95090, "このにっきをけしても\nいいですか？",
     "Erase the\ndiary?"),
    # the page designs' sample page: the same sentence is drawn on each ruled
    # line of the preview, and the blank lines are what skip a rule
    (0x2798C, 0x90380,
     "テスト文字です。\n\nテスト文字です。\n\nテスト文字です。\n\nテスト文字です。",
     "Sample text.\n\nSample text.\n\nSample text.\n\nSample text."),
    (0x279A4, 0x9043C,
     "テスト文字です。\n\nテスト文字です。\n\nテスト文字です。\n\nテスト文字です。",
     "Sample text.\n\nSample text.\n\nSample text.\n\nSample text."),
    (0x2F2F0, 0x90638,
     "テスト文字です。\n\nテスト文字です。\n\nテスト文字です。",
     "Sample text.\n\nSample text.\n\nSample text."),
    # Main menu (portal) status quotes: the five strings the message bubble can
    # show, picked from the pointer table at 0x4EDC8.  The date, plan count and
    # comment count entries are handled above; these are the other two.
    (0x4EDCC, 0x940B8, "%sだよ！", " is here!"),
    (0x4EDD8, 0x940F8, "%sさん\nのバースディです\n",
     "Happy bday\n\x01!\n"),
    # SHOP section bubbles.  The shop prints the item name into the two %s
    # slots, so those keep the \x01 placeholder on their own line.
    (0x93118, 0x9314C,
     "アイテムショップに\nようこそ！役にたつ\nアイテムを手に入れてね",
     "Welcome to\nthe shop!\nCome on in!"),
    (0x22EB4, 0x8FD78, "見たいアイテムを\nえらんで\nタッチしてね！",
     "Pick the\nitem you\nwant!"),
    (0x457E4, 0x93204, "このアイテムを\nゲットしますか？",
     "Get this\nitem?"),
    (0x22EB8, 0x8FDA4, "%sを\nゲットしました！",
     "\x01\nis yours!"),
    (0x22EC0, 0x8FDF4, "これいじょう\nゲットできません！",
     "You already\nhave that\nitem!"),
    (0x22EBC, 0x8FDBC,
     "スマイルポイントが\n足りなくてゲット\nできませんでした",
     "Not enough\npoints for\nthis one!"),
    # gift bag: the two halves print on either side of the item name, so they
    # only read as one sentence once the name drops into the gap
    (0x46130, 0x93274, "ふくぶくろの中には\n",
     "Your gift\nbag held:\n"),
    (0x4613C, 0x9328C, "が入っていました！",
     "!"),
    (0x932A0, 0x932C4,
     "だれにごちそう\nしてくれるのかな？ハートをタッチしてね",
     "Who is it\nfor? Tap a\nheart!"),
    (0x9333C, 0x9335C, "まちがい！", "Wrong!"),
    (0x44DD4, 0x9319C, "%sさんの\nスマイルポイントは\n%sSP です",
     "\x01\nSmile pts:\n\x01SP"),
    # SCHEDULE section.  The header line above each bubble is printed by the
    # game as the month / date number, so the bubble's own first line only has
    # to carry the possessive.
    (0x156AC, 0x8F284,
     "スケジュールを\nへんこうするには\nこうもくをタッチしてね",
     "Tap an item\nto change a\nschedule!"),
    (0x156A4, 0x8F2C4, "月の\nスケジュールですよ",
     "\nThis month\nschedule!"),
    (0x1569C, 0x8F2E4, "スケジュールを見たい日を\nえらんでね",
     "Tap a day\nand see!"),
    (0x15690, 0x8F318, "日の\nスケジュールですよ",
      "\nToday\nschedule!"),
    (0x156D8, 0x8F334, "おわりのじこくを\nきめてください",
     "Set end\ntime!"),
    (0x156CC, 0x8F354, "はじまりのじこくを\nきめてください",
     "Set start\ntime!"),
    # the day view's empty rows and the blank title slot
    (0xF7A4, 0x8F134, "よていはありません", "No plans!"),
    (0xF7A8, 0x8F148, "にっきはありません", "No diary."),
    (0xF2B4, 0x8F104, "むだい", "none"),
    (0xF788, 0x8F114, "むだい", "none"),
]

# --- the item shop / item menu records --------------------------------------
# ARM9 0x7662C holds 69 records of 0x18 bytes: icon name, short name, two-line
# display name, description, zero and a packed price.  The item menu and the
# shop print the short name in their list and the display name plus the
# description on the detail page, all with the bubble font, so every one of
# those strings is relocated and its field rewritten.  Widths come from the
# screens: the list row fits 15 fullwidth cells, the detail name 9 per line and
# the description column 8 per line (the Japanese lines are 7 at most).
ITEM_TABLE = 0x7662C
ITEM_STRIDE = 0x18
ITEMS = [
    # (icon, list name, detail name, description)
    # list names stop at 13 cells (the row is 190 px at ~14 px a cell), the
    # detail name at 8 per line, the description wraps at 7 characters per
    # line, so no description line may be longer than that.
    ("pencil01", "BLACK PEN", "BLACK", "Diary\ntext in\nblack."),
    ("pencil02", "RED PEN", "RED", "Diary\ntext in\nred."),
    ("pencil03", "YELLOW PEN", "YELLOW", "Diary\ntext in\nyellow."),
    ("pencil04", "GREEN PEN", "GREEN", "Diary\ntext in\ngreen."),
    ("pencil05", "SKY PEN", "SKY", "Diary\ntext in\ncyan."),
    ("pencil06", "BLUE PEN", "BLUE", "Diary\ntext in\nblue."),
    ("pencil07", "BROWN PEN", "BROWN", "Diary\ntext in\nbrown."),
    ("pencil08", "PLUM PEN", "PURPLE", "Diary\ntext in\npurple."),
    ("seal01", "CINNAMON SEAL", "SEAL", "Cinna\nseal."),
    ("seal02", "CAPPU SEAL", "SEAL", "Cappu\nseal."),
    ("seal03", "MOCHA SEAL", "SEAL", "Mocha\nseal."),
    ("seal04", "ESPRE SEAL", "SEAL", "Espre\nseal."),
    ("seal05", "CHIFFON SEAL", "SEAL", "Chiffon\nseal."),
    ("seal06", "MILK SEAL", "SEAL", "Milk\nseal."),
    ("seal07", "CUP SEAL 1", "CUP", "Cinna\nin a\ncup."),
    ("seal08", "CUP SEAL 2", "CUP", "Cappu\nin a\ncup."),
    ("seal09", "CUP SEAL 3", "CUP", "Mocha\nin a\ncup."),
    ("seal10", "CUP SEAL 4", "CUP", "Espre\nin a\ncup."),
    ("seal11", "CUP SEAL 5", "CUP", "Chiffon\nin a\ncup."),
    ("seal12", "CUP SEAL 6", "CUP", "Milk\nin a\ncup."),
    ("seal13", "BIRD SEAL", "SEAL", "A tiny\nbird."),
    ("seal14", "FLUFFY SEAL", "SEAL", "Cinna\nflying\nhigh."),
    ("seal15", "MUNCH SEAL", "SEAL", "Cinna\neating\nsnacks."),
    ("seal16", "NAP SEAL", "SEAL", "Sleepy\nCinna."),
    ("seal17", "MUSIC SEAL", "SEAL", "Cinna\nloves\nmusic."),
    ("seal18", "UNICORN 1", "SEAL", "Unicorn\nand\nCinna."),
    ("seal19", "UNICORN 2", "SEAL", "Unicorn\nCinna\nand\nMocha."),
    ("seal20", "BEST 1", "SEAL", "Espre\nand\nMilk."),
    ("seal21", "UNICORN 3", "SEAL", "Unicorn\nand\nChiffon"),
    ("seal22", "BEST 2", "SEAL", "Cinna\nand\nMocha."),
    ("seal23", "BEST 3", "SEAL", "Cinna\nand\nMilk."),
    ("seal24", "ANGEL SEAL", "SEAL", "Cinna\nas an\nangel."),
    ("binsen01", "LEAF 01", "LEAF\nNO.01", "A plain\ndiary\npage."),
    ("binsen02", "LEAF 02", "LEAF\nNO.02", "Themed\nwith\nCinna!"),
    ("binsen03", "LEAF 03", "LEAF\nNO.03", "Cinna\npage in\ncyan."),
    ("binsen04", "LEAF 04", "LEAF\nNO.04", "Cinna\npage in\npink."),
    ("binsen05", "LEAF 05", "LEAF\nNO.05", "Blue\nand\nwhite."),
    ("binsen06", "LEAF 06", "LEAF\nNO.06", "Coffee\ncolored\npage."),
    ("binsen07", "LEAF 07", "LEAF\nNO.07", "Summer\npage."),
    ("binsen08", "LEAF 08", "LEAF\nNO.08", "Autumn\npage."),
    ("binsen09", "LEAF 09", "LEAF\nNO.09", "A cute\npastel\npage."),
    ("binsen10", "LEAF 10", "LEAF\nNO.10", "Stylish\n3 color\npage."),
    ("binsen11", "LEAF 11", "LEAF\nNO.11", "A cute\nsky and\nclouds."),
    ("binsen12", "LEAF 12", "LEAF\nNO.12", "A night\nsky."),
    ("drinks01", "CAFE LATTE", "CAFE\nLATTE", "Espre\nand hot\nmilk."),
    ("drinks02", "ESPRESSO", "ESPRESSO", "Strong,\nbitter\ncoffee."),
    ("drinks03", "CAPUCINO", "CAPUCINO", "Cappu\nand\nspice."),
    ("drinks04", "MOCHA", "MOCHA", "Coffee\nwith a\nsweet\nsmell."),
    ("drinks05", "HOT MILK", "HOT MILK", "Warm\nmilk.\nCozy."),
    ("drinks06", "MINT TEA", "CINNAMON\nTEA", "Tea\nwith a\nmint\nscent."),
    ("drinks07", "COCOA", "COCOA", "Warm\nchoco\ndrink."),
    ("drinks08", "ICE MOCHA", "ICED\nMOCHA", "Cold\nmocha\ncoffee."),
    ("foods01", "MILK ROLL", "CINNAMON\nROLL", "Sweet\nroll of\nmilk."),
    ("foods02", "SOFT CAKE", "CHIFFON\nCAKE", "Soft,\nfluffy\ncake."),
    ("foods03", "MUFFIN", "CHOCO\nMUFFIN", "Baked\nchoco\nmuffin."),
    ("foods04", "CHOCO CAKE", "GATEAU\nCHOCO", "Rich\nchoco\ncake."),
    ("foods05", "PUDDING", "CUSTARD", "Sweet\ncustard\npud."),
    ("foods06", "PETIT CAKE", "PETIT\nCAKE", "Tiny\ncake\nsnack."),
    ("foods07", "SUNDAE", "SUNDAE", "Ice\ncream\nand\ncream."),
    ("foods08", "DONUT", "DONUT", "the fav\nsweet\neveryone\nloves!"),
    ("foods09", "LUCKY COOKIE", "LUCKY\nCOOKIE", "A lucky\ncookie."),
    ("fuku", "GIFT BAG", "GIFT BAG", "Full of\ntreats."),
    ("fuku", "GIFT BAG", "GIFT BAG", "First\nsale\nbag."),
    ("fuku", "GIFT BAG", "GIFT BAG", "Love\nDay\nbag."),
    ("fuku", "GIFT BAG", "GIFT BAG", "White\nDay\nbag."),
    ("fuku", "GIFT BAG", "GIFT BAG", "School\nbag."),
    ("fuku", "GIFT BAG", "GIFT BAG", "Summer\nbag."),
    ("fuku", "GIFT BAG", "GIFT BAG", "Autumn\nbag."),
    ("fuku", "GIFT BAG", "GIFT BAG", "Holiday\nbag."),
]

# The money book's date lines are format strings the code reads in place; they
# stay ASCII so the %d conversions keep working.  Each slot is the Japanese
# string plus its NUL, so the English has to be no longer than that.
MONEY_DATES = [(0x8FB14, "%d年%d月%d日(%s)", "%d/%d/%d (%s)"),
               (0x8FAD8, "%d年%d月", "%d/%d")]
# the schedule header and day view print the same date through their own copies
SCHED_DATES = [(0x8F15C, "%4d年%2d月%2d日(%s)", "%d/%d/%d (%s)"),
               (0x8F250, "%4d年%2d月%2d日(%s)", "%d/%d/%d (%s)")]
# The two schedule bubbles get their "12" / "12月4" put in front by the game
# itself: a %2d format for the number and a lone 月 between them.  Both are
# replaced with a literal that prints nothing (a format with no conversion),
# so the bubble only shows the sentence, and the 月 becomes a plain slash so
# the day header stays readable if the numbers are ever kept.
SCHED_NUMS = [(0x8F330, "月", "/")]
# the first row of the day's table, a plain label read in place
MONEY_LABELS = [(0x8FC14, "さいしょのおかね", "START MONEY")]

DATE_ARM9 = 0x9409C
DATE_JP = "きょうは%2d月%2d日（%s）"
DATE_EN = "Today is %d/%d (%s)"
WEEKDAY_ARM9 = [(0x8EF70, "Mon"), (0x8EF74, "Tue"), (0x8EF7C, "Wed"),
                (0x8EF78, "Thu"), (0x8EF6C, "Fri"), (0x8EF80, "Sat"),
                (0x8EF84, "Sun")]

# --- menu and home-screen pills (sprite art, not strings) -------------------
# tmicon01 holds the six main-menu entries, three palette states each; portal_i
# holds the home screen's two buttons (the smaller copies 6/7 are the same art).
# Each pill has its own fill and kana colour, so both are read from the cell and
# the new text reuses the kana's own palette index - that keeps the runtime
# palette swap looking exactly like the original label.
# (set, cell, text, rect, fill index, label index).  The indices were read off
# each pill's pixel map: the fill is the colour inside the border, the label is
# the index the kana strokes use.
PILLS = []
for _cells, _word, _bg, _tx in (((0, 1, 2), "FRIENDS", 15, 1),
                                ((3, 4, 5), "DIARY", 13, 1),
                                ((6, 7, 8), "TOOLS", 10, 1),
                                ((9, 10, 11), "SHOP", 11, 1),
                                ((12, 13, 14), "SCHEDULE", 14, 3),
                                ((15, 16, 17), "CONNECT", 7, 1)):
    for _c in _cells:
        PILLS.append(("tmicon01", _c, _word, (8, 29, 80, 43), _bg, _tx))

# portal_i buttons are rounded pills with a 3-layer border, so a rectangular
# repaint either leaves kana at the edges or spills over the corners.  Instead
# the interior is flood-filled from the centre up to the border ring, which
# follows the curve exactly.  (cell, text, fill index, label index, ring index)
PORTAL_PILLS = [(1, "SEARCH", 10, 3, 7), (6, "SEARCH", 10, 3, 7),
                (2, "MENU", 11, 3, 8), (7, "MENU", 11, 3, 8)]

# --- labels baked into a background screen --------------------------------
# The *greyed* CLEAR / LETTERS buttons are not sprites: when a button can be
# used the game draws the nyu_02 sprite over it, so only the disabled state was
# left as kana.  They are two 48x24 cells in pennyu04's BG tilemap.
BGS = [
    ("pennyu04", (128, 128, 48, 24), dict(rect=(8, 4, 40, 20),
                                          lines=["CLEAR"],
                                          font="5x7", scale=1, gap=1)),
    ("pennyu04", (208, 128, 48, 24), dict(rect=(8, 4, 40, 20),
                                          lines=["LETTERS"],
                                          font="3x7", scale=1, gap=1)),
    # Face-select screen: the かおせんたく header lives in prof_06's own map,
    # but most of the bar is drawn by repeating one tile, so painting across it
    # stamped the word everywhere.  Only x 128-215 (tiles 16-26 of rows 1-2) is
    # unique to the text, and the whole label fits there in the narrow 3x7 font.
    ("prof_06", (128, 8, 88, 16),
     dict(rect=(0, 0, 88, 16), lines=["SELECT FACE"], font="3x7",
          scale=2, gap=1, bg_i=7, text_i=15, outline=False)),
    # Birthday picker: 年 / 月 / 日 in the label boxes of each field.  The box
    # fill is index 10 and the kana index 2; the windows are the fill area
    # inside the 3px border.  Only 27px wide, so the 3x7 font is used.
    ("prof_07", (147, 32, 27, 32),
     dict(rect=(0, 0, 27, 32), lines=["YEAR"], font="3x7",
          scale=1, gap=1, bg_i=10, text_i=2, outline=False)),
    # the month box's left column is a tile the box repeats three times, so the
    # kana is erased through it but the label is drawn clear of it
    ("prof_07", (75, 120, 27, 32),
     dict(rect=(0, 0, 27, 32), lines=[], bg_i=10, text_i=2)),
    ("prof_07", (80, 120, 22, 32),
     dict(rect=(0, 0, 22, 32), lines=["MONTH"], font="3x7",
          scale=1, gap=1, bg_i=10, text_i=2, outline=False)),
    ("prof_07", (178, 120, 28, 32),
     dict(rect=(0, 0, 28, 32), lines=["DAY"], font="3x7",
          scale=1, gap=1, bg_i=10, text_i=2, outline=False)),
]

# Tilemap cells that repeat a tile used by another row: a label drawn across
# them would appear twice, so each gets its own copy of the tile first.
UNSHARE = {
    "prof_07": [(12, 16)],
}

# Screens whose art is edited as a picture instead of with a font: the PNG in
# `images_to_translate/<set>.png` (the screen at 2x) is written back, and any
# cell whose pixels change is split off a tile it shares first.  Export, paint
# and check it with `python tools/bg_image.py export|check <set>`.
# prof_01 is the member card: title banner, field labels and the year / month /
# day units are all baked into its tiles.  memory01/02/03 and diary10_2 are the
# CONNECT section's screens; their translated PNGs live in
# images_to_translate/connect/ (see work/make_connect_pngs.py).
BG_IMAGES = ["prof_01", "memory01", "memory02", "memory03", "diary10_2",
             "pocket_02", "pocket_03", "pocket_04", "pocket_05"]
# The how-to-play pages are hand-painted pictures (the manual's text is drawn
# into the page art), so each help page the painter finished is written back
# from images_to_translate/helpNNNx.png.
BG_IMAGES += ["help%03d%s" % (n, s) for n in range(1, 7) for s in ("a", "b")]

# --- repainted label art --------------------------------------------------
# kind, set, cells, params
RECTS = [
    # title / attract prompt, 1 line (blue + pink)
    ("rect", "t_i_02", (0, 1), dict(rect=(0, 0, 224, 24),
                                    lines=["TOUCH HERE!"],
                                    font="5x7", scale=3, gap=1, bg_i=0)),
    # the 3-line block under the title prompt is painted by paint_note(): its
    # second line only has a 16 px tall label strip (128 px wide), so a plain
    # 224x72 rect clipped every glyph that crossed it.
    # clear / letters buttons, disabled and active.  The button interior is
    # x 8..39, so keep the fill inside it and use the narrow 3x7 font for
    # LETTERS (35 px at 5x7 does not fit and touched the border).
    ("rect", "nyu_02", (2, 4), dict(rect=(8, 4, 40, 20), lines=["CLEAR"],
                                    font="5x7", scale=1, gap=1)),
    ("rect", "nyu_02", (3, 5), dict(rect=(8, 4, 40, 20), lines=["LETTERS"],
                                    font="3x7", scale=1, gap=1)),
    # cancel button (2 lines of kana -> one short word)
    ("rect", "nyu_02", (0, 1), dict(rect=(6, 9, 42, 32), lines=["CANCEL"],
                                    font="5x7", scale=1, gap=1)),
    # writing toolbar (orange, cells 0 and 7-11): slot 1 = erase, slot 4 = items
    ("rect", "nyu_01", (0, 7, 8, 9, 10, 11),
     dict(rect=(7, 6, 22, 26), lines=["DEL"], font="3x5", scale=1, gap=1)),
    # pink keyboard bar (cells 1-6): slot 1 is a pencil, not けす - it returns
    # to drawing on the board with the stylus, so it says BRD
    ("rect", "nyu_01", (1, 2, 3, 4, 5, 6),
     dict(rect=(7, 6, 22, 26), lines=["BRD"], font="3x5", scale=1, gap=1)),
    # the slot is 15 px wide and ITEM is exactly 15 px with a 1 px gap; at
    # gap 0 the glyphs touch and the ends read as bars
    ("rect", "nyu_01", (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11),
     dict(rect=(56, 6, 71, 26), lines=["ITEM"], font="3x5", scale=1, gap=1)),
    # standalone copies of the two toolbar words
    ("rect", "nyu_01", (12,), dict(rect=(1, 2, 15, 14), lines=["PEN"],
                                   font="3x5", scale=1, gap=0)),
    ("rect", "nyu_01", (15,), dict(rect=(1, 2, 16, 14), lines=["ITEM"],
                                   font="3x5", scale=1, gap=1)),
    # counter bar: "あと [8] 文字" -> "ONLY [8] LEFT".  The white gap that holds
    # the digit is baked at x 23..39, so neither fill may cross it: erasing up
    # to 34 painted the gap yellow and pushed the digit out of it.
    ("rect", "nyu_03", (10,), dict(rect=(5, 3, 22, 14), lines=["ONLY"],
                                   font="3x5", scale=1, gap=1)),
    ("rect", "nyu_03", (10,), dict(rect=(41, 3, 59, 14), lines=["LEFT"],
                                   font="3x5", scale=1, gap=1)),
    # round back button
    ("rect", "i_01", (0, 1), dict(rect=(3, 6, 21, 17), lines=["BACK"],
                                  font="5x7", scale=1, gap=0)),
]

# Both discs of a pair share one body (tiles 0-199, which hold the first
# word). Cells 0/1 are that disc in its two colour schemes. Cells 2/3 stack a
# 64x32 opaque label layer on top (drawn in front) that carries the second
# word. Nothing here names a tile range: paint_overlay takes the layer's tiles
# and the pixels it owns from the cell's own OAMs, so the shared body is never
# rewritten and the other disc keeps its own label.
CIRCLES = [
    ("i_10", (0,), dict(word="LEFT", scale=2, gap=1,
                        search=(12, 28, 68, 52), bg_i=7, text_i=4)),
    ("i_10", (1,), dict(word="LEFT", scale=2, gap=1,
                        search=(12, 28, 68, 52), bg_i=8, text_i=11)),
    # RIGHT is five glyphs: at gap 1 it is 58 px wide and runs over the white
    # ring, so it is set solid (50 px) to stay inside the disc.
    ("i_10", (2,), dict(kind="overlay", word="RIGHT", scale=2, gap=0,
                        rect=(8, 24, 72, 56), bg_i=7, text_i=4)),
    ("i_10", (3,), dict(kind="overlay", word="RIGHT", scale=2, gap=0,
                        rect=(8, 24, 72, 56), bg_i=8, text_i=11)),
    # the yes / no pair (はい on the body, いいえ on the stacked layer)
    ("i_09", (0,), dict(word="YES", scale=2, gap=1,
                        search=(12, 28, 68, 52), bg_i=7, text_i=5)),
    ("i_09", (1,), dict(word="YES", scale=2, gap=1,
                        search=(12, 28, 68, 52), bg_i=8, text_i=10)),
    ("i_09", (2,), dict(kind="overlay", word="NO", scale=2, gap=1,
                        rect=(8, 24, 72, 56), bg_i=7, text_i=5)),
    ("i_09", (3,), dict(kind="overlay", word="NO", scale=2, gap=1,
                        rect=(8, 24, 72, 56), bg_i=8, text_i=10)),
]


def paint_pill(sprite, cell, word, fill, text, ring):
    """Erase a rounded pill's interior and draw one word centred in it.

    The border follows a curve, and the kana poke into it, so a rectangle or a
    colour flood both bleed.  Instead every pill pixel within PILL_BORDER px of
    the transparent background is treated as border and left alone; the rest is
    the interior, which inherits the pill's exact rounded shape.
    """
    w, h, idx, ref = sprite.canvas(cell)
    pts = [(x, y) for y in range(h) for x in range(w) if idx[y][x] == ring]
    if not pts:
        raise SystemExit(f"portal_i cell {cell}: no pill ring found")
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    # Kana poke up through the ring frame; put the frame back to one colour so
    # no glyph survives as a notch.
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            on_frame = x in (x0, x1) or y in (y0, y1)
            if on_frame and idx[y][x] != ring and idx[y][x] != 0:
                idx[y][x] = ring
    inner = (x0 + 1, y0 + 1, x1, y1)  # exclusive upper bounds
    before = {(x, y): idx[y][x] for y in range(h) for x in range(w)
              if not (inner[0] <= x < inner[2] and inner[1] <= y < inner[3])}
    for y in range(inner[1], inner[3]):
        for x in range(inner[0], inner[2]):
            idx[y][x] = fill
    sprite.commit(idx, ref)
    rect = (x0 + 2, y0 + 3, x1 - 1, y1 - 2)
    info, msg = paint.paint_rect(sprite, cell, rect=rect, lines=[word],
                                 font="3x7", scale=2, gap=1, bg_i=fill,
                                 text_i=text, outline=False)
    after = sprite.canvas(cell)[2]
    damaged = sum(1 for (x, y), v in before.items() if after[y][x] != v)
    if damaged:
        raise SystemExit(f"portal_i cell {cell}: {damaged} pixels outside the pill changed")
    return info, msg


# --- the help menu's 25 topic rows (art on one tall background screen) -----
# `helpmenu` is a 256x800 tilemap the game scrolls six rows at a time, and every
# row's "N. 〜って何？" is baked into the tiles - no string anywhere in the ROM
# holds these labels.  Each row is 32 px tall from y 0, a white pill
# with violet or pink border and (90,90,255) ink on y+10..y+21.
HELP_ROW_Y0 = 0
HELP_ROW_H = 32
# The pill's inner white runs from x = 24 to x = 209, and a glyph at this size
# takes 8 px, so a label cannot be longer than 22 characters without running
# over the rounded border.  "What is a ..." pushed nine of the twenty-five rows
# past it, so the labels are the topic names on their own - the page that opens
# explains the topic anyway.
HELP_MENU = [
    "1. Style Book?",
    "2. Member Card?",
    "3. Smile Points?",
    "4. Sign Lock?",
    "5. Handwriting?",
    "6. Kana Input?",
    "7. ABC Input?",
    "8. Kaomoji?",
    "9. Emoji?",
    "10. Items?",
    "11. Friend List?",
    "12. Profile?",
    "13. Managing Friends?",
    "14. Schedule?",
    "15. Diary?",
    "16. The Shop?",
    "17. Tools?",
    "18. Pocket Money?",
    "19. Alarm?",
    "20. Memory Check?",
    "21. Connection?",
    "22. Profile Swap?",
    "23. Diary Sharing?",
    "24. Friend Search?",
    "25. Staff Credits",
]
HELP_INK = (90, 90, 255)
HELP_FILL = (255, 255, 255)


# --- the commu screen's stop button (sprite art) ---------------------------
# commu_i holds four 160x48 pills, each in a white and a pink (pressed) copy:
# にっきをこうかい, プロフィールをこうかん, つうしんを止めます and
# こうしんを にっきをみる.  Their words are stacked label layers (drawn in front
# of the pill body), which is why a plain canvas() pass shows them blank.
# (cell, fill index, label index) - the fill and the kana's own colour, so the
# pressed copy keeps its pressed palette.
STOP_PILLS = [(4, 15, 2), (5, 11, 1)]

# --- the commu screen's status panel (sprite art, repainted from a PNG) ----
# The yellow "つうしん中" panel is baked into the commu_i3 sprite, one cell per
# number of lit dots, so it is edited as a picture: the PNG is the bottom 58 px
# of the 184x288 cell, hand-painted at 4x.  Only the row band that held the kana
# is taken from it - the dots and the signal icon below / beside it are left as
# the ROM has them, which keeps the cell-by-cell dot animation intact.
COMMU_PANEL_PNG = os.path.join(ROOT, 'translated images', 'help and stamps',
                               'connecting.png')
COMMU_PANEL_CELLS = (0, 2, 3, 4, 5, 6, 7, 8, 9)
COMMU_PANEL_Y0 = 230          # top of the panel crop inside the cell
COMMU_PANEL_X = (44, 169)     # right of the signal icon, left of the tail


def nearest_index(pal, rgb, cache):
    key = rgb[:3]
    if key not in cache:
        best, bd = 0, None
        for i, c in enumerate(pal):
            d = sum((c[k] - key[k]) ** 2 for k in range(3))
            if bd is None or d < bd:
                best, bd = i, d
        cache[key] = best
    return cache[key]


def patch_commu_panel(rom, lut):
    """Repaint the status panel's label from the hand-edited PNG."""
    if not os.path.exists(COMMU_PANEL_PNG):
        print(f"  commu_i3: no {os.path.basename(COMMU_PANEL_PNG)}, panel left as is")
        return 0
    sprite = patch_art.SpriteSet(bytes(rom.files[lut['commu_i3.ncer']]),
                                 bytes(rom.files[lut['commu_i3.ncgr']]),
                                 bytes(rom.files[lut['commu_i3.nclr']]))
    w, h, idx, ref = sprite.canvas(0)
    pal = sprite.colours_safe(sorted({o['pal'] for o in sprite.objects(0)})[0])

    def is_ink(c):
        return c[2] > 200 and c[0] < 120

    # the kana band: the first block of blue rows in the panel, above the dots.
    # The panel's own border is blue as well, so a row only counts as text when
    # it holds a handful of blue pixels - a border row is one long run.
    x_lo, x_hi = COMMU_PANEL_X
    bg_i = collections.Counter(idx[y][x] for y in range(COMMU_PANEL_Y0, h)
                               for x in range(x_lo, x_hi)).most_common(1)[0][0]
    rows = []
    for y in range(COMMU_PANEL_Y0, h):
        n = sum(1 for x in range(x_lo, x_hi)
                if idx[y][x] and is_ink(pal[idx[y][x]]))
        fill = sum(1 for x in range(x_lo, x_hi) if idx[y][x] == bg_i)
        if 8 <= n <= 70 and fill >= 40:
            rows.append(y)
    if not rows:
        raise SystemExit("commu_i3 cell 0: no kana found in the panel")
    top = rows[0]
    band = [top]
    for y in rows[1:]:
        if y - band[-1] > 3:      # the gap before the dot row
            break
        band.append(y)
    # The whole panel interior between the top border and the dots is repainted
    # (not just the kana's rows): the old glyphs reach a row above and below the
    # strokes, and any of that left behind shows through the new letters.
    dots = next((y for y in range(band[-1] + 1, h)
                 if sum(1 for x in range(x_lo, x_hi)
                        if idx[y][x] and is_ink(pal[idx[y][x]])) >= 40), h)
    y_lo, y_hi = band[0] - 8, dots - 1
    cols = [x for y in range(y_lo, y_hi) for x in range(x_lo, x_hi)
            if idx[y][x] == bg_i]
    rep_lo, rep_hi = min(cols), max(cols) + 1
    print(f"  commu_i3 panel: kana rows {band[0]}..{band[-1]}, dots from {dots}"
          f" -> replacing x {rep_lo}..{rep_hi - 1}, y {y_lo}..{y_hi - 1}")

    im = Image.open(COMMU_PANEL_PNG).convert('RGB')
    ph = h - COMMU_PANEL_Y0
    if im.size != (w * 4, ph * 4):
        raise SystemExit(f"commu_i3 panel PNG is {im.size[0]}x{im.size[1]}, "
                         f"must be {w * 4}x{ph * 4} (the export, painted at 4x)")
    # BOX averages each 4x4 block instead of picking one of its samples: the
    # letters are smooth-font shapes, so point sampling drops their strokes.
    im = im.resize((w, ph), Image.BOX)

    cache = {}
    for ci in COMMU_PANEL_CELLS:
        cw, ch, cidx, cref = sprite.canvas(ci)
        assert (cw, ch) == (w, h), f"commu_i3 cell {ci} is {cw}x{ch}"
        changed = 0
        for y in range(y_lo, y_hi):
            # the row's interior: between its leftmost and rightmost fill pixel,
            # which follows the rounded corners without touching the border
            row = cidx[y]
            span = [x for x in range(rep_lo, rep_hi) if row[x] == bg_i]
            if len(span) < 40:
                continue
            for x in range(min(span), max(span) + 1):
                old = row[x]
                if not old:
                    continue
                new = nearest_index(pal, im.getpixel((x, y - COMMU_PANEL_Y0)),
                                    cache)
                if new != old:
                    cidx[y][x] = new
                    changed += 1
        sprite.commit(cidx, cref)
        print(f"  commu_i3 cell {ci}: {changed} pixels repainted")

    # the dots and the icon must be untouched
    before = patch_art.SpriteSet(bytes(rom.files[lut['commu_i3.ncer']]),
                                 bytes(rom.files[lut['commu_i3.ncgr']]),
                                 bytes(rom.files[lut['commu_i3.nclr']]))
    ow, oh, oidx, _ = before.canvas(0)
    nw, nh, nidx, _ = sprite.canvas(0)
    stray = [(x, y) for y in range(oh) for x in range(ow)
             if oidx[y][x] != nidx[y][x]
             and not (y_lo <= y < y_hi and rep_lo <= x < rep_hi)]
    if stray:
        raise SystemExit(f"commu_i3: {len(stray)} pixels changed outside the "
                         f"kana band, e.g. {stray[:6]}")
    save_render(sprite, 0, os.path.join(ROOT, 'work', 'strings_report',
                                       'renders', 'p_commu_i3'), 'after')
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == 'commu_i3.ncgr'),
                      sprite.to_bytes())
    return 0


# --- the "look up" banner on the title / commu screens ---------------------
# t_i_02 cells 2/3 draw three lines of pink art: two kana lines on 32 px and
# 16 px tall label strips, then a "TOUCH HERE!" strip that cells 0/1 share
# (that one is the title screen's one-line prompt, so it is not touched here).
# The lower kana strip is only 128 px wide, so the second English line has to
# stay inside x 40..168 - the old 224 px wide rect painted past it and the glyph
# ends were never written, which is what made the banner look chopped.
NOTE_LINES = [("LOOK UP AND", 1, None), ("READ IT", 25, (40, 168))]
NOTE_CELLS = (2, 3)


def paint_note(rom, lut):
    """Repaint the two kana lines of the pink banner, inside the strip widths."""
    sprite = patch_art.SpriteSet(bytes(rom.files[lut['t_i_02.ncer']]),
                                 bytes(rom.files[lut['t_i_02.ncgr']]),
                                 bytes(rom.files[lut['t_i_02.nclr']]))
    cols = sprite.colours_safe(0)
    for ci in NOTE_CELLS:
        w, h, idx, ref = sprite.canvas(ci, front_first=True)
        shared = sprite.shared_tiles(ci)
        tiles = sprite.cell_tiles(ci) - shared
        if not tiles:
            raise SystemExit(f"t_i_02 cell {ci}: no label tiles of its own")
        # the pink is the only non-transparent colour in the shared bottom strip
        strip = collections.Counter(idx[y][x] for y in range(h - 24, h)
                                    for x in range(w) if idx[y][x])
        if not strip:
            raise SystemExit(f"t_i_02 cell {ci}: the TOUCH HERE strip is empty")
        text, outline = (c for c, _ in strip.most_common(2))
        for y in range(h):
            for x in range(w):
                if any(t in tiles for (t, _, _) in ref[y][x]):
                    idx[y][x] = 0
        for line, oy, band in NOTE_LINES:
            m = paint.mask(line, "5x7", 3, 1)
            mw = len(m[0])
            if band is None:
                ox = (w - mw) // 2
            else:
                if mw > band[1] - band[0]:
                    raise SystemExit(f"t_i_02: {line!r} is {mw} px, the strip "
                                     f"is only {band[1] - band[0]}")
                ox = band[0] + (band[1] - band[0] - mw) // 2
            # the same 1 px white halo the TOUCH HERE! line carries
            paint.blit(idx, m, ox, oy, text, outline)
            for y in range(oy, oy + len(m)):
                for x in range(ox, ox + mw):
                    if not any(t in tiles for (t, _, _) in ref[y][x]):
                        raise SystemExit(f"t_i_02 cell {ci}: {line!r} reaches "
                                         f"x {x}, y {y} which the sprite "
                                         f"never draws")
        sprite.commit(idx, ref, tiles=tiles)
        print(f"  t_i_02 cell {ci}: banner {len(tiles)} tiles, "
              f"colour {text}")
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == 't_i_02.ncgr'),
                      sprite.to_bytes())
    save_render(sprite, 2, os.path.join(ROOT, 'work', 'strings_report',
                                       'renders', 'p_note'), 'after')


# --- the Tools screen's buttons (sprite art) -------------------------------
# commu_i holds four 160x48 pills, each in a white and a pink (pressed) copy:
# にっきをこうかい, プロフィールをこうかん, ともだちサーチ and
# もういちど、にっきをみます.  The kana of the first two sit in the pill body
# (the tiles every button shares) and the other buttons cover that band with
# their own opaque label layer, so they must be repainted inside the band the
# other buttons cover - COMMU_PILLS gives that window for those two.  The rest
# carry a transparent label layer of their own and the window is measured from
# it.  commu_i2 is the あげる人 / もらう人 pair next to the DS icon.
COMMU_PILLS = [
    # (set, cell, word, erase window, text window) - None = derive the window
    # from the cell's label layer, and a missing text window means the word is
    # centred in the erase window.
    ("commu_i", 0, "PUBLISH", (24, 16, 128, 30), None),
    ("commu_i", 1, "PUBLISH", (32, 16, 136, 30), None),
    ("commu_i", 2, "EXCHANGE", None, None),
    ("commu_i", 3, "EXCHANGE", None, None),
    ("commu_i", 6, "SEARCH", None, None),
    ("commu_i", 7, "SEARCH", None, None),
    ("commu_i", 8, "VIEW DIARY", None, None),
    ("commu_i", 9, "VIEW DIARY", None, None),
    # the DS icon ends at x 27 and the old kana run is x 30..85, so the erase
    # covers x 29..91 while the word itself is drawn from x 44 on - the 5x7
    # glyphs have no side bearing, and at the kana's own x the first letter
    # clipped the icon.
    ("commu_i2", 0, "GIVE", (29, 14, 92, 33), (44, 16, 92, 32)),
    ("commu_i2", 1, "GIVE", (29, 16, 92, 35), (44, 18, 92, 34)),
    ("commu_i2", 2, "TAKE", (29, 14, 92, 33), (44, 16, 92, 32)),
    ("commu_i2", 3, "TAKE", (29, 16, 92, 35), (44, 18, 92, 34)),
]


def paint_commu_pills(rom, lut):
    """Repaint the Tools screen's button words."""
    jobs = collections.defaultdict(list)
    for base, cell, word, erase, textbox in COMMU_PILLS:
        jobs[base].append((cell, word, erase, textbox))
    bad = 0
    for base, entries in jobs.items():
        sprite = patch_art.SpriteSet(bytes(rom.files[lut[base + '.ncer']]),
                                     bytes(rom.files[lut[base + '.ncgr']]),
                                     bytes(rom.files[lut[base + '.nclr']]))
        cols = sprite.colours_safe(0)
        before = {ci: [row[:] for row in
                       sprite.canvas(ci, front_first=True)[2]]
                  for ci in range(len(sprite.ncer.cells))}
        for cell, word, erase, textbox in entries:
            w, h, idx, ref = sprite.canvas(cell, front_first=True)
            shared = sprite.shared_tiles(cell)
            tiles = sprite.cell_tiles(cell) - shared
            objs = sprite.objects(cell)
            if tiles:
                minx = min(o['x'] for o in objs)
                bb = [o for o in objs if sprite._tiles_of([o]) & tiles]
                if erase is None:
                    erase = (min(o['x'] for o in bb) - minx, 16,
                             max(o['x'] + o['w'] for o in bb) - minx, 32)
                own = [[bool(ref[y][x]) and any(t in tiles for (t, _, _) in
                                                ref[y][x])
                        for x in range(w)] for y in range(h)]
            else:
                # kana baked into the shared body: only this band is covered by
                # every other button's label layer
                own = [[bool(ref[y][x]) for x in range(w)] for y in range(h)]
            window = erase
            x0, y0, x1, y1 = window
            x1, y1 = min(x1, w), min(y1, h)
            fill = collections.Counter(
                idx[y][x] for y in range(y0, y1) for x in range(x0, x1)
                if idx[y][x]).most_common(1)[0][0]
            # the kana's stroke: the darkest of the frequent coloured indices
            # (the lighter one at the same count is the glyph's 1 px shadow)
            hist = collections.Counter()
            for y in range(y0, y1):
                for x in range(x0, x1):
                    v = idx[y][x]
                    if v and v != fill:
                        r, g, b = cols[v][:3]
                        if max(r, g, b) - min(r, g, b) > 40 and min(r, g, b) < 230:
                            hist[v] += 1
            if not hist:
                raise SystemExit(f"{base} cell {cell}: no label ink")
            top = hist.most_common(1)[0][1]
            text = min((v for v, n in hist.items() if n * 2 >= top),
                       key=lambda v: sum(cols[v][:3]))
            for y in range(y0, y1):
                for x in range(x0, x1):
                    if own[y][x]:
                        idx[y][x] = fill
            m = paint.mask(word, "5x7", 2, 1)
            mw = len(m[0])
            tx0, ty0, tx1, ty1 = textbox or window
            tx1, ty1 = min(tx1, w), min(ty1, h)
            if mw > tx1 - tx0:
                raise SystemExit(f"{base} cell {cell}: {word!r} is {mw} px, "
                                 f"the label band is {tx1 - tx0}")
            ox = tx0 + (tx1 - tx0 - mw) // 2
            oy = ty0 + ((ty1 - ty0) - len(m)) // 2
            paint.blit(idx, m, ox, oy, text)
            sprite.commit(idx, ref, tiles=tiles or None, mask=own)
            print(f"  {base} cell {cell}: {word} at {ox},{oy} "
                  f"(erase {x0}..{x1 - 1}, ink {text}, fill {fill})")
        # a cell nobody repainted must look exactly as it did
        for ci, old in before.items():
            if ci in {c for c, *_ in entries}:
                continue
            if sprite.canvas(ci, front_first=True)[2] != old:
                print(f"  !! {base} cell {ci}: another button changed")
                bad += 1
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == base + '.ncgr'),
                          sprite.to_bytes())
        save_render(sprite, entries[0][0], os.path.join(
            ROOT, 'work', 'strings_report', 'renders', f'p_{base}'), 'after')
    return bad


# --- the FRIENDS screen's three menu buttons (sprite art) ------------------
# prof_i2 holds あたらしいともだち / ともだちのプロフィール / じぶんのプロフィール
# as six 152x48 pills: an unpressed and a pressed copy of each.  A pill is built
# from a shared body plus a stacked label layer, and the first button's words live
# in the body itself (the other two cover it with their own layer), exactly like
# i_09 / i_10.  label = (cell, word, how) where how is 'body' or 'layer'.
# The bodies are painted first: the layers' stray-kana sweep writes into tiles
# they share with a body, and that body must not be repainted afterwards.
PROF_BUTTONS = [
    ("prof_i2", 0, "MY PROFILE", "body"),
    ("prof_i2", 3, "FRIEND PROFILE", "body"),
    ("prof_i2", 1, "MY PROFILE", "layer"),
    ("prof_i2", 2, "FRIEND PROFILE", "layer"),
    ("prof_i2", 4, "NEW FRIEND", "layer"),
    ("prof_i2", 5, "NEW FRIEND", "layer"),
]

# --- the signature sub-menu (sprite art) -----------------------------------
# signe_i3 is four 216x32 options in an unpressed / pressed pair each:
# オンにする (body), サインをへんこうする and サインロックについて (layers),
# オフにする (body).
# signe_i3 (the signature sub-menu) is NOT repainted here.  Its オンにする and
# オフにする pills share the body tiles that carry にする, and the On/Off overlays
# only cover the first character, so neither the body nor the overlay can be
# rewritten without breaking the other option.  It needs the same approach as a
# screenshot crop, not a tile edit - see README.
SIGN_BUTTONS = []

# text band of each set: x0, y0, x1, y1 (exclusive) and the ink / fill indices
# prof_i2's label band starts at y 13: the pressed copies stack a taller layer
# (y 13..29) than the unpressed ones (y 16..31), and an erase from y 16 left the
# tops of the old kana behind in them.
BUTTON_BANDS = {
    "prof_i2": ((8, 13, 144, 32), 5, 15),
    "signe_i3": ((2, 4, 206, 27), 3, 15),
}


def paint_prof_buttons(rom, lut):
    """Repaint the FRIENDS menu and the signature sub-menu.

    A 'body' label is baked into the pill that every button of the same state
    shares; the other buttons hide it under their own opaque label layer, so the
    body may be rewritten freely.  A 'layer' label is written into that layer's
    tiles alone - writing the body there would stamp one button's word onto the
    others as well.
    """
    jobs = collections.defaultdict(list)
    for base, cell, word, how in PROF_BUTTONS + SIGN_BUTTONS:
        jobs[base].append((cell, word, how))
    bad = 0
    for base, entries in jobs.items():
        sprite = patch_art.SpriteSet(bytes(rom.files[lut[base + '.ncer']]),
                                     bytes(rom.files[lut[base + '.ncgr']]),
                                     bytes(rom.files[lut[base + '.nclr']]))
        band, ink, fill = BUTTON_BANDS[base]
        before = {ci: [row[:] for row in
                       sprite.canvas(ci, front_first=True)[2]]
                  for ci in range(len(sprite.ncer.cells))}
        for cell, word, how in entries:
            w, h, idx, ref = sprite.canvas(cell, front_first=True)
            x0, y0, x1, y1 = band
            x1, y1 = min(x1, w), min(y1, h)
            if how == "layer":
                # the overlay is several strips, not one rectangle over the
                # body, so it is the tiles this cell alone uses
                own_tiles = sprite.cell_tiles(cell) - sprite.shared_tiles(cell)
                if not own_tiles:
                    raise SystemExit(f"{base} cell {cell}: no own tiles")
                mask = [[any(t in own_tiles for (t, _, _) in rs) for rs in row]
                        for row in ref]
                # old kana tops can sit one row above the pressed layer, where
                # the layer does not paint: they are visible in this cell, so
                # they are cleared through every tile that shows them
                stray = [[bool(rs) and not mask[y][x] and fill != idx[y][x]
                          and x0 <= x < x1 and y0 <= y < y1
                          for x, rs in enumerate(row)]
                         for y, row in enumerate(ref)]
                tiles = own_tiles
            else:
                # the body's tiles are the ones no cell keeps to itself: every
                # other cell's own tiles are its label and must stay put
                protected = set()
                for other in range(len(sprite.ncer.cells)):
                    if other != cell:
                        protected |= (sprite.cell_tiles(other)
                                      - sprite.shared_tiles(other))
                tiles, mask, stray = sprite.cell_tiles(cell) - protected, None, None
            m = paint.mask(word, "3x7", 2, 1)      # 8 px per glyph
            mw = len(m[0])
            if mw > x1 - x0:
                raise SystemExit(f"{base} cell {cell}: {word!r} is {mw} px, "
                                 f"the band is {x1 - x0}")
            for y in range(y0, y1):
                for x in range(x0, x1):
                    if mask is None or mask[y][x]:
                        idx[y][x] = fill
            ox = x0 + (x1 - x0 - mw) // 2
            oy = y0 + ((y1 - y0) - len(m)) // 2
            paint.blit(idx, m, ox, oy, ink)
            if stray is not None:
                for y in range(y0, y1):
                    for x in range(x0, x1):
                        if stray[y][x]:
                            idx[y][x] = fill
            sprite.commit(idx, ref, tiles=tiles, mask=mask)
            if stray is not None:
                sprite.commit(idx, ref, tiles=None, mask=stray)
            print(f"  {base} cell {cell}: {word} at {ox},{oy} ({how})")
        # only the cells this pass names may look different
        named = {c for c, _, _ in entries}
        for ci, old in before.items():
            if ci in named:
                continue
            if sprite.canvas(ci, front_first=True)[2] != old:
                print(f"  !! {base} cell {ci}: a cell nobody painted changed")
                bad += 1
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == base + '.ncgr'),
                          sprite.to_bytes())
        for cell in sorted(named)[:1]:
            save_render(sprite, cell, os.path.join(
                ROOT, 'work', 'strings_report', 'renders', f'p_{base}'), 'after')
    return bad


# --- the profile-edit field list (background art) --------------------------
# prof_05 is a 256x1136 scroll map: every field's name is white kana on an orange
# tab baked into the tiles.  There is no string for any of them.  The tile pool
# is 512 slots and the map already uses all of them, so the tabs are cleared to
# their flat fill and the English is drawn on the 8x8 cell grid - one letter
# template then serves every label, which is what keeps the repaint in the pool.
# the three favourite rows put the game's chosen value on the same orange line,
# right after the label, so their label has to stop before x 104 (where すきな
# ended): "FAVORITE" ran eight glyphs into it and the value was drawn on top
PROF_FIELD_LABELS = [
    "NICKNAME", "FACE", "SURNAME", "NAME", "BIRTHDAY", "ZODIAC",
    "BLOOD TYPE", "HEIGHT", "CHARM POINT", "TALENT", "HOBBY",
    "LIKES", "LIKES", "LIKES", "MY DREAM", "SELF INTRO",
    "FAV CHARA", "SIGN SETTING",
]
PROF_TAB_FILL = 1        # the orange tab body
PROF_FIELD_FILL = 12     # the pale yellow inside a field box

# The game prints the zodiac and blood-type values itself and these two suffixes
# sit at a fixed spot after them, baked into the field art: ざ (after a sign) and
# がた (after a blood group).  English needs neither, so both are flattened to
# the field fill.  Cells are (tx0, ty0, tx1, ty1).
BAKED_MARKS = [(15, 40, 16, 41), (14, 47, 17, 48)]


def prof_tabs(idx, bank):
    """Every orange label tab of the field list: (top, bottom, left, right).

    The tab body is one flat run of palette index 1, so the tabs are the
    connected index-1 regions that are large enough and hold white lettering.
    """
    H, W = len(idx), len(idx[0])
    seen = [[False] * W for _ in range(H)]
    tabs = []
    for y in range(H):
        for x in range(W):
            if seen[y][x] or idx[y][x] != PROF_TAB_FILL or bank[y][x] != 0:
                continue
            stack, pts = [(x, y)], []
            seen[y][x] = True
            while stack:
                px_, py = stack.pop()
                pts.append((px_, py))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    X, Y = px_ + dx, py + dy
                    if not (0 <= X < W and 0 <= Y < H):
                        continue
                    if seen[Y][X] or idx[Y][X] != PROF_TAB_FILL \
                            or bank[Y][X] != 0:
                        continue
                    seen[Y][X] = True
                    stack.append((X, Y))
            x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
            y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
            if x1 - x0 < 30 or y1 - y0 < 8:
                continue
            if not any(idx[Y][X] == 15 for Y in range(y0, y1 + 1)
                       for X in range(x0, x1 + 1)):
                continue
            tabs.append((y0, y1, x0, x1))
    tabs.sort()
    return tabs


def paint_prof_fields(rom, lut):
    """Repaint the profile-edit field names and the birthday units.

    The whole scroll map is read and written as one picture (like the help
    menu), because apply_image re-pools the tile map and that is the only way
    eighteen labels change at once inside a 512-tile budget.
    """
    bad = 0
    old_view = patch_bg.VIEW
    patch_bg.VIEW = (256, 1136)
    try:
        screen = bg_image.load_screen(rom, 'prof_05')
        w, h = screen.view
        cols = screen.palette(0)
        _, _, idx, _ = screen.canvas((0, 0, w, h))
        bank = [[None] * w for _ in range(h)]
        for ty in range(h // 8):
            for tx in range(w // 8):
                entry = screen.entry(tx, ty)
                if entry is None:
                    continue
                b = (entry >> 12) & 0xF
                for sy in range(8):
                    for sx in range(8):
                        bank[ty * 8 + sy][tx * 8 + sx] = b
        tabs = prof_tabs(idx, bank)
        if len(tabs) != len(PROF_FIELD_LABELS):
            raise SystemExit(f"prof_05: found {len(tabs)} label tabs, "
                             f"expected {len(PROF_FIELD_LABELS)}")

        im = screen.image_rgb()
        px = im.load()
        for (top, bottom, left, right), word in zip(tabs, PROF_FIELD_LABELS):
            for y in range(top + 1, bottom):
                for x in range(left, right + 1):
                    px[x, y] = cols[PROF_TAB_FILL]
            m = paint.mask(word, "5x7", 1, 3)      # solid on the 8 px grid
            if len(m[0]) > right - left - 3:
                raise SystemExit(f"prof_05 {word!r} is {len(m[0])} px, the tab"
                                 f" is {right - left + 1}")
            ox = -(-(left + 3) // 8) * 8
            oy = -(-(top + 1) // 8) * 8
            if oy + len(m) > bottom:
                oy = bottom - len(m)
            for y in range(len(m)):
                for x in range(len(m[0])):
                    if m[y][x]:
                        px[ox + x, oy + y] = cols[15]
            print(f"  prof_05 {word:12s} tab y {top}..{bottom} x {left}..{right}"
                  f" -> {ox},{oy}")

        # the birthday field's 年 / 月 / 日 sit under its tab, on the pale field
        # fill; they become Y / M / D in the tab's orange
        top, bottom, left, right = tabs[4]
        band = [b for b in range(bottom + 2, min(bottom + 20, h))]
        marks = set()
        for y in band:
            for x in range(50, 220):
                if bank[y][x] == 0 and idx[y][x] not in (PROF_FIELD_FILL, 0):
                    marks.add((x, y))
        blobs = []
        while marks:
            stack = [marks.pop()]
            pts = []
            while stack:
                cx, cy = stack.pop()
                pts.append((cx, cy))
                for dx in range(-2, 3):
                    for dy in range(-2, 3):
                        p = (cx + dx, cy + dy)
                        if p in marks:
                            marks.discard(p)
                            stack.append(p)
            blobs.append((min(p[0] for p in pts), min(p[1] for p in pts),
                          max(p[0] for p in pts), max(p[1] for p in pts)))
        blobs.sort()
        if len(blobs) != 3:
            raise SystemExit(f"prof_05: {len(blobs)} birthday units found, "
                             f"expected 3")
        for (x0, y0, x1, y1), letter in zip(blobs, "YMD"):
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    px[x, y] = cols[PROF_FIELD_FILL]
            m = paint.mask(letter, "5x7", 2, 1)
            ox = x0 + ((x1 - x0 + 1) - len(m[0])) // 2
            oy = y0 + ((y1 - y0 + 1) - len(m)) // 2
            for y in range(len(m)):
                for x in range(len(m[0])):
                    if m[y][x]:
                        px[ox + x, oy + y] = cols[PROF_TAB_FILL]
            print(f"  prof_05 birthday unit {letter} at {ox},{oy}")

        for tx0, ty0, tx1, ty1 in BAKED_MARKS:
            wiped = 0
            for ty in range(ty0, ty1 + 1):
                for tx in range(tx0, tx1 + 1):
                    for sy in range(8):
                        for sx in range(8):
                            x, y = tx * 8 + sx, ty * 8 + sy
                            if bank[y][x] != 0:
                                continue
                            if idx[y][x] in (PROF_FIELD_FILL, 0):
                                continue
                            px[x, y] = cols[PROF_FIELD_FILL]
                            wiped += 1
            if not wiped:
                raise SystemExit(f"prof_05: nothing to erase in cells "
                                 f"{tx0},{ty0}..{tx1},{ty1}")
            print(f"  prof_05 suffix cells {tx0},{ty0}..{tx1},{ty1}: "
                  f"{wiped} pixels cleared")

        written, far, snapped, merged = screen.apply_image(im)
        if far:
            raise SystemExit(f"prof_05: {far} pixels are colours this screen "
                             f"cannot show")
        print(f"  prof_05 image: {written} pixels changed"
              + (f", {merged} merged" if merged else ""))
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == 'prof_05.ncgr'),
                          screen.to_bytes())
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == 'prof_05.nscr'),
                          screen.nscr_bytes())
    finally:
        patch_bg.VIEW = old_view
    return bad


# --- the signature sub-menu (sprite art) ----------------------------------
# signe_i3 is four 216x32 options in an unpressed / pressed pair each:
#   0/1 オンにする / 2/3 サインをへんこうする / 4/5 サインロックについて /
#   6/7 オフにする
# The オン and オフ pills share one body (the one that carries にする) and the OFF
# copy only swaps a 24 px overlay over its second glyph, so editing the body
# rewrites both options.
SIGN_WORDS = [
    # (cell, word, left-aligned?) - the ON pills' word has to end inside the
    # swap window, so it is placed from the left instead of centred
    (0, "GO ON", True),
    (1, "GO ON", True),
    (2, "CHANGE SIGN", False), (3, "CHANGE SIGN", False),
    (4, "SIGN LOCK", False), (5, "SIGN LOCK", False),
]
# The two front OAMs of the OFF pills are the patch that swaps オン for オフ: a
# 16 px and an 8 px strip over x 24..48, exactly three 8 px glyph slots.  The
# body's own word has to read right on the ON pills (which have no patch), so it
# is "GO ON" with its trailing " ON" inside that window; the OFF pills paint
# "OFF" over it.  オンにする / オフにする are five characters wide and so is
# "GO ON", so the row keeps its proportions.
# The patch sits at x 24 in the original art, which is where the body's space
# begins; moving the two strips 8 px right puts the window over "ON" alone, so
# the space survives and the OFF pills read "GO OFF".
SIGN_OVERLAYS = {6: (0, 2, "OFF"), 7: (0, 2, "OFF")}
SIGN_OVERLAY_X = (32, 48)
# rows 0..3 and 28..31 of the strips carry the pill's own blue outline and are
# left alone; only the interior is repainted
SIGN_WINDOW = (32, 4, 56, 27)
# the body word starts at the pill's own text padding, which puts its space at
# x 24 - exactly where the OFF pill's swap window begins
SIGN_BODY_X = 8


def paint_signature(rom, lut):
    """Translate the signature sub-menu's four options."""
    sprite = patch_art.SpriteSet(bytes(rom.files[lut['signe_i3.ncer']]),
                                 bytes(rom.files[lut['signe_i3.ncgr']]),
                                 bytes(rom.files[lut['signe_i3.nclr']]))
    # slide the OFF pills' two overlay strips right (x lives in OAM word 1)
    nc = bytearray(sprite.ncer.d)
    for cell in SIGN_OVERLAYS:
        for oi, x in enumerate(SIGN_OVERLAY_X):
            off = sprite.ncer.oam_base \
                + sprite.ncer.cells[cell]["offset"] + oi * 6 + 2
            w1 = struct.unpack_from("<H", nc, off)[0]
            struct.pack_into("<H", nc, off, (w1 & ~0x1FF) | (x & 0x1FF))
    sprite.ncer.d = nc
    before = {ci: [row[:] for row in sprite.canvas(ci, front_first=True)[2]]
              for ci in range(len(sprite.ncer.cells))}
    band = BUTTON_BANDS["signe_i3"]
    x0, y0, x1, y1 = band[0]
    ink, fill = band[1], band[2]

    for cell, word, pull_left in SIGN_WORDS:
        w, h, idx, ref = sprite.canvas(cell, front_first=True)
        x1c, y1c = min(x1, w), min(y1, h)
        # a body is shared with the OFF pill, and both want the same word there
        protected = set()
        for other in range(len(sprite.ncer.cells)):
            if other == cell:
                continue
            other_tiles = sprite.cell_tiles(other)
            if other not in SIGN_OVERLAYS:
                protected |= other_tiles - sprite.shared_tiles(other)
        for y in range(y0, y1c):
            for x in range(x0, x1c):
                idx[y][x] = fill
        m = paint.mask(word, "3x7", 2, 1)
        mw = len(m[0])
        if mw > x1c - x0:
            raise SystemExit(f"signe_i3 cell {cell}: {word!r} is {mw} px, "
                             f"the band is {x1c - x0}")
        if pull_left:
            ox = SIGN_BODY_X
        else:
            ox = x0 + (x1c - x0 - mw) // 2
        oy = y0 + ((y1c - y0) - len(m)) // 2
        paint.blit(idx, m, ox, oy, ink)
        sprite.commit(idx, ref, tiles=sprite.cell_tiles(cell) - protected)
        print(f"  signe_i3 cell {cell}: {word} at {ox},{oy}")

    # the OFF pills paint over the body's window with their own word
    wx0, wy0, wx1, wy1 = SIGN_WINDOW
    for cell, (first, count, word) in SIGN_OVERLAYS.items():
        w, h, idx, ref = sprite.canvas(cell, front_first=True)
        objs = sprite.objects(cell)[first:first + count]
        own = set()
        for o in objs:
            for k in range((o["w"] // 8) * (o["h"] // 8)):
                own.add(o["tile"] + k)
        mask = [[any(t in own for (t, _, _) in rs) for rs in row]
                for row in ref]
        # the strips were drawn at x 24 and are now 8 px to the right, so the
        # rows they no longer line up with are refilled from the body underneath:
        # otherwise the pill's own outline gets a notch
        for y in range(h):
            for x in range(w):
                if not mask[y][x]:
                    continue
                below = [v for (t, sx, sy) in ref[y][x] if t not in own
                         for v in (sprite.tiles[t][sy * 8 + sx],)]
                idx[y][x] = below[-1] if below else 0
        for y in range(wy0, min(wy1, h)):
            for x in range(wx0, min(wx1, w)):
                if mask[y][x]:
                    idx[y][x] = fill
        m = paint.mask(word, "3x7", 2, 1)
        ox = wx0 + (wx1 - wx0 - len(m[0])) // 2
        oy = wy0 + ((wy1 - wy0) - len(m)) // 2
        paint.blit(idx, m, ox, oy, ink)
        sprite.commit(idx, ref, tiles=own, mask=mask)
        print(f"  signe_i3 cell {cell}: {word} in the swap window at {ox},{oy}")

    bad = 0
    painted = {c for c, *_ in SIGN_WORDS} | set(SIGN_OVERLAYS)
    for ci, old in before.items():
        if ci in painted:
            continue
        if sprite.canvas(ci, front_first=True)[2] != old:
            print(f"  !! signe_i3 cell {ci}: a cell nobody painted changed")
            bad += 1
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == 'signe_i3.ncgr'),
                      sprite.to_bytes())
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == 'signe_i3.ncer'),
                      bytes(sprite.ncer.d))
    return bad


# --- the signature pad's two buttons (sprite art) -------------------------
# signe_i holds the tall pills the tutorial bubbles point at, kana stacked one
# per row: もういっかい in cells 0/1 and けってい in cells 2/3 (unpressed /
# pressed).  Each kana row is found as a band of non-background pixels, so the
# letter rhythm is the kana's own; the letters are drawn with the same 3x7 font
# stamped at 2x that the sub-menu uses.
SIGN_BTN_WORDS = [(0, "AGAIN", 5), (1, "AGAIN", 5), (2, "OK", 4), (3, "OK", 4)]


def paint_signature_buttons(rom, lut):
    """Translate the two vertical buttons of the signature pad."""
    sprite = patch_art.SpriteSet(bytes(rom.files[lut['signe_i.ncer']]),
                                 bytes(rom.files[lut['signe_i.ncgr']]),
                                 bytes(rom.files[lut['signe_i.nclr']]))
    before = {ci: [row[:] for row in sprite.canvas(ci, front_first=True)[2]]
              for ci in range(len(sprite.ncer.cells))}
    painted = set()
    for cell, word, kana in SIGN_BTN_WORDS:
        w, h, idx, ref = sprite.canvas(cell, front_first=True)
        hist = collections.Counter(idx[y][x] for y in range(h)
                                   for x in range(w) if idx[y][x])
        fill = hist.most_common(1)[0][0]
        # the pill's outline and its drop shadow are the colours that run down
        # the cell's edges; anything else inside the pill is text
        edge = collections.Counter(
            idx[y][x] for y in range(h) for x in (2, 3, w - 4, w - 3)
            if idx[y][x])
        struct = {0, fill} | {c for c, _ in edge.most_common(2)}
        outline = edge.most_common(1)[0][0]
        ix0, ix1 = 5, w - 5
        # a line the pill draws across its whole width (the rounded cap) must
        # survive, so rows that carry the outline colour inside the pill are
        # not text; the kana never touch the border
        rows = [y for y in range(h)
                if sum(1 for x in range(ix0, ix1)
                       if idx[y][x] not in struct) >= 3
                and outline not in idx[y][ix0:ix1]]
        if rows:
            ink = collections.Counter(
                idx[y][x] for y in rows for x in range(ix0, ix1)
                if idx[y][x] not in struct).most_common(1)[0][0]
        else:
            ink = None
        # the cell stacks the pill more than once, so the kana show up in more
        # than one band; the longest run is where the letters go
        groups = []
        for y in rows:
            if groups and y - groups[-1][-1] <= 10:
                groups[-1].append(y)
            else:
                groups.append([y])
        if not groups:
            raise SystemExit(f"signe_i cell {cell}: no kana found")
        block = max(groups, key=len)
        top, bot = block[0], block[-1] + 1
        cols = [x for x in range(w)
                if any(idx[y][x] not in struct for y in range(top, bot))]
        tx0, tx1 = max(0, cols[0] - 1), min(w, cols[-1] + 2)
        # the kana sit flush, one 16 px cell above the next, so the bands are
        # equal slices of the text block rather than gaps between glyphs
        pitch = (bot - top) / kana
        bands = [(round(top + i * pitch), round(top + (i + 1) * pitch) - 1)
                 for i in range(kana)]
        if len(bands) < len(word):
            raise SystemExit(f"signe_i cell {cell}: {len(bands)} kana rows, "
                             f"{word!r} needs {len(word)}")
        # wipe the whole text column on every row that belongs to a kana run:
        # the stacked copy is drawn through another palette bank, so its glyphs
        # are not all the same index and a per-pixel clear would leave them
        for g in groups:
            for y in range(g[0], g[-1] + 1):
                for x in range(ix0, ix1):
                    idx[y][x] = fill
        start = (len(bands) - len(word)) // 2
        for i, ch in enumerate(word):
            a, b = bands[start + i]
            m = paint.mask(ch, "5x7", 2, 1)
            ox = tx0 + ((tx1 - tx0) - len(m[0])) // 2
            oy = a + ((b - a + 1) - len(m)) // 2
            paint.blit(idx, m, ox, oy, ink)
        sprite.commit(idx, ref,
                      tiles=sprite.cell_tiles(cell) - sprite.shared_tiles(cell))
        painted.add(cell)
        print(f"  signe_i cell {cell}: {word} stacked on {len(bands)} kana rows")

    bad = 0
    for ci, old in before.items():
        if ci not in painted and sprite.canvas(ci, front_first=True)[2] != old:
            print(f"  !! signe_i cell {ci}: a cell nobody painted changed")
            bad += 1
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == 'signe_i.ncgr'),
                      sprite.to_bytes())
    return bad


# --- the FRIENDS screens' blue header banner (sprite art) ------------------
# `ad_i` cell 0 is the 168x24 blue pill the FRIENDS screens carry at the top,
# with ともだちのかんり baked into it as white kana.  The pill's interior is a
# flat fill, so the kana are found as the near-white pixels and the band they
# occupy is wiped back to the fill before the English goes in.
FRIENDS_HEADER = ("ad_i", 0, "MANAGE FRIENDS")


def paint_friends_header(rom, lut):
    """Translate the FRIENDS screens' header banner."""
    base, cell, word = FRIENDS_HEADER
    sprite = patch_art.SpriteSet(bytes(rom.files[lut[base + '.ncer']]),
                                 bytes(rom.files[lut[base + '.ncgr']]),
                                 bytes(rom.files[lut[base + '.nclr']]))
    before = {ci: [row[:] for row in sprite.canvas(ci, front_first=True)[2]]
              for ci in range(len(sprite.ncer.cells))}
    w, h, idx, ref = sprite.canvas(cell, front_first=True)
    cols = sprite.colours_safe(0)
    fill = collections.Counter(idx[y][x] for y in range(h) for x in range(w)
                               if idx[y][x]).most_common(1)[0][0]

    def white(v):
        return v and min(cols[v][:3]) > 200

    rows = [y for y in range(h) if any(white(idx[y][x]) for x in range(w))]
    if not rows:
        raise SystemExit(f"{base} cell {cell}: no kana found")
    y0, y1 = rows[0], rows[-1] + 1
    tx = [x for y in range(y0, y1) for x in range(w) if white(idx[y][x])]
    x0, x1 = max(0, min(tx) - 2), min(w, max(tx) + 3)
    for y in range(y0, y1):
        for x in range(x0, x1):
            idx[y][x] = fill
    # the kana run the whole pill, so the narrow 3x7 face is used at double
    # size: it keeps the original 14 px height but fits with a gap
    m = paint.mask(word, "3x7", 2, 1)
    if len(m[0]) > w - 10:
        raise SystemExit(f"{base} cell {cell}: {word!r} is {len(m[0])} px, "
                         f"the banner is {w} px")
    ox = (w - len(m[0])) // 2
    oy = (h - len(m)) // 2 - 1
    paint.blit(idx, m, ox, oy, 15)
    sprite.commit(idx, ref, tiles=sprite.cell_tiles(cell))
    print(f"  {base} cell {cell}: {word} at {ox},{oy} "
          f"(kana band {x0}..{x1 - 1}, {y0}..{y1 - 1})")
    bad = 0
    for ci, old in before.items():
        if ci != cell and sprite.canvas(ci, front_first=True)[2] != old:
            print(f"  !! {base} cell {ci}: a cell nobody painted changed")
            bad += 1
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == base + '.ncgr'),
                      sprite.to_bytes())
    return bad


# --- the CONNECT section's tool cards and small buttons (sprite art) ------
# apr_01 carries the three big tool buttons (a book, an alarm clock and a DS)
# in cells 0-2, with cropped copies in 3-5 for the row layout.  memory_i holds
# the メモリーをクリア pill (0/1, blue and coral) and the 208x48
# セーブデータをしょき化 button (6).  diary_i3 cells 0/1 are the 月表示 disc in its
# two colour schemes and 2/3 are 週表示.
TOOL_CARDS = [(0, "MONEY"), (1, "ALARM"), (2, "MEMORY")]
MEMORY_WORDS = [(0, "CLEAR DATA", 15, 2),
                (1, "CLEAR DATA", 13, 1),
                (6, "RESET SAVE DATA", 13, 1)]
# memory_i's small 96 px labels: the save-data menu draws the greyed-out
# buttons as these sprites in a dimmed palette (cells 7/8 are the blue scheme)
MEMORY_LABELS = [(2, "FRIENDS", 13, 1), (3, "SCHEDULE", 13, 1),
                 (4, "DIARY", 13, 1), (5, "MONEY", 13, 1),
                 (7, "SCHEDULE", 11, 1), (8, "MONEY", 11, 1)]
# time_i's alarm sound picker: even cells are the pink おしらせ音 pill next to
# the white sound field, odd cells the same sound in a full-width pink pill
ALARM_SOUNDS = ["TIME UP!", "GET UP!", "GO HOME!", "OUR DATE!",
                "SOON OK?", "HUNGRY?", "PLAY TIME", "MORNING!"]
ALARM_LABEL = "ALARM TIME"
# cells 0/1 carry 月表示 in the shared body, 2/3 are the same body with a
# 32x16 label layer (tiles 72-79 / 80-87) that swaps in 週表示
DIARY_VIEWS = [(0, "MONTH", 6), (1, "MONTH", 4)]
DIARY_BADGES = [(2, "WEEK", 15, 6), (3, "WEEK", 12, 4)]


def paint_connect_art(rom, lut):
    """Translate the CONNECT section's tool cards and small pill labels."""
    # ---- the three tool cards ----
    sprite = patch_art.SpriteSet(bytes(rom.files[lut['apr_01.ncer']]),
                                 bytes(rom.files[lut['apr_01.ncgr']]),
                                 bytes(rom.files[lut['apr_01.nclr']]))
    for cell, word in TOOL_CARDS:
        # The card's blue label band is a rounded shape with a white outline:
        # filling a plain rectangle painted the band's colour over the corners
        # and made the blue stick out of the card.  Walk each row of the band
        # from the middle out to its outline and fill only that interior.
        w, h, idx, ref = sprite.canvas(cell)
        left, right = w, 0
        for y in range(4, 24):
            x = w // 2
            while x > 0 and idx[y][x] not in (0, 1, 3):
                x -= 1
            x0 = x + 1
            x = w // 2
            while x < w - 1 and idx[y][x] not in (0, 1, 3):
                x += 1
            x1 = x - 1
            left, right = min(left, x0), max(right, x1)
            for X in range(x0, x1 + 1):
                idx[y][X] = 9
        m = paint.mask(word, "3x5", 2, 1)
        paint.blit(idx, m, (left + right - len(m[0])) // 2 + 1, 9, 4, 15)
        sprite.commit(idx, ref)
        print(f"  apr_01 cell {cell}: {word} on the band")
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == 'apr_01.ncgr'),
                      sprite.to_bytes())

    # ---- memory check's clear pill and the save screen's reset button ----
    sprite = patch_art.SpriteSet(bytes(rom.files[lut['memory_i.ncer']]),
                                 bytes(rom.files[lut['memory_i.ncgr']]),
                                 bytes(rom.files[lut['memory_i.nclr']]))
    for cell, word, bg, tx in MEMORY_WORDS:
        w, h = sprite.canvas(cell)[:2]
        if cell == 6:
            rect = (14, 8, w - 14, h - 8)
        else:
            rect = (7, 6, w - 7, h - 6)
        info, msg = paint.paint_rect(
            sprite, cell, rect=rect, lines=[word], font="3x7", scale=2,
            gap=1, bg_i=bg, text_i=tx, outline=False)
        print(f"  memory_i cell {cell}: {word} {msg} {info}")
    # the save-data menu's greyed-out buttons are separate label sprites; they
    # use the same kana as the background, so they stayed Japanese
    for cell, word, bg, tx in MEMORY_LABELS:
        w, h, _, _ = sprite.canvas(cell)
        info, msg = paint.paint_rect(
            sprite, cell, rect=(5, 5, w - 5, h - 5), lines=[word],
            font="3x5", scale=2, gap=1, bg_i=bg, text_i=tx, outline=False)
        print(f"  memory_i cell {cell}: {word} {msg}")
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == 'memory_i.ncgr'),
                      sprite.to_bytes())

    # ---- the diary's month / week view discs ----
    # the week label layer starts at x=0, but its white patch only covers the
    # left 32 px while the shared body word reaches x=38; nudge the layer 7 px
    # right (same width, in-place OAM edit) so it hides the whole month word
    ncer = bytearray(rom.files[lut['diary_i3.ncer']])
    probe = patch_art.SpriteSet(bytes(ncer),
                                bytes(rom.files[lut['diary_i3.ncgr']]),
                                bytes(rom.files[lut['diary_i3.nclr']]))
    for cell in (2, 3):
        o = probe.ncer.oam_base + probe.ncer.cells[cell]['offset'] + 2
        w1 = ncer[o] | (ncer[o + 1] << 8)
        w1 = (w1 & ~0x1FF) | 7
        ncer[o] = w1 & 0xFF
        ncer[o + 1] = w1 >> 8
    sprite = patch_art.SpriteSet(bytes(ncer),
                                 bytes(rom.files[lut['diary_i3.ncgr']]),
                                 bytes(rom.files[lut['diary_i3.nclr']]))
    for cell, word, tx in DIARY_VIEWS:
        # the kana run right up to the ring, so a plain disc wipe leaves their
        # tails on the rim; clear the interior, rebuild the ring radially from
        # its clean top scan, then centre the word
        w, h, idx, ref = sprite.canvas(cell, front_first=True)
        cx, cy = w // 2, h // 2
        for y in range(h):
            for x in range(w):
                if (x - cx) ** 2 + (y - cy) ** 2 <= 17 * 17:
                    idx[y][x] = 15 if cell == 0 else 12
        for y in range(h):
            for x in range(w):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if 17 < d <= 24:
                    sy = round(cy - d)
                    if 0 <= sy < h:
                        idx[y][x] = idx[sy][cx]
        m = paint.mask(word, "5x7", 1, 1)
        paint.blit(idx, m, cx - len(m[0]) // 2, cy - len(m) // 2, tx)
        sprite.commit(idx, ref, tiles=sprite.editable_tiles(cell))
        print(f"  diary_i3 cell {cell}: {word} at "
              f"{cx - len(m[0]) // 2},{cy - len(m) // 2}, ring rebuilt")
    # the week discs reuse the month body and cover its word with a 32x16
    # opaque label layer; only that layer may be written, or the month disc
    # would turn into a week disc too
    for cell, word, bg, tx in DIARY_BADGES:
        lyr = sprite.layer(cell)
        if lyr is None:
            raise SystemExit(f"diary_i3 cell {cell}: no week label layer")
        w, h, idx, ref = sprite.canvas(cell, front_first=True)
        o = lyr['obj']
        # fill the whole patch, not just its opaque pixels: transparent holes
        # in the layer would otherwise let the shared body word show through
        for y in range(o['y'], o['y'] + o['h']):
            for x in range(o['x'], o['x'] + o['w']):
                idx[y][x] = bg
        m = paint.mask(word, "5x7", 1, 1)
        ox = o['x'] + (o['w'] - len(m[0])) // 2
        oy = o['y'] + (o['h'] - len(m)) // 2
        paint.blit(idx, m, ox, oy, tx)
        sprite.commit(idx, ref, tiles=lyr['tiles'])
        print(f"  diary_i3 cell {cell}: {word} on the week layer at {ox},{oy}")
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == 'diary_i3.ncgr'),
                      sprite.to_bytes())
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == 'diary_i3.ncer'), bytes(ncer))

    # ---- the alarm screen's sound picker and set-time label ----
    # time_i's cells share their background tiles: cells 0/1 hold the pink pill,
    # the white sound field and the default sound, while cells 2-15 stack their
    # own 72x16 text layer (the only tiles they own) over that field.  So the
    # pill and the default word are painted once into the shared tiles, and
    # every other sound is written through its own layer's tiles only - writing
    # the field through a cell's whole tile set reached the shared background
    # and every row came out with the same word.
    sprite = patch_art.SpriteSet(bytes(rom.files[lut['time_i.ncer']]),
                                 bytes(rom.files[lut['time_i.ncgr']]),
                                 bytes(rom.files[lut['time_i.nclr']]))
    all_tiles = {ci: sprite.cell_tiles(ci)
                 for ci in range(len(sprite.ncer.cells))}
    info, msg = paint.paint_rect(
        sprite, 0, rect=(5, 5, 51, 24), lines=["SOUND"],
        font="3x5", scale=2, gap=1, bg_i=12, text_i=2, outline=False)
    print(f"  time_i cell 0: SOUND {msg}")
    info, msg = paint.paint_rect(
        sprite, 0, rect=(64, 8, 134, 24), lines=[ALARM_SOUNDS[0]],
        font="3x5", scale=2, gap=1, bg_i=15, text_i=2, outline=False)
    print(f"  time_i cell 0: {ALARM_SOUNDS[0]} {msg}")
    info, msg = paint.paint_rect(
        sprite, 1, rect=(8, 6, 80, 26), lines=[ALARM_SOUNDS[0]],
        font="3x5", scale=2, gap=1, bg_i=12, text_i=1, outline=False)
    print(f"  time_i cell 1: {ALARM_SOUNDS[0]} {msg}")

    def own_label(cell, word, bg, ink):
        """Paint one sound into the cell's own stacked text layer."""
        w, h, idx, ref = sprite.canvas(cell, front_first=True)
        others = set()
        for ci2, tiles in all_tiles.items():
            if ci2 != cell:
                others |= tiles
        owned = all_tiles[cell] - others
        if not owned:
            raise SystemExit(f"time_i cell {cell}: no tiles of its own")
        objs = sprite.objects(cell)
        minx = min(o['x'] for o in objs)
        miny = min(o['y'] for o in objs)
        lyr = [o for o in objs if sprite._tiles_of([o]) <= owned]
        x0 = min(o['x'] for o in lyr) - minx
        x1 = max(o['x'] + o['w'] for o in lyr) - minx
        y0 = min(o['y'] for o in lyr) - miny
        y1 = max(o['y'] + o['h'] for o in lyr) - miny
        # erase only what the layer itself draws: the field underneath is shared
        for y in range(y0, y1):
            for x in range(x0, x1):
                if any(ti in owned and sprite.tiles[ti][sy * 8 + sx]
                       for ti, sx, sy in ref[y][x]):
                    idx[y][x] = bg
        m = paint.mask(word, "3x5", 2, 1)
        if len(m[0]) > x1 - x0:
            raise SystemExit(f"time_i cell {cell}: {word!r} is {len(m[0])} px, "
                             f"the label is {x1 - x0} px")
        paint.blit(idx, m, x0 + (x1 - x0 - len(m[0])) // 2,
                   y0 + (y1 - y0 - len(m)) // 2, ink)
        sprite.commit(idx, ref, tiles=owned)
        return owned, (x0, y0, x1, y1)

    for k, word in enumerate(ALARM_SOUNDS[1:], start=1):
        for cell in (2 * k, 2 * k + 1):
            even = cell % 2 == 0
            owned, box = own_label(cell, word, 15 if even else 12,
                                  2 if even else 1)
            print(f"  time_i cell {cell}: {word} in {box}, {len(owned)} tiles")

    info, msg = paint.paint_rect(
        sprite, 16, rect=(6, 8, 151, 25), lines=[ALARM_LABEL],
        font="3x7", scale=2, gap=1, bg_i=15, text_i=2, outline=False)
    print(f"  time_i cell 16: {ALARM_LABEL} {msg}")
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == 'time_i.ncgr'),
                      sprite.to_bytes())
    return 0


# --- the favourite-category picker (background art) -----------------------
# prof_10 is the 3 x 7 table the favourite rows open: every category name is
# baked as blue kana on a white / pink cell.  The words are found as connected
# blue blobs and grouped into rows, so no grid geometry is assumed.
FAV_WORDS = [
    "SPORTS", "SUBJECT", "FASHION",
    "TV SHOW", "BOYS", "ACCESSORY",
    "MOVIES", "GIRLS", "BRAND",
    "MANGA", "TEACHER", "GAMES",
    "FOOD", "STAR", "CHARACTER",
    "DRINK", "ARTIST", "ANIMAL",
    "BOOK", "ATHLETE", "INSECT",
]
# kept in step with FAV_VALUES: the row prints the same word, and it has to fit
FAV_WORDS[5] = "JEWELRY"
FAV_WORDS[14] = "CHARA"
FAV_TAB = "FAVORITE"


def _blit_rgb(px, m, ox, oy, colour):
    for y in range(len(m)):
        for x in range(len(m[0])):
            if m[y][x]:
                px[ox + x, oy + y] = colour


def paint_fav_table(rom, lut):
    """Repaint the favourite picker's category cells."""
    old_view = patch_bg.VIEW
    patch_bg.VIEW = (256, 192)
    try:
        screen = bg_image.load_screen(rom, 'prof_10')
        im = screen.image_rgb()
        px = im.load()
        W, H = im.size
        TEXT = (41, 148, 246)
        PILL = (123, 205, 246)

        def is_text(c):
            return sum((a - b) ** 2 for a, b in zip(c, TEXT)) < 70 ** 2

        # the letters are anti-aliased, so the words are found by row and then
        # split at the two widest gaps in each row, not by connected blobs
        all_pts = [(x, y) for y in range(12, 155) for x in range(8, 246)
                   if is_text(px[x, y])]
        # the table's own grid lines are this same blue: a column or row that is
        # mostly blue is a line, not lettering
        col_n = collections.Counter(p[0] for p in all_pts)
        row_n = collections.Counter(p[1] for p in all_pts)
        line_cols = {c for c, n in col_n.items() if n >= 100}
        line_rows = {r for r, n in row_n.items() if n >= 100}
        pts = [p for p in all_pts
               if p[0] not in line_cols and p[1] not in line_rows]
        bands = []
        for y in sorted({p[1] for p in pts}):
            if bands and y - bands[-1][1] <= 6:
                bands[-1][1] = y
            else:
                bands.append([y, y])
        boxes = []
        for by0, by1 in bands:
            row = [p for p in pts if by0 <= p[1] <= by1]
            xs = sorted({p[0] for p in row})
            gaps = sorted(((xs[i + 1] - xs[i], i) for i in range(len(xs) - 1)),
                          reverse=True)[:2]
            cuts = sorted(i for size, i in gaps if size >= 8)
            pieces, start = [], 0
            for i in cuts:
                pieces.append((xs[start], xs[i]))
                start = i + 1
            pieces.append((xs[start], xs[-1]))
            for px0, px1 in pieces:
                ys = [p[1] for p in row if px0 <= p[0] <= px1]
                boxes.append([px0, min(ys), px1, max(ys)])
        if len(bands) != 7:
            raise SystemExit(f"prof_10: {len(bands)} text rows, expected 7")
        boxes.sort(key=lambda b: (round((b[1] + b[3]) / 2 / 20), b[0]))
        if len(boxes) != len(FAV_WORDS):
            raise SystemExit(f"prof_10: found {len(boxes)} category labels, "
                             f"expected {len(FAV_WORDS)}")

        # the cells are a grid, so each word is drawn at its column's centre
        # rather than at its own ink's centre (a one-glyph word is narrow)
        cols_c = [sorted(b[0] + b[2] for k, b in enumerate(boxes) if k % 3 == c)
                  [3] // 2 for c in range(3)]
        rows_c = [sorted(b[1] + b[3] for k, b in enumerate(boxes)
                         if k // 3 == r)[1] // 2 for r in range(7)]

        def d2(a, b):
            return sum((p - q) ** 2 for p, q in zip(a, b))

        for k, ((bx0, by0, bx1, by1), word) in enumerate(zip(boxes, FAV_WORDS)):
            ex0, ey0 = max(0, bx0 - 4), max(0, by0 - 4)
            ex1, ey1 = min(W - 1, bx1 + 4), min(H - 1, by1 + 4)
            hist = collections.Counter(px[x, y] for y in range(ey0, ey1 + 1)
                                       for x in range(ex0, ex1 + 1))
            bg = hist.most_common(1)[0][0]
            if bg == TEXT:
                bg = hist.most_common(2)[1][0]
            for y in range(ey0, ey1 + 1):
                for x in range(ex0, ex1 + 1):
                    if x in line_cols or y in line_rows:
                        continue          # the cell's blue grid line
                    c = px[x, y]
                    # the kana are anti-aliased: anything closer to the ink than
                    # to the cell's own background goes, and so does the pale
                    # blue fringe that is closer to neither (the cells are white
                    # or pink, so a blue cast means old lettering)
                    if d2(c, TEXT) < d2(c, bg) or (c[2] - c[0] > 15 and c != bg):
                        px[x, y] = bg
            m = paint.mask(word, "3x7", 2, 1)
            if len(m[0]) > 74:
                m = paint.mask(word, "3x7", 1, 1)
            ox = cols_c[k % 3] - len(m[0]) // 2
            oy = rows_c[k // 3] - len(m) // 2
            _blit_rgb(px, m, ox, oy, TEXT)
            print(f"  prof_10 {word:10s} at {ox},{oy}")

        # the すきなこと tab under the table: white kana on the blue pill
        pill = [(x, y) for y in range(155, H) for x in range(W)
                if sum((a - b) ** 2 for a, b in
                       zip(px[x, y], PILL)) < 12 ** 2]
        if not pill:
            raise SystemExit("prof_10: the category tab was not found")
        px0, py0 = min(p[0] for p in pill), min(p[1] for p in pill)
        px1, py1 = max(p[0] for p in pill), max(p[1] for p in pill)
        # flatten the pill's interior: the old white kana, its fringe and the
        # shading between them all go, while the darker outline (drawn in the
        # grid's own ink blue) stops the flood
        start = min(pill, key=lambda p: (p[0] - (px0 + px1) // 2) ** 2
                    + (p[1] - (py0 + py1) // 2) ** 2)
        stack, region = [start], set()
        while stack:
            x, y = stack.pop()
            if (x, y) in region or not (px0 <= x <= px1 and py0 <= y <= py1):
                continue
            c = px[x, y]
            if c[2] < 240 or c[0] > 215:
                continue          # not the pill: green, white cell, pink cell
            region.add((x, y))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                stack.append((x + dx, y + dy))
        # scanline fill between the pill's outline: the old kana (white, so not
        # part of the bluish region) are simply painted over
        rows = collections.defaultdict(list)
        for x, y in region:
            rows[y].append(x)
        for y, xs in rows.items():
            for x in range(min(xs) + 2, max(xs) - 1):
                px[x, y] = PILL
        m = paint.mask(FAV_TAB, "3x7", 2, 1)
        ox = (px0 + px1) // 2 - len(m[0]) // 2
        oy = (py0 + py1) // 2 - len(m) // 2
        _blit_rgb(px, m, ox, oy, (255, 255, 255))
        print(f"  prof_10 tab {FAV_TAB} at {ox},{oy}")

        written, far, snapped, merged_n = screen.apply_image(im)
        if far:
            raise SystemExit(f"prof_10: {far} pixels are colours this screen "
                             f"cannot show: {screen.far_at[:8]}")
        print(f"  prof_10 image: {written} pixels changed"
              + (f", {merged_n} merged" if merged_n else ""))
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == 'prof_10.ncgr'),
                          screen.to_bytes())
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == 'prof_10.nscr'),
                          screen.nscr_bytes())
    finally:
        patch_bg.VIEW = old_view
    return 0


def pal_bg(ci, sprite, pal):
    """The panel's fill colour: the most common colour in the cell."""
    w, h, idx, _ = sprite.canvas(ci)
    counts = collections.Counter(idx[y][x] for y in range(COMMU_PANEL_Y0, h)
                                 for x in range(w) if idx[y][x])
    return pal[counts.most_common(1)[0][0]]


def _help_ink(rgb):
    """True for the help rows' label colour (90,90,255) and its neighbours."""
    return abs(rgb[0] - HELP_INK[0]) < 40 and abs(rgb[1] - HELP_INK[1]) < 40 \
        and rgb[2] > 200


def paint_help_menu(rom):
    """Repaint the 25 help-menu rows with their English labels.

    The screen is a tall scroll map, so the view is widened to the whole map
    before the picture is read and written back; apply_image() then re-pools the
    tile map, which is what lets every row change at once.
    """
    old_view = patch_bg.VIEW
    patch_bg.VIEW = (256, 800)
    try:
        screen = bg_image.load_screen(rom, 'helpmenu')
        im = screen.image_rgb()
        px = im.load()
        w, h = im.size
        # Every 8x8 cell is drawn with its own palette bank, and the banks do not
        # all hold the same white - a colour written for one bank snapped to the
        # transparent index in another and let the stripes show through.  So both
        # the fill and the ink colour are taken per cell, out of that cell's own
        # bank: the fill is the colour already there, the ink the bank's closest
        # match to the label blue.
        fill_col, ink_col, has_ink = {}, {}, {}
        for ty in range(h // 8):
            for tx in range(w // 8):
                e = screen.entry(tx, ty)
                if e is None:
                    continue
                cell = [(tx * 8 + sx, ty * 8 + sy)
                        for sy in range(8) for sx in range(8)]
                cnt = collections.Counter(px[c] for c in cell)
                fill_col[(tx, ty)] = cnt.most_common(1)[0][0]
                try:
                    pal = screen.palette((e >> 12) & 0xF)
                except ValueError:
                    continue
                near = min(pal, key=lambda c: sum((c[k] - HELP_INK[k]) ** 2
                                                  for k in range(3)))
                # Some banks hold no blue at all; the nearest colour there is a
                # bright cyan, which made those letters stand out.  Fall back to
                # the bank's darkest colour, which reads as text.
                if sum((near[k] - HELP_INK[k]) ** 2 for k in range(3)) > 120 * 120:
                    near = min(pal, key=lambda c: sum(c))
                ink_col[(tx, ty)] = near
                has_ink[(tx, ty)] = True
        stride = screen.map.width // 8

        def ink_of(bank):
            pal = screen.palette(bank)
            return min(pal, key=lambda c: sum((c[k] - HELP_INK[k]) ** 2
                                              for k in range(3)))

        for i, label in enumerate(HELP_MENU):
            y0 = HELP_ROW_Y0 + i * HELP_ROW_H
            # Parts of a row are drawn with palette banks that hold no blue at
            # all (the background's), so text landing there came out cyan or
            # pale.  The two cell rows that lie wholly inside the pill only ever
            # hold its fill and our label, so they are all switched to the bank
            # the row's own kana used: the one bank that certainly has the ink.
            for ty in ((y0 + 8) // 8, (y0 + 16) // 8):
                good = (screen.entry(8, ty) >> 12) & 0xF
                for tx in range(3, 27):
                    e = screen.entry(tx, ty)
                    screen.map.entries[ty * stride + tx] = \
                        (good << 12) | (e & 0x0FFF)
                    pal = screen.palette(good)
                    ink_col[(tx, ty)] = ink_of(good)
                    # the fill must come from the new bank as well, or the erase
                    # colour is snapped and leaves a pale ghost of the old kana
                    fill_col[(tx, ty)] = min(
                        pal, key=lambda c: sum((c[k] - fill_col[(tx, ty)][k]) ** 2
                                               for k in range(3)))
            # x starts at 8, not 20: the Japanese numbering sat at x = 8, and
            # the part left of 20 stayed behind as a stray "1" from row 10 on.
            for y in range(y0 + 6, y0 + 23):
                for x in range(8, 233):
                    px[x, y] = fill_col[(x // 8, y // 8)]
            m = paint.mask(label, font="3x7", scale=2, gap=1)
            if len(m[0]) > 220:
                raise SystemExit(f"help row {i + 1} is {len(m[0])} px wide, too long")
            # 8 px per glyph at this size, so starting on an 8 px boundary puts
            # every character inside one 8x8 cell: the same letter then reuses
            # one tile across all 25 rows, which is what keeps the picture
            # inside the screen's fixed tile pool.
            ox = 24
            oy = y0 + (HELP_ROW_H - len(m)) // 2
            for yy, rowm in enumerate(m):
                for xx, on in enumerate(rowm):
                    if not on:
                        continue
                    cell = ((ox + xx) // 8, (oy + yy) // 8)
                    if cell in has_ink:
                        px[ox + xx, oy + yy] = ink_col[cell]
        written, far, snapped, merged = screen.apply_image(im, snap=True)
        print(f"  helpmenu: {written} pixels changed, {snapped} snapped, "
              f"{merged} merged, {far} far")
        # read the screen back and keep a picture of it for inspection
        back = bg_image.load_screen(rom, 'helpmenu')
        back.nscr_data = bytearray(screen.nscr_bytes())
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == 'helpmenu.ncgr'),
                          screen.to_bytes())
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == 'helpmenu.nscr'),
                          screen.nscr_bytes())
        screen.image_rgb().save(os.path.join(ROOT, 'work', 'out',
                                             'helpmenu_after.png'))
    finally:
        patch_bg.VIEW = old_view


# --- diary menu buttons and the item-menu header (sprite art) --------------
# diary_i3 is the diary corner's three 152x48 pills plus the yes/no pair and
# the share / private / comment / rewrite buttons, each in a white and a pink
# press state.  diary_i4 is the 80x40 title bar (title, page 1, page 2, share,
# done, yes, no).  Their kana lives on tiles only that cell uses, so the paint
# goes through a mask of those tiles and no sibling button is touched.
# shop_i is the item menu's 216x32 "アイテムメニュー" plate.
DIARY_PILLS = [
    # (set, cell, word, fill, ink, font, group, rect, prefix)
    # にっきをかく is one 112x24 label block the cells 4/6/14 share; each of the
    # other two buttons covers its last two kana with a label of its own.  The
    # block carries a common DIARY prefix so all three buttons agree.
    ("diary_i3", 4, "WRITE", 15, 6, "3x7", (4, 6, 14), (16, 8, 128, 32), True),
    ("diary_i3", 6, "READ", 15, 6, "3x7", (4, 6, 14), None, False),
    ("diary_i3", 14, "ERASE", 15, 6, "3x7", (4, 6, 14), None, False),
    # the pink pressed copies share the same layout one band lower
    ("diary_i3", 5, "WRITE", 12, 15, "3x7", (5, 7, 15), (16, 16, 128, 40), True),
    ("diary_i3", 7, "READ", 12, 15, "3x7", (5, 7, 15), None, False),
    ("diary_i3", 15, "ERASE", 12, 15, "3x7", (5, 7, 15), None, False),
    ("diary_i3", 8, "YES", 15, 6, "5x7", None, None, False),
    ("diary_i3", 9, "YES", 12, 15, "5x7", None, None, False),
    ("diary_i3", 10, "NO", 15, 6, "5x7", None, None, False),
    ("diary_i3", 11, "NO", 12, 15, "5x7", None, None, False),
    ("diary_i3", 16, "PUBLIC", 15, 6, "3x7", None, None, False),
    ("diary_i3", 17, "PUBLIC", 12, 15, "3x7", None, None, False),
    ("diary_i3", 18, "PRIVATE", 15, 6, "3x7", None, None, False),
    ("diary_i3", 19, "PRIVATE", 12, 15, "3x7", None, None, False),
    ("diary_i3", 20, "COMMENTS", 15, 6, "3x7", None, None, False),
    ("diary_i3", 21, "COMMENTS", 12, 15, "3x7", None, None, False),
    ("diary_i3", 22, "REWRITE", 15, 6, "3x7", None, None, False),
    ("diary_i3", 23, "REWRITE", 12, 15, "3x7", None, None, False),
    # the 80x40 title bar: every cell owns the tiles its word sits in
    ("diary_i4", 0, "TITLE", 15, 6, "3x7", None, None, False),
    ("diary_i4", 1, "TITLE", 12, 15, "3x7", None, None, False),
    ("diary_i4", 2, "PAGE 1", 15, 6, "3x7", None, None, False),
    ("diary_i4", 3, "PAGE 1", 12, 15, "3x7", None, None, False),
    ("diary_i4", 4, "PAGE 2", 15, 6, "3x7", None, None, False),
    ("diary_i4", 5, "PAGE 2", 12, 15, "3x7", None, None, False),
    ("diary_i4", 6, "SHARE?", 15, 6, "3x7", None, None, False),
    ("diary_i4", 7, "SHARE?", 12, 15, "3x7", None, None, False),
    ("diary_i4", 8, "DONE", 15, 6, "3x7", None, None, False),
    ("diary_i4", 9, "DONE", 12, 15, "3x7", None, None, False),
    ("diary_i4", 10, "YES", 15, 6, "3x7", None, None, False),
    ("diary_i4", 11, "YES", 12, 15, "3x7", None, None, False),
    ("diary_i4", 12, "NO", 15, 6, "3x7", None, None, False),
    ("diary_i4", 13, "NO", 12, 15, "3x7", None, None, False),
    # diary_i2 is the drawing screen's tool pair: 40x32 blue pills (and their
    # 40x24 orange twins) reading けす / かく.  A trailing 10th field is the
    # mask scale; these are 40 px wide, so they use the 5x7 font at 1x.
    ("diary_i2", 1, "ERASE", 13, 3, "5x7", None, (4, 8, 36, 24), False, 1),
    ("diary_i2", 3, "DRAW", 13, 3, "5x7", None, (4, 8, 36, 24), False, 1),
    ("diary_i2", 2, "ERASE", 14, 5, "5x7", None, (5, 3, 36, 18), False, 1),
    ("diary_i2", 4, "DRAW", 14, 5, "5x7", None, (5, 3, 36, 18), False, 1),
]


def paint_diary_art(rom, lut):
    """Repaint the diary menu's buttons and the item-menu header."""
    bad = 0
    jobs = collections.defaultdict(list)
    for entry in DIARY_PILLS:
        base, cell, word, fill, ink, font, group, rect, prefix = entry[:9]
        scale = entry[9] if len(entry) > 9 else 2
        jobs[base].append((cell, word, fill, ink, font, group, rect, prefix,
                           scale))
    for base, entries in jobs.items():
        k = base.lower()
        sprite = patch_art.SpriteSet(bytes(rom.files[lut[k + '.ncer']]),
                                     bytes(rom.files[lut[k + '.ncgr']]),
                                     bytes(rom.files[lut[k + '.nclr']]))
        owners = collections.defaultdict(set)
        for ci in range(len(sprite.ncer.cells)):
            for t in sprite.cell_tiles(ci):
                owners[t].add(ci)
        before = {ci: [row[:] for row in sprite.canvas(ci, front_first=True)[2]]
                  for ci in range(len(sprite.ncer.cells))}
        for cell, word, fill, ink, font, group, rect, prefix, scale in entries:
            ctiles = sprite.cell_tiles(cell)
            private = {t for t in ctiles if owners[t] == {cell}}
            block = set()
            if group:
                block = {t for t, o in owners.items()
                         if o and o <= set(group) and len(o) > 1}
            if rect is None:
                objs = [o for o in sprite.objects(cell)
                        if sprite._tiles_of([o]) & private]
                if not objs:
                    print(f"  !! {base} cell {cell}: no label tiles of its own")
                    bad += 1
                    continue
                x0 = min(o['x'] for o in objs)
                y0 = min(o['y'] for o in objs)
                x1 = max(o['x'] + o['w'] for o in objs)
                y1 = max(o['y'] + o['h'] for o in objs)
            else:
                x0, y0, x1, y1 = rect
            tiles = block if (rect is not None and block) else private
            w, h, idx, ref = sprite.canvas(cell, front_first=True)
            own = [[any(t in tiles for (t, _, _) in rs) for rs in row]
                   for row in ref]
            for y in range(y0, y1):
                for x in range(x0, x1):
                    if own[y][x]:
                        idx[y][x] = fill
            m = paint.mask(word, font, scale, 1)
            if prefix:
                pm = paint.mask("DIARY", "5x7", 2, 1)
                paint.blit(idx, pm, x0 + 4, y0 + (y1 - y0 - len(pm)) // 2, ink)
                ox = x0 + 72 + (40 - len(m[0])) // 2
            else:
                ox = x0 + (x1 - x0 - len(m[0])) // 2
            oy = y0 + (y1 - y0 - len(m)) // 2
            if ox < x0 or ox + len(m[0]) > x1:
                print(f"  !! {base} cell {cell}: {word!r} does not fit "
                      f"{x0}..{x1}")
                bad += 1
                continue
            paint.blit(idx, m, ox, oy, ink)
            sprite.commit(idx, ref, tiles=tiles, mask=own)
        wanted = {c for c, *_ in entries}
        for ci in range(len(sprite.ncer.cells)):
            if ci in wanted:
                continue
            if sprite.canvas(ci, front_first=True)[2] != before[ci]:
                print(f"  !! {base} cell {ci}: another button changed")
                bad += 1
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == k + '.ncgr'),
                          sprite.to_bytes())
        # keep a sheet of what every cell now draws
        sheet = Image.new('RGBA', (170 * 6, 56 * ((len(sprite.ncer.cells) + 5) // 6)),
                          (210, 210, 210, 255))
        for ci in range(len(sprite.ncer.cells)):
            cw, ch, cidx, _ = sprite.canvas(ci, front_first=True)
            im = sprite.image(cidx)
            bg = Image.new('RGBA', im.size, (210, 210, 210, 255))
            bg.alpha_composite(im)
            sheet.alpha_composite(bg, ((ci % 6) * 170, (ci // 6) * 56))
        sheet.save(os.path.join(ROOT, 'work', 'out', f'diary_{k}.png'))
        print(f"  {base}: repainted {len(entries)} button cells")
    # shop_i is the blue "アイテムショップ" plate and shop_i4 its pink
    # "アイテムメニュー" twin: the shop's header and the item menu's header
    for _base, _label in (("shop_i", "ITEM SHOP"), ("shop_i4", "ITEM MENU")):
        sprite = patch_art.SpriteSet(bytes(rom.files[lut[_base + '.ncer']]),
                                     bytes(rom.files[lut[_base + '.ncgr']]),
                                     bytes(rom.files[lut[_base + '.nclr']]))
        w, h, idx, ref = sprite.canvas(0)
        for y in range(2, 23):
            for x in range(18, 143):
                idx[y][x] = 15
        m = paint.mask(_label, "3x7", 2, 1)
        ox = 18 + (125 - len(m[0])) // 2
        paint.blit(idx, m, ox, 2 + (21 - len(m)) // 2, 5, 1)
        sprite.commit(idx, ref, tiles=sprite.cell_tiles(0))
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == _base + '.ncgr'),
                          sprite.to_bytes())
        print(f"  {_base}: {_label} header {len(m[0])}x{len(m)} at {ox},2")
    return bad



def rom_lookup(rom):
    lut = {}
    for i, n in enumerate(rom.filenames.files):
        lut.setdefault(n.lower(), i)
    return lut


def save_render(sprite, cell, prefix, tag):
    w, h, idx, ref = sprite.canvas(cell)
    im = sprite.image(idx)
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
    bg.alpha_composite(im)
    os.makedirs(os.path.dirname(prefix), exist_ok=True)
    bg.resize((w * 4, h * 4), Image.NEAREST).save(f"{prefix}_{cell}_{tag}.png")


def apply_cell(sprite, cell, spec):
    kw = dict(spec)
    kind = kw.pop('kind', 'rect')
    if kind == 'circle':
        info, msg = paint.paint_circle(sprite, cell, **kw)
    elif kind == 'overlay':
        info, msg = paint.paint_overlay(sprite, cell, **kw)
    else:
        info, msg = paint.paint_rect(sprite, cell, **kw)
    return f"{msg} {info}"


def main():
    # debug renders go here, and a fresh clone has no out/ directory yet
    os.makedirs(os.path.join(ROOT, 'work', 'out'), exist_ok=True)
    original = open(os.path.join(ROOT, IT.ROM), 'rb').read()
    rom = ndspy.rom.NintendoDSRom(original)
    arm9 = bytearray(rom.arm9)
    lut = rom_lookup(rom)

    strings = IT.load_strings()
    doc = IT.load_en()

    # ---- lay out all text after .bss, intro first then the dialog ----------
    blob = bytearray()
    placed = {}
    for sid in strings:
        placed[sid] = IT.BSS_END + len(blob)
        blob += IT.encode(doc[sid]["en"]) + b"\x00"
        while len(blob) % 4:
            blob.append(0)
    dialog_at = IT.BSS_END + len(blob)
    blob += IT.encode(DIALOG_EN) + b"\x00"
    while len(blob) % 4:
        blob.append(0)

    level_at = {}
    for off, jp, en in LEVELS:
        if len(en) > 11:
            sys.exit(f"rank {en!r} is {len(en)} letters, the card line fits 11")
        level_at[off] = IT.BSS_END + len(blob)
        blob += IT.encode(en) + b"\x00"
        while len(blob) % 4:
            blob.append(0)

    # the speech bubbles word-wrap at 12 characters, so a longer line gets its
    # tail pushed onto a line of its own
    for ptr, off, jp, en in BUBBLES:
        for line in en.split("\n"):
            if len(line) > 12:
                sys.exit(f"bubble 0x{off:X}: {line!r} is {len(line)} chars, "
                         f"the bubble wraps at 12")

    bubble_at = {}
    for ptr, off, jp, en in BUBBLES:
        bubble_at[ptr] = IT.BSS_END + len(blob)
        blob += IT.encode(en) + b"\x00"
        while len(blob) % 4:
            blob.append(0)

    for ptr, off, jp, en in ZODIAC:
        if len(en) > 7:
            sys.exit(f"zodiac {en!r} is {len(en)} letters, the field fits 7")
    zodiac_at = {}
    for ptr, off, jp, en in ZODIAC:
        zodiac_at[ptr] = IT.BSS_END + len(blob)
        blob += IT.encode(en) + b"\x00"
        while len(blob) % 4:
            blob.append(0)

    for ptr, off, jp, en in FAV_VALUES:
        if len(en) > 7:
            sys.exit(f"favourite {en!r} is {len(en)} letters, the row fits 7")
    fav_at = {}
    for ptr, off, jp, en in FAV_VALUES:
        fav_at[ptr] = IT.BSS_END + len(blob)
        blob += IT.encode(en) + b"\x00"
        while len(blob) % 4:
            blob.append(0)

    # item names, display names and descriptions: rewritten through the record
    # fields, which are checked against the icon name each record starts with
    item_at = []
    for i, (icon, name, disp, desc) in enumerate(ITEMS):
        rec = ITEM_TABLE + i * ITEM_STRIDE
        p = struct.unpack_from("<I", arm9, rec)[0]
        off = p - 0x02000000
        if off < 0 or arm9[off:off + len(icon) + 1] != icon.encode("ascii") + b"\x00":
            sys.exit(f"item record {i} at 0x{rec:X} does not start with "
                     f"{icon!r} (found 0x{p:08X})")
        for k, text in enumerate((name, disp, desc)):
            limit = (13, 8, 8)[k]
            for line in text.split("\n"):
                if len(line) > limit:
                    sys.exit(f"item {icon} {text!r}: {line!r} is "
                             f"{len(line)} wide, the field fits {limit}")
            addr = IT.BSS_END + len(blob)
            blob += IT.encode(text) + b"\x00"
            while len(blob) % 4:
                blob.append(0)
            item_at.append((rec + 4 + k * 4, addr, text))

    place_off = IT.BSS_END - 0x02000000
    if len(arm9) > place_off:
        sys.exit("ARM9 image already extends past the placement address")
    arm9 = arm9 + b"\x00" * (place_off - len(arm9)) + blob

    for sid, s in strings.items():
        rel = s["pointer_at"] - IT.ARM9_ROM_BASE
        arm9[rel:rel + 4] = struct.pack("<I", placed[sid])

    rel = DIALOG_PTR_ARM9 - 0x02000000
    word = struct.unpack_from("<I", arm9, rel)[0]
    if word != DIALOG_STR_ARM9:
        sys.exit(f"dialog pointer at ARM9 0x{DIALOG_PTR_ARM9:X} is "
                 f"0x{word:08X}, expected 0x{DIALOG_STR_ARM9:08X}")
    arm9[rel:rel + 4] = struct.pack("<I", dialog_at)

    seen = set()
    for i in range(len(LEVELS)):
        slot = LEVEL_TABLE_ARM9 + i * 4
        word = struct.unpack_from("<I", arm9, slot)[0]
        if i == 0 and word != LEVEL_JP_RAM:
            sys.exit(f"level table entry 0 is 0x{word:08X}, expected "
                     f"0x{LEVEL_JP_RAM:08X}")
        off = word - 0x02000000
        if off not in level_at:
            sys.exit(f"rank table entry {i} points at 0x{word:08X}, "
                     f"which is not a known rank")
        seen.add(off)
        arm9[slot:slot + 4] = struct.pack("<I", level_at[off])
    if len(seen) != len(LEVELS):
        sys.exit("the rank table does not use every translated name")

    old = DATE_JP.encode("cp932")
    if arm9[DATE_ARM9:DATE_ARM9 + len(old)] != old:
        sys.exit("date format string moved")
    new = DATE_EN.encode("ascii")
    arm9[DATE_ARM9:DATE_ARM9 + len(old) + 1] = \
        new + b"\x00" * (len(old) + 1 - len(new))
    for off, name in WEEKDAY_ARM9:
        arm9[off:off + 4] = (name.encode("ascii") + b"\x00").ljust(4, b"\x00")

    for field, addr, text in item_at:
        arm9[field:field + 4] = struct.pack("<I", addr)

    for off, jp, en in (MONEY_DATES + SCHED_DATES + SCHED_NUMS
                         + MONEY_LABELS):
        old = jp.encode("cp932")
        if arm9[off:off + len(old)] != old:
            sys.exit(f"money text at 0x{off:X} moved")
        new = en.encode("ascii")
        if len(new) >= len(old) + 1:
            sys.exit(f"{en!r} needs {len(new) + 1} bytes, the slot at "
                     f"0x{off:X} is {len(old) + 1}")
        arm9[off:off + len(old) + 1] = new + b"\x00" * (len(old) + 1 - len(new))
        print(f"  money 0x{off:X}: {jp} -> {en}")

    # Every commu / help bubble: check the pointer still points at the Japanese
    # string it was found on, then point it at the relocated fullwidth English.
    for ptr, off, jp, en in BUBBLES:
        want = 0x02000000 + off
        got = struct.unpack_from("<I", arm9, ptr)[0]
        if got != want:
            sys.exit(f"bubble pointer at 0x{ptr:X} is 0x{got:08X}, "
                     f"expected 0x{want:08X}")
        old = jp.encode("cp932")
        if arm9[off:off + len(old) + 1] != old + b"\x00":
            sys.exit(f"bubble string at 0x{off:X} moved")
        arm9[ptr:ptr + 4] = struct.pack("<I", bubble_at[ptr])
        print(f"  bubble 0x{off:X}: {en.splitlines()[0]}")

    for ptr, off, jp, en in ZODIAC:
        want = 0x02000000 + off
        got = struct.unpack_from("<I", arm9, ptr)[0]
        if got != want:
            sys.exit(f"zodiac pointer at 0x{ptr:X} is 0x{got:08X}, "
                     f"expected 0x{want:08X}")
        old = jp.encode("cp932")
        if arm9[off:off + len(old) + 1] != old + b"\x00":
            sys.exit(f"zodiac name at 0x{off:X} moved")
        arm9[ptr:ptr + 4] = struct.pack("<I", zodiac_at[ptr])
        print(f"  zodiac 0x{off:X}: {jp} -> {en}")

    for ptr, off, jp, en in FAV_VALUES:
        want = 0x02000000 + off
        got = struct.unpack_from("<I", arm9, ptr)[0]
        if got != want:
            sys.exit(f"favourite pointer at 0x{ptr:X} is 0x{got:08X}, "
                     f"expected 0x{want:08X}")
        old = jp.encode("cp932")
        if arm9[off:off + len(old) + 1] != old + b"\x00":
            sys.exit(f"favourite name at 0x{off:X} moved")
        arm9[ptr:ptr + 4] = struct.pack("<I", fav_at[ptr])
        print(f"  favourite 0x{off:X}: {jp} -> {en}")

    for base, fields in PAL_TEXTS:
        for off, slot, jp, en in fields:
            INPLACE_TEXT.append((base + off, slot, jp, en))

    for off, slot, jp, en in INPLACE_TEXT:
        old = jp.encode("cp932")
        if arm9[off:off + len(old) + 1] != old + b"\x00":
            sys.exit(f"in-place text at 0x{off:X} moved")
        new = IT.encode(en)
        if len(new) + 1 > slot:
            sys.exit(f"{en!r} needs {len(new) + 1} bytes, slot at "
                     f"0x{off:X} has {slot}")
        arm9[off:off + slot] = new + b"\x00" * (slot - len(new))
        print(f"  in place 0x{off:X}: {jp} -> {en}")

    arena_base = (IT.BSS_END + len(blob) + 0xFF) & ~0xFF
    if arm9[IT.ARENA0_LITERAL:IT.ARENA0_LITERAL + 4] != struct.pack("<I", IT.BSS_END):
        sys.exit("arena 0 base literal moved")
    arm9[IT.ARENA0_LITERAL:IT.ARENA0_LITERAL + 4] = struct.pack("<I", arena_base)
    rom.arm9 = bytes(arm9)

    # ---- label art -------------------------------------------------------
    rendered = os.path.join(ROOT, 'work', 'strings_report', 'renders')
    os.makedirs(rendered, exist_ok=True)
    jobs = collections.defaultdict(list)
    for kind, base, cells, spec in RECTS:
        jobs[base].append((dict(kind=kind, **spec), cells))
    for base, cells, spec in CIRCLES:
        sp = dict(spec)
        kind = sp.pop('kind', 'circle')
        jobs[base].append((dict(kind=kind, **sp), cells))

    art_bad = 0
    for base, entries in jobs.items():
        key = base.lower()
        sprite = patch_art.SpriteSet(bytes(rom.files[lut[key + '.ncer']]),
                                     bytes(rom.files[lut[key + '.ncgr']]),
                                     bytes(rom.files[lut[key + '.nclr']]))
        orig_tiles = [list(t) for t in sprite.tiles]
        prefix = os.path.join(rendered, f"p_{base}")
        painted = set()
        for spec, cells in entries:
            # only art drawn over the title-screen picture needs a white halo
            spec.setdefault('outline', base in ('t_i_02', 'i_10', 'i_09'))
            for ci in cells:
                painted.add(ci)
                save_render(sprite, ci, prefix, 'before')
                msg = apply_cell(sprite, ci, spec)
                print(f"  {base} cell {ci}: {msg}")
                save_render(sprite, ci, prefix, 'after')
        # Shared-art audit: a cell nobody painted may only change through a body
        # it shares with a painted cell.  If its own label layer moved, a write
        # reached another label and the build is wrong.
        layers = sprite.layer_tiles()
        for ci in range(len(sprite.ncer.cells)):
            if ci in painted:
                continue
            changed = {t for t in sprite.cell_tiles(ci)
                       if sprite.tiles[t] != orig_tiles[t]}
            if changed & layers.get(ci, set()):
                print(f"  !! {base} cell {ci}: another cell's label art changed")
                art_bad += 1
            elif changed:
                print(f"  note {base} cell {ci}: shares painted body art")
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == key + '.ncgr'),
                          sprite.to_bytes())

    # ---- menu / home-screen pill labels ------------------------------------
    pill_jobs = collections.defaultdict(list)
    for base, cell, word, rect, bg, tx in PILLS:
        pill_jobs[base].append((cell, word, rect, bg, tx))
    # portal_i: erase only the rounded interior, then draw centred inside it
    sprite = patch_art.SpriteSet(bytes(rom.files[lut['portal_i.ncer']]),
                                 bytes(rom.files[lut['portal_i.ncgr']]),
                                 bytes(rom.files[lut['portal_i.nclr']]))
    for cell, word, fill, tx, ring in PORTAL_PILLS:
        info, msg = paint_pill(sprite, cell, word, fill, tx, ring)
        print(f"  portal_i cell {cell}: {word} {msg} {info}")
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == 'portal_i.ncgr'),
                      sprite.to_bytes())

    for base, entries in pill_jobs.items():
        key = base.lower()
        sprite = patch_art.SpriteSet(bytes(rom.files[lut[key + '.ncer']]),
                                     bytes(rom.files[lut[key + '.ncgr']]),
                                     bytes(rom.files[lut[key + '.nclr']]))
        for cell, word, rect, bg, tx in entries:
            info, msg = paint.paint_rect(sprite, cell, rect=rect, lines=[word],
                                         font="3x7", scale=2, gap=1,
                                         bg_i=bg, text_i=tx, outline=False)
            print(f"  {base} cell {cell}: {word} {msg} {info}")
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == key + '.ncgr'),
                          sprite.to_bytes())

    # ---- the commu status panel (repainted from a PNG) --------------------
    patch_commu_panel(rom, lut)

    # ---- the help menu's topic list ---------------------------------------
    paint_help_menu(rom)

    # ---- the Tools screen's button words and the pink banner --------------
    art_bad += paint_commu_pills(rom, lut)
    paint_note(rom, lut)

    # ---- the FRIENDS section ---------------------------------------------
    art_bad += paint_friends_header(rom, lut)
    art_bad += paint_connect_art(rom, lut)
    art_bad += paint_prof_buttons(rom, lut)
    art_bad += paint_prof_fields(rom, lut)
    art_bad += paint_signature(rom, lut)
    art_bad += paint_signature_buttons(rom, lut)
    art_bad += paint_fav_table(rom, lut)
    art_bad += paint_diary_art(rom, lut)

    # ---- the commu screen's stop button -----------------------------------
    sprite = patch_art.SpriteSet(bytes(rom.files[lut['commu_i.ncer']]),
                                 bytes(rom.files[lut['commu_i.ncgr']]),
                                 bytes(rom.files[lut['commu_i.nclr']]))
    painted_cells = {c for c, _, _ in STOP_PILLS}
    stop_before = {ci: [row[:] for row in sprite.canvas(ci, front_first=True)[2]]
                   for ci in range(len(sprite.ncer.cells))}
    for cell, fill, tx in STOP_PILLS:
        # Only the label layer's own pixels may be written: the pill body is the
        # same tiles the other three buttons use, so a plain canvas commit would
        # stamp STOP onto にっきをこうかい as well.
        # The word is spread over several OAMs (three 32x16 strips plus a short
        # one), so the label's tiles are every OAM that sits inside the text
        # band rather than just the single layer SpriteSet.layer() reports.
        band = [o for o in sprite.objects(cell)
                if o['y'] >= 14 and o['y'] + o['h'] <= 40]
        if not band:
            raise SystemExit(f"commu_i cell {cell}: no label band")
        text_tiles = sprite._tiles_of(band)
        w, h, idx, ref = sprite.canvas(cell, front_first=True)
        own = [[any(t in text_tiles for (t, _, _) in rs) for rs in row]
               for row in ref]
        # down to y 35: the kana carry a 1 px shadow row just under them
        x0, y0, x1, y1 = 26, 14, 152, 36
        for y in range(y0, y1):
            for x in range(x0, x1):
                if own[y][x]:
                    idx[y][x] = fill
        m = paint.mask("STOP", font="5x7", scale=2, gap=3)
        # centre on the pill itself, not on the erase window: that window stops
        # short of the border on one side only, which pushed the word right
        ox = (w - len(m[0])) // 2
        oy = (h - len(m)) // 2
        paint.blit(idx, m, ox, oy, tx)
        sprite.commit(idx, ref, tiles=text_tiles, mask=own)
        print(f"  commu_i cell {cell}: STOP {len(m[0])}x{len(m)} at {ox},{oy}")
    for ci in range(len(sprite.ncer.cells)):
        if ci in painted_cells:
            continue
        now = sprite.canvas(ci, front_first=True)[2]
        if now != stop_before[ci]:
            print(f"  !! commu_i cell {ci}: another button's art changed")
            art_bad += 1
    rom.setFileByName(next(n for n in rom.filenames.files
                           if n.lower() == 'commu_i.ncgr'),
                      sprite.to_bytes())

    # ---- labels baked into background screens ----------------------------
    bg_bad = 0
    bg_jobs = collections.defaultdict(list)
    for base, window, spec in BGS:
        bg_jobs[base].append((window, spec))
    for base, entries in bg_jobs.items():
        k = base.lower()
        screen = bg_image.load_screen(rom, base)
        for tx, ty in UNSHARE.get(base, ()):
            cell = ty * (screen.map.width // 8) + tx
            tid = screen.map.entries[cell] & 0x3FF
            uses = sum(1 for e in screen.map.entries if e & 0x3FF == tid)
            if uses < 2:
                print(f"  !! {base} cell {tx},{ty}: tile already private")
                bg_bad += 1
            else:
                print(f"  {base} cell {tx},{ty}: tile {tid:03X} used "
                      f"{uses}x -> cloned")
            screen.unshare_cell(tx, ty)
        for window, spec in entries:
            info, msg = paint.paint_rect(screen, window, **spec)
            print(f"  {base} bg {window}: {msg} {info}")
            w, h, idx, _ = screen.canvas(window)
            im = Image.new('RGBA', (w, h), (255, 255, 255, 255))
            cols = screen.nclr.palette(0, screen.bpp)
            for y in range(h):
                for x in range(w):
                    if idx[y][x]:
                        im.putpixel((x, y), cols[idx[y][x]] + (255,))
            im.resize((w * 4, h * 4), Image.NEAREST).save(
                os.path.join(rendered, f"bg_{base}_{window[0]}_{window[1]}.png"))
        # A screen shares tiles between cells: prove the paint stayed inside the
        # windows it was asked to change and did not leak into another button.
        W, H, after, _ = screen.canvas((0, 0, screen.map.width, screen.map.height))
        orig = bg_image.load_screen(rom, base)
        _, _, before, _ = orig.canvas((0, 0, screen.map.width, screen.map.height))
        leaked = [(x, y) for y in range(H) for x in range(W)
                  if after[y][x] != before[y][x]
                  and not any(x0 <= x < x0 + ww and y0 <= y < y0 + hh
                              for (x0, y0, ww, hh), _ in entries)]
        if leaked:
            print(f"  !! {base}: {len(leaked)} pixels changed outside the "
                  f"window, e.g. {leaked[:6]}")
            bg_bad += 1
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == k + '.ncgr'),
                          screen.to_bytes())
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == k + '.nscr'),
                          screen.nscr_bytes())

    # ---- background screens painted from an editable PNG ------------------
    for base in BG_IMAGES:
        path = bg_image.png_path(base)
        if not os.path.exists(path):
            print(f"  {base}: no {os.path.basename(path)}, left as is")
            continue
        k = base.lower()
        screen = bg_image.load_screen(rom, base)
        try:
            written, snapped, merged, rebuilt = bg_image.apply_png(
                screen, path, base in bg_image.SNAP)
        except (OSError, ValueError) as exc:
            print(f"  !! {base}: {os.path.basename(path)} {exc}")
            bg_bad += 1
            continue
        print(f"  {base} image: {written} pixels changed"
              + (f", {snapped} snapped" if snapped else "")
              + (f", {merged} merged" if merged else "")
              + (f", {rebuilt} cells rebuilt" if rebuilt else ""))
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == k + '.ncgr'),
                          screen.to_bytes())
        # a cell split off a shared tile points its map entry at the copy
        rom.setFileByName(next(n for n in rom.filenames.files
                               if n.lower() == k + '.nscr'),
                          screen.nscr_bytes())

    # ---- the diary's stamp picker, painted one PNG per stamp --------------
    # emoji01 holds the ten kana stamps as background tiles; stamp_sheet.py
    # exports them at 8x and composes the painted ones back here.
    try:
        counts = stamp_sheet.apply(rom)
    except (OSError, ValueError) as exc:
        print(f"  !! emoji01 stamps: {exc}")
        bg_bad += 1
    else:
        if counts is None:
            print("  emoji01 stamps: no PNGs in images_to_translate/stamps, "
                  "left as is")
        else:
            written, snapped, merged, rebuilt, offp, off_colours = counts
            print(f"  emoji01 stamps: {written} pixels changed"
                  + (f", {snapped} snapped" if snapped else "")
                  + (f", {merged} merged" if merged else "")
                  + (f", {rebuilt} cells rebuilt" if rebuilt else ""))
            if offp:
                worst = ", ".join(f"#{r:02X}{g:02X}{b:02X} x{n}"
                                  for (r, g, b), n in off_colours)
                print(f"  !! emoji01 stamps: {offp} painted pixels are not in "
                      f"their tile's palette bank ({worst}); they will come "
                      f"out as the nearest colour there - pick from "
                      f"images_to_translate/stamps/palette.png")

    # ---- the canned friend text (commentNN.csv) ---------------------------
    # Every entry is rewritten in place with the same byte width, so the
    # files keep their sizes; entries without a translation stay Japanese.
    import comment_csv
    try:
        comment_csv.apply(rom, lut)
    except (OSError, ValueError) as exc:
        print(f"  !! comments: {exc}")
        bg_bad += 1

    out = rom.save()
    if len(out) < IT.ROM_SIZE:
        out += b"\xff" * (IT.ROM_SIZE - len(out))
    out_path = os.path.join(ROOT, IT.OUT_ROM_DIR, OUT_NAME)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'wb') as f:
        f.write(out)
    print(f"\nwrote {out_path} ({len(out):,} bytes)")

    # ---- verify ----------------------------------------------------------
    check = ndspy.rom.NintendoDSRom(open(out_path, 'rb').read())
    orig = ndspy.rom.NintendoDSRom(original)
    bad = 0
    for sid, s in strings.items():
        off = s["pointer_at"] - IT.ARM9_ROM_BASE
        addr = struct.unpack_from("<I", check.arm9, off)[0]
        raw = check.arm9[addr - 0x02000000:].split(b"\x00")[0]
        if addr != placed[sid] or raw != IT.encode(doc[sid]["en"]):
            print(f"  !! {sid} does not read back")
            bad += 1
    addr = struct.unpack_from("<I", check.arm9, rel)[0]
    raw = check.arm9[addr - 0x02000000:].split(b"\x00")[0]
    if addr != dialog_at or raw != IT.encode(DIALOG_EN):
        print("  !! dialog does not read back")
        bad += 1
    else:
        print(f"dialog: {len(raw)}B at RAM 0x{addr:08X}")
        print("   " + raw.decode('cp932').replace("\n", " / "))
    rank_en = {level_at[off]: en for off, jp, en in LEVELS}
    for i in range(len(LEVELS)):
        addr = struct.unpack_from("<I", check.arm9,
                                  LEVEL_TABLE_ARM9 + i * 4)[0]
        raw = check.arm9[addr - 0x02000000:].split(b"\x00")[0]
        if addr not in rank_en or raw != IT.encode(rank_en[addr]):
            print(f"  !! rank table entry {i} does not read back")
            bad += 1
    print(f"ranks: {len(LEVELS)} fullwidth names in the text block")
    raw = check.arm9[DATE_ARM9:].split(b"\x00")[0]
    if raw != DATE_EN.encode("ascii"):
        print("  !! date format does not read back")
        bad += 1
    else:
        print(f"date line: {raw.decode('ascii')}")
    for ptr, off, jp, en in BUBBLES:
        addr = struct.unpack_from("<I", check.arm9, ptr)[0]
        want = IT.encode(en)
        goto = addr - 0x02000000
        if addr != bubble_at[ptr] or check.arm9[goto:goto + len(want)] != want:
            print(f"  !! bubble 0x{off:X} does not read back")
            bad += 1
    for off, name in WEEKDAY_ARM9:
        want = (name.encode("ascii") + b"\x00").ljust(4, b"\x00")
        if check.arm9[off:off + 4] != want:
            print(f"  !! weekday at 0x{off:06X} does not read back")
            bad += 1
    for field, addr, text in item_at:
        got = struct.unpack_from("<I", check.arm9, field)[0]
        raw = check.arm9[got - 0x02000000:].split(b"\x00")[0]
        if got != addr or raw != IT.encode(text):
            print(f"  !! item text at 0x{field:X} does not read back")
            bad += 1
    if check.arm7 != orig.arm7:
        print("  !! ARM7 changed")
        bad += 1
    changed = [n for n, a, b in zip(check.filenames.files, check.files, orig.files)
               if a != b]
    print("changed files:", changed)
    sizes_ok = all(len(a) == len(b) for a, b in
                   zip(check.files, orig.files) if a is not None)
    print("file sizes unchanged:", sizes_ok)
    bad += art_bad + bg_bad
    print("verify:", "OK" if bad == 0 and sizes_ok else "PROBLEM")
    return 0 if bad == 0 and sizes_ok else 1


# A Windows console defaults to cp1252 and cannot encode the Japanese text the
# verify step echoes back; UTF-8 with replacement prints it instead of crashing.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except AttributeError:
    pass


if __name__ == '__main__':
    sys.exit(main())
