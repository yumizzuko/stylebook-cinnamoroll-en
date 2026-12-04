"""Export every Japanese string in the game to one CSV, with the current English.

The output is meant for a Japanese speaker who wants to retranslate the game:
one row per string, the original Japanese, the English the patch ships today,
where the string is used, and the width limits it has to respect.

Two places hold text:

* ARM9 - intro dialogue, menus, speech bubbles, profile values, item records,
  format strings.  The build already knows most of these (``build_demo``), so
  their Japanese and English come straight from its tables; any remaining
  Japanese string in the text area is reported as untranslated.
* ``commentNN.csv`` in the ROM filesystem - the 1,568 diary comments, matched
  against ``tools/comment_en.TABLE``.

Baked art (labels painted into tiles, stamps, help pages) is *not* here: it is
not a string.  ``images_to_translate/`` holds those exports.

    python tools/export_text_csv.py [out.csv]

Default output: translation/japanese_strings.csv
"""
import csv
import json
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'work'))

import build_demo as BD
import comment_csv as CC

BASE = 0x02000000
OUT = os.path.join(ROOT, 'translation', 'japanese_strings.csv')
PALS = ['Cinnamoroll', 'Cappuccino', 'Mocha', 'Chiffon', 'Espresso', 'Milk']

# ARM9 text lives between these two addresses; everything outside is code/data.
# 0x8EF70 is the weekday table, 0x9524C the end of the last save-message string.
TEXT_MIN = 0x88000
TEXT_MAX = 0x95260
TEXT_SINGLE = 0x8EF00   # one-character labels only make sense inside this area

EXTRA = set(' \n!?.,:()-~&%+*/'
            '\u3000\u3001\u3002\u300c\u300d\u300e\u300f'
            '\u30fc\u301c\uff01\uff1f\uff0e\uff0c\uff1a\uff5e\u266a')


def widths(jp):
    return '+'.join(str(len(line)) for line in jp.split('\n'))


def clean(text):
    for c in text:
        if ord(c) < 0x20 and c != '\n':
            return False
        if '\uf8f0' <= c <= '\uf8ff' or '\uff61' <= c <= '\uff9f':
            return False
        if c in EXTRA:
            continue
        if '\u3040' <= c <= '\u30ff' or '\u4e00' <= c <= '\u9fff':
            continue
        if '\uff10' <= c <= '\uff19' or '\uff21' <= c <= '\uff3a' \
                or '\uff41' <= c <= '\uff5a':
            continue
        return False
    return True


def has_jp(text):
    return any('\u3040' <= c <= '\u30ff' or '\u4e00' <= c <= '\u9fff'
               for c in text)


def csv_fields(line):
    """[(text, quoted)] for the six fields of one comment row.

    The game's CSVs are simple: comma separated, optional double quotes, no
    escaped quotes.  ``csv.reader`` shifts fields when a stray quote occurs, so
    the row is parsed directly - and the quoted flag matters, because the build
    only rewrites quoted fields.
    """
    out = []
    i, n = 0, len(line)
    while i <= n:
        if i < n and line[i] == '"':
            i += 1
            buf = []
            while i < n:
                if line[i] == '"':
                    if i + 1 < n and line[i + 1] == '"':
                        buf.append('"')
                        i += 2
                        continue
                    i += 1
                    break
                buf.append(line[i])
                i += 1
            out.append((''.join(buf), True))
            if i < n and line[i] == ',':
                i += 1
            else:
                break
        else:
            start = i
            while i < n and line[i] != ',':
                i += 1
            out.append((line[start:i], False))
            if i < n:
                i += 1
            else:
                break
    return out


def area_for(off):
    if 0x8EF88 <= off < 0x8F0C0 or 0x8F170 <= off < 0x8F190:
        return 'calendar holiday'
    if 0x8F100 <= off < 0x8F400:
        return 'date format'
    if 0x8F900 <= off < 0x8FD00:
        return 'money book'
    if 0x90000 <= off < 0x90800:
        return 'menu / shop'
    if 0x90800 <= off < 0x90C00:
        return 'profile registration'
    if 0x90C00 <= off < 0x91300:
        return 'profile pal'
    if 0x91300 <= off < 0x91800:
        return 'profile values'
    if 0x91900 <= off < 0x91A00:
        return 'friend list'
    if 0x91A00 <= off < 0x93A00:
        return 'item / speech'
    if 0x93A00 <= off < 0x94000:
        return 'save / system'
    if 0x94000 <= off < 0x95300:
        return 'system / misc'
    return 'ARM9 string'


def jp_scan(arm9):
    """Every clean Japanese run in the text area, in address order."""
    rows = []
    i, n = 0, len(arm9)
    while i < n:
        if arm9[i] == 0:
            i += 1
            continue
        j = i
        while j < n and arm9[j] != 0:
            j += 1
        raw = arm9[i:j]
        if 2 <= len(raw) <= 400 and TEXT_MIN <= i < TEXT_MAX:
            try:
                text = raw.decode('cp932')
            except UnicodeDecodeError:
                text = None
            # single characters are noise in the code before 0x8EF00 (glyph
            # tables, stray bytes), but real labels after it (円, 月, weekdays)
            min_chars = 1 if i >= TEXT_SINGLE else 2
            if text and has_jp(text) and clean(text) \
                    and len(text.replace('\n', '')) >= min_chars:
                rows.append((i, text))
        i = j + 1
    return rows


def main(argv):
    out_path = argv[1] if len(argv) > 1 else OUT
    rom, lut = CC.load_rom()
    arm9 = rom.arm9
    rows = []
    seen_offsets = set()

    def add(area, sid, jp, en, notes, off=None):
        if off is not None:
            if off in seen_offsets:
                return
            seen_offsets.add(off)
        rows.append({
            'area': area,
            'id': sid,
            'japanese': jp,
            'english_current': en or '',
            'status': 'translated' if en else 'untranslated',
            'jp_line_widths': widths(jp),
            'notes': notes,
        })

    # ---------------------------------------------------------- intro
    with open(os.path.join(ROOT, 'work', 'intro_text', 'intro_en.json'),
              encoding='utf-8') as f:
        intro = json.load(f)['strings']
    for sid, meta in intro.items():
        # intro_en.json keys are absolute ROM offsets; everything else in this
        # file works in ARM9 offsets (ROM offset - 0x4000), so convert here or
        # the ids collide with unrelated ARM9 strings.
        off = int(sid, 16) - 0x4000
        frames = '; '.join(meta.get('frames') or [])
        note = '; '.join(x for x in (frames, meta.get('note', '')) if x)
        add('intro', 'arm9:0x%06X' % off, meta['jp'], meta['en'],
            note or 'intro dialogue bubble', off)

    # ------------------------------------------------------- build tables
    for ptr, off, jp, en in BD.BUBBLES:
        add('speech bubble', 'arm9:0x%06X' % off, jp, en,
            'relocated bubble; max 12 cells per line', off)

    for ptr, off, jp, en in BD.ZODIAC:
        add('profile values', 'arm9:0x%06X' % off, jp, en,
            'zodiac value; fits 7 letters', off)

    for ptr, off, jp, en in BD.FAV_VALUES:
        add('profile values', 'arm9:0x%06X' % off, jp, en,
            'favourite value; fits 7 letters', off)

    for off, size, jp, en in BD.INPLACE_TEXT:
        add('profile / system', 'arm9:0x%06X' % off, jp, en,
            'read in place; slot is %d bytes' % size, off)

    for base, fields in BD.PAL_TEXTS:
        for rel, size, jp, en in fields:
            off = base + rel
            add('profile pal', 'arm9:0x%06X' % off, jp, en,
                'fixed field in a pal record; slot is %d bytes' % size, off)

    for off, jp, en in BD.LEVELS:
        add('member card rank', 'arm9:0x%06X' % off, jp, en,
            'relocated rank name; fullwidth, max 11 cells', off)

    for off, jp, en in BD.MONEY_DATES + BD.SCHED_DATES:
        add('date format', 'arm9:0x%06X' % off, jp, en,
            'format string read in place; keep the %d conversions', off)

    for off, jp, en in BD.SCHED_NUMS:
        add('date format', 'arm9:0x%06X' % off, jp, en,
            'separator printed between month and day', off)

    for off, jp, en in BD.MONEY_LABELS:
        add('money book', 'arm9:0x%06X' % off, jp, en,
            'first row label read in place', off)

    add('date format', 'arm9:0x%06X' % BD.DATE_ARM9, BD.DATE_JP, BD.DATE_EN,
        'today line read in place; keep the %d and %s conversions',
        BD.DATE_ARM9)
    for off, name in BD.WEEKDAY_ARM9:
        raw = arm9[off:off + 4].split(b'\x00')[0]
        add('date format', 'arm9:0x%06X' % off, raw.decode('cp932'), name,
            'weekday text rewritten in place (same slot)', off)

    # ---------------------------------------------------------- items
    for i, (icon, name, disp, desc) in enumerate(BD.ITEMS):
        rec = BD.ITEM_TABLE + i * BD.ITEM_STRIDE
        for k, (label, en) in enumerate((('list name', name),
                                         ('detail name', disp),
                                         ('description', desc))):
            p = struct.unpack_from('<I', arm9, rec + 4 * (k + 1))[0]
            off = p - BASE
            jp = arm9[off:arm9.index(0, off)].decode('cp932')
            limit = (13, 8, 8)[k]
            add('shop item', 'item %02d %s / %s' % (i, icon, label), jp, en,
                'item record field; max %d cells per line' % limit, off)

    # -------------------------------------------------------- comments
    from comment_en import TABLE
    for name in CC.CSVS:
        data = CC.csv_data(rom, lut, name)
        text = data.decode('cp932')
        for r, line in enumerate(text.split('\r\n'), 1):
            if not line:
                continue
            for c, (jp, quoted) in enumerate(csv_fields(line), 1):
                if not jp:
                    continue
                pal = PALS[c - 1] if 1 <= c <= len(PALS) else 'pal %d' % c
                note = ('from %s; fixed slot, keep every line within the '
                        'Japanese cell count' % pal)
                if not quoted:
                    note += ('; stored without quotes, so the current build '
                             'does not rewrite it')
                add('diary comment', '%s r%02d c%d' % (name, r, c), jp,
                    TABLE.get(jp), note)

    # ------------------------------------------- Japanese not yet handled
    for off, jp in jp_scan(arm9):
        if off in seen_offsets:
            continue
        note = 'in ARM9, not translated by the current build; still Japanese '
        note += 'in game'
        if len(jp.replace('\n', '')) == 1:
            note += ' (single-character label)'
        add(area_for(off), 'arm9:0x%06X' % off, jp, '', note, off)

    rows.sort(key=lambda r: (r['area'], r['id']))

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['area', 'id', 'japanese',
                                          'english_current', 'status',
                                          'jp_line_widths', 'notes'])
        w.writeheader()
        w.writerows(rows)

    done = sum(1 for r in rows if r['status'] == 'translated')
    print('rows: %d (%d translated, %d untranslated)'
          % (len(rows), done, len(rows) - done))
    by_area = {}
    for r in rows:
        by_area.setdefault(r['area'], [0, 0])
        by_area[r['area']][0] += 1
        by_area[r['area']][1] += r['status'] == 'translated'
    for area, (total, translated) in sorted(by_area.items()):
        print('  %-22s %4d rows, %4d translated' % (area, total, translated))
    print('->', out_path)
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
