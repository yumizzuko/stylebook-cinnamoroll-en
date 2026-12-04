"""Rewrite the ITEMS table in tools/build_demo.py.

The table is regenerated from plain data so the \\n separators in the source
stay escapes instead of becoming real line breaks in the string literals.
"""
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PATH = os.path.join(ROOT, 'tools', 'build_demo.py')

ROWS = [
    ("pencil01", "BLACK PEN", "BLACK", "Diary|text in|black."),
    ("pencil02", "RED PEN", "RED", "Diary|text in|red."),
    ("pencil03", "YELLOW PEN", "YELLOW", "Diary|text in|yellow."),
    ("pencil04", "GREEN PEN", "GREEN", "Diary|text in|green."),
    ("pencil05", "SKY PEN", "SKY", "Diary|text in|cyan."),
    ("pencil06", "BLUE PEN", "BLUE", "Diary|text in|blue."),
    ("pencil07", "BROWN PEN", "BROWN", "Diary|text in|brown."),
    ("pencil08", "PURPLE PEN", "PURPLE", "Diary|text in|purple."),
    ("seal01", "CINNAMON SEAL", "SEAL", "Cinnamon|sticker."),
    ("seal02", "CAPPU SEAL", "SEAL", "Capucino|sticker."),
    ("seal03", "MOCHA SEAL", "SEAL", "Mocha|sticker."),
    ("seal04", "ESPRESSO SEAL", "SEAL", "Espresso|sticker."),
    ("seal05", "CHIFFON SEAL", "SEAL", "Chiffon|sticker."),
    ("seal06", "MILK SEAL", "SEAL", "Milk|sticker."),
    ("seal07", "CUP SEAL 1", "CUP", "Cinnamon|in a cup"),
    ("seal08", "CUP SEAL 2", "CUP", "Capucino|in a cup"),
    ("seal09", "CUP SEAL 3", "CUP", "Mocha in|a cup"),
    ("seal10", "CUP SEAL 4", "CUP", "Espresso|in a cup"),
    ("seal11", "CUP SEAL 5", "CUP", "Chiffon|in a cup"),
    ("seal12", "CUP SEAL 6", "CUP", "Milk in|a cup"),
    ("seal13", "BIRD SEAL", "SEAL", "A little|bird."),
    ("seal14", "FLUFFY SEAL", "SEAL", "Flying|Cinnamon."),
    ("seal15", "MUNCH SEAL", "SEAL", "Cinnamon|munching"),
    ("seal16", "NAP SEAL", "SEAL", "Sleepy|Cinnamon."),
    ("seal17", "MUSIC SEAL", "SEAL", "Cinnamon|enjoying|music."),
    ("seal18", "UNICORN 1", "SEAL", "Unicorn|and|Cinnamon."),
    ("seal19", "UNICORN 2", "SEAL", "Unicorn,|Cinnamon|and Mocha."),
    ("seal20", "BEST 1", "SEAL", "Espresso|and Milk."),
    ("seal21", "UNICORN 3", "SEAL", "Unicorn|and|Chiffon."),
    ("seal22", "BEST 2", "SEAL", "Cinnamon|and Mocha."),
    ("seal23", "BEST 3", "SEAL", "Cinnamon|and Milk."),
    ("seal24", "ANGEL SEAL", "SEAL", "Cinnamon|as an|angel."),
    ("binsen01", "LEAF 01", "LEAF|NO.01", "A plain|notebook|page."),
    ("binsen02", "LEAF 02", "LEAF|NO.02", "A fun|Cinnamon|page."),
    ("binsen03", "LEAF 03", "LEAF|NO.03", "Cinnamon|page in|cyan."),
    ("binsen04", "LEAF 04", "LEAF|NO.04", "Cinnamon|page in|pink."),
    ("binsen05", "LEAF 05", "LEAF|NO.05", "Blue and|white|stripes."),
    ("binsen06", "LEAF 06", "LEAF|NO.06", "Coffee|colored|page."),
    ("binsen07", "LEAF 07", "LEAF|NO.07", "Summer|page."),
    ("binsen08", "LEAF 08", "LEAF|NO.08", "Autumn|page."),
    ("binsen09", "LEAF 09", "LEAF|NO.09", "A lovely|pastel|page."),
    ("binsen10", "LEAF 10", "LEAF|NO.10", "Stylish|3 color|page."),
    ("binsen11", "LEAF 11", "LEAF|NO.11", "A cute|sky and|clouds."),
    ("binsen12", "LEAF 12", "LEAF|NO.12", "A night|sky page."),
    ("drinks01", "CAFE LATTE", "CAFE|LATTE", "Espresso|and milk."),
    ("drinks02", "ESPRESSO", "ESPRESSO", "A strong|bitter|Italian|coffee."),
    ("drinks03", "CAPUCINO", "CAPUCINO", "Foamed|milk and|cinnamon."),
    ("drinks04", "MOCHA", "MOCHA", "A coffee|with a|lovely|scent."),
    ("drinks05", "HOT MILK", "HOT MILK", "Warm|milk. So|cozy."),
    ("drinks06", "CINNAMON TEA", "CINNAMON|TEA", "Cinnamon|scented|tea."),
    ("drinks07", "COCOA", "COCOA", "Warm|choco|drink."),
    ("drinks08", "ICED MOCHA", "ICED|MOCHA", "Iced|coffee|and mocha|beans."),
    ("foods01", "CINNAMON ROLL", "CINNAMON|ROLL", "Cinnamon|swirl|pastry."),
    ("foods02", "CHIFFON CAKE", "CHIFFON|CAKE", "Soft and|fluffy|cake."),
    ("foods03", "CHOCO MUFFIN", "CHOCO|MUFFIN", "Baked|choco|muffin."),
    ("foods04", "GATEAU CHOCO", "GATEAU|CHOCO", "Rich|choco|cake."),
    ("foods05", "PUDDING", "CUSTARD", "Yummy|custard|pudding."),
    ("foods06", "PETIT CAKE", "PETIT|CAKE", "A tiny|cake for|a snack."),
    ("foods07", "SUNDAE", "SUNDAE", "Ice|cream and|cream on|top."),
("foods08", "DONUT", "DONUT", "A sweet|donut|everyone|loves!"),
    ("foods09", "LUCKY COOKIE", "LUCKY|COOKIE", "A lucky|legend|cookie."),
    ("fuku", "GIFT BAG", "GIFT BAG", "A bag of|goodies."),
    ("fuku", "GIFT BAG", "GIFT BAG", "First|sale bag."),
    ("fuku", "GIFT BAG", "GIFT BAG", "Love|Day bag."),
    ("fuku", "GIFT BAG", "GIFT BAG", "White|Day bag."),
    ("fuku", "GIFT BAG", "GIFT BAG", "New term|bag."),
    ("fuku", "GIFT BAG", "GIFT BAG", "Summer|bag."),
    ("fuku", "GIFT BAG", "GIFT BAG", "Autumn|fun bag."),
    ("fuku", "GIFT BAG", "GIFT BAG", "Holiday|bag."),
]


def lit(text):
    return '"' + text.replace("|", "\\n") + '"'


head = [
    "ITEMS = [",
    "    # (icon, list name, detail name, description)",
    "    # list names stop at 13 cells (the row is 190 px at ~14 px a cell), the",
    "    # detail name at 8 per line, the description at 8 per line in its column.",
]
body = ["    (%s, %s, %s, %s)," % (lit(a), lit(b), lit(c), lit(d))
        for a, b, c, d in ROWS]
block = "\n".join(head + body + ["]", "", ""])

lines = io.open(PATH, encoding="utf-8").read().splitlines(keepends=True)
start = next(i for i, ln in enumerate(lines) if ln.startswith("ITEMS = ["))
end = next(i for i in range(start, len(lines))
           if lines[i].rstrip("\r\n") == "]") + 1
# keep the blank lines that followed the table
while end < len(lines) and not lines[end].strip():
    end += 1
out = lines[:start] + [block] + lines[end:]
io.open(PATH, "w", encoding="utf-8", newline="").write("".join(out))
print("rewrote ITEMS:", len(ROWS), "rows, removed", end - start, "lines")
