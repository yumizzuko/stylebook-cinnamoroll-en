"""The canned friend text: commentNN.csv, rewritten in place.

The comments the game shows as "from a friend" are not strings in the code:
each month is a CSV in the ROM's file system, one row per day, six quoted
fields per row, and the lines of a comment are separated by \\n inside the
quotes.  The game draws them with the kana font, so every character costs two
bytes, and the file sizes are part of the ROM's file table.

So an entry may only be replaced by another entry of exactly the same byte
length.  ``apply`` keeps that promise by padding each translated line with
full-width spaces up to the width of the line it replaces, which means every
byte offset after it stays put and the file size never changes.

    python tools/comment_csv.py check              # table vs. ROM: every check
    python tools/comment_csv.py todo comment12     # entries still Japanese
    python tools/comment_csv.py preview comment12  # line budgets, one entry
    python tools/comment_csv.py coverage           # characters we write

The English lives in tools/comment_en.py as {japanese: english}; keys are the
exact CSV text (\\n inside, no quotes).  A key with no translation is left as
Japanese, so the table can be filled in gradually.
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'work'))

CSVS = ['comment%02d.csv' % i for i in range(13)]

PAD = b'\x81\x40'          # full-width space, two bytes


def wide(text):
    """Encode a line the way the rest of the translation is drawn.

    Letters and punctuation go through intro_text's full-width table so the
    kana font has a glyph for them; anything else (the nickname placeholders,
    the icon glyphs like 心 and 笑) is left as it is.
    """
    import intro_text as IT
    out = []
    for ch in text:
        if ch == '\n':
            out.append('\n')
        elif ch in IT.WIDE:
            out.append(IT.WIDE[ch])
        else:
            out.append(ch)
    return ''.join(out).encode('cp932')


def fields(data):
    """Byte spans of the text inside every quoted field, in file order.

    Only the content of the quotes is returned: the quotes, commas and row
    endings are punctuation the game does not draw, so they are never touched.
    """
    out = []
    i, n = 0, len(data)
    inq = False
    start = None
    while i < n:
        c = data[i]
        if inq:
            if c == 0x22:                      # closing quote
                out.append((start, i))
                inq = False
            i += 1
            continue
        if c == 0x22:
            inq = True
            start = i + 1
        i += 1
    return out


def texts(data):
    """[(span, text)] for a whole CSV, text decoded as the game's encoding."""
    return [(span, data[span[0]:span[1]].decode('cp932'))
            for span in fields(data)]


def unique(data):
    """{japanese text: its raw bytes} for one CSV, first occurrence wins."""
    seen = {}
    for span, jp in texts(data):
        seen.setdefault(jp, data[span[0]:span[1]])
    return seen


def budget(raw):
    """'4+8+7' - the cell width of each line of an entry."""
    return '+'.join(str(len(l) // 2) for l in raw.split(b'\n'))


def fit(raw, width):
    """Pad an encoded line with spaces up to exactly ``width`` bytes.

    Full-width spaces are two bytes each, so an odd remainder gets one plain
    ASCII space first - the font has that glyph (the date line uses it) and it
    draws as nothing after the last letter.
    """
    if len(raw) > width:
        return None
    gap = width - len(raw)
    return raw + b' ' * (gap % 2) + PAD * (gap // 2)


def encode_entry(en, jp_bytes):
    """Translate one entry into the byte width the Japanese one occupies.

    Line breaks are kept as they are: each English line is padded to the byte
    width of the Japanese line it replaces, so a short line simply ends in
    blanks and nothing after the entry moves.
    """
    jp_lines = jp_bytes.split(b'\n')
    en_lines = en.split('\n')
    if len(en_lines) != len(jp_lines):
        raise ValueError('%d lines, the entry has %d: %r'
                         % (len(en_lines), len(jp_lines), en))
    out = []
    for en_line, jp_line in zip(en_lines, jp_lines):
        raw = wide(en_line)
        padded = fit(raw, len(jp_line))
        if padded is None:
            raise ValueError('line %r is %d bytes, the slot is %d'
                             % (en_line, len(raw), len(jp_line)))
        out.append(padded)
    return b'\n'.join(out)


def rewrite(data, table):
    """Return (new_bytes, done, missed) with every translatable entry replaced."""
    out = bytearray()
    pos = 0
    done = missed = 0
    for span, jp in texts(data):
        en = table.get(jp)
        out += data[pos:span[0]]
        if en is None:
            out += data[span[0]:span[1]]
            missed += 1
        else:
            out += encode_entry(en, data[span[0]:span[1]])
            done += 1
        pos = span[1]
    out += data[pos:]
    if len(out) != len(data):
        raise SystemExit('size moved: %d -> %d' % (len(data), len(out)))
    return bytes(out), done, missed


def leftovers(rom, table=None):
    """Japanese text that has a translation but is still somewhere in the ROM.

    The CSVs are the only place the game keeps this text, so a hit anywhere
    else means a second copy the patch has not reached - or a file the build
    did not rewrite.
    """
    from comment_en import TABLE as table0
    table = table or table0
    hits = []
    for name, raw in zip(rom.filenames.files, rom.files):
        data = bytes(raw)
        for jp in table:
            if jp.encode('cp932') in data:
                hits.append((name, jp))
    return hits


def apply(rom, lut):
    """Rewrite every comment CSV in the ROM.  Returns (done, missed)."""
    from comment_en import TABLE
    done = missed = 0
    for name in CSVS:
        key = name.lower()
        if key not in lut:
            continue
        data = bytes(rom.files[lut[key]])
        new, d, m = rewrite(data, TABLE)
        done += d
        missed += m
        if new != data:
            rom.setFileByName(next(n for n in rom.filenames.files
                                   if n.lower() == key), new)
    left = leftovers(rom)
    for name, jp in left[:5]:
        print(f'  !! comments: still Japanese in {name}: {jp.splitlines()[0]!r}')
    print(f'  comments: {done} entries translated, {missed} left as Japanese'
          + (f', {len(left)} stale copies' if left else ''))
    return done, missed


def load_rom(path=None):
    import ndspy.rom
    path = path or os.path.join(ROOT, 'Style Book - Cinnamoroll (Japan).nds')
    rom = ndspy.rom.NintendoDSRom.fromFile(path)
    lut = {}
    for i, n in enumerate(rom.filenames.files):
        lut.setdefault(n.lower(), i)
    return rom, lut


def as_csv(name):
    return name if name.endswith('.csv') else name + '.csv'


def csv_data(rom, lut, name):
    return bytes(rom.files[lut[as_csv(name).lower()]])


# ---------------------------------------------------------------- checks

def lint(rom, lut):
    """Problems that would make an entry wrong: line count, line width."""
    from comment_en import TABLE
    bad = 0
    for name in CSVS:
        data = csv_data(rom, lut, name)
        for span, jp in texts(data):
            en = TABLE.get(jp)
            if en is None:
                continue
            jp_lines = data[span[0]:span[1]].split(b'\n')
            en_lines = en.split('\n')
            if len(en_lines) != len(jp_lines):
                print(f'{name}: {len(en_lines)} lines vs {len(jp_lines)}: {en!r}')
                bad += 1
                continue
            for a, b in zip(jp_lines, en_lines):
                if len(wide(b)) > len(a):
                    print(f'{name}: {len(wide(b))}>{len(a)}: {b!r} in {en!r}')
                    bad += 1
    return bad


def unproven(rom, lut):
    """Characters we write that never occur in the game's own Japanese.

    Every character in the shipped CSVs is drawn by the game, so the font has
    it.  Anything outside that set is a guess about glyph coverage.
    """
    from comment_en import TABLE
    corpus = set()
    for name in CSVS:
        for _span, txt in texts(csv_data(rom, lut, name)):
            corpus |= set(txt)
    corpus.discard('\n')
    ours = {}
    for en in TABLE.values():
        for ch in wide(en).decode('cp932').replace('\n', ''):
            ours[ch] = ours.get(ch, 0) + 1
    return corpus, {c: n for c, n in ours.items() if c not in corpus}


# ---------------------------------------------------------------- commands

def cmd_check(rom, lut):
    from comment_en import TABLE
    total = done = 0
    for name in CSVS:
        data = csv_data(rom, lut, name)
        new, d, m = rewrite(data, TABLE)
        total += d + m
        done += d
        print(f'  {name}: {d} done, {m} left, size ok {len(new) == len(data)}')
    print(f'comments: {done}/{total} entries translated')
    print(f'lint: {lint(rom, lut)} problems')
    corpus, miss = unproven(rom, lut)
    print(f'coverage: {len(miss)} characters we write are not in the game\'s '
          f'{len(corpus)}-character corpus')
    return 0


def cmd_todo(rom, lut, name):
    from comment_en import TABLE
    seen = unique(csv_data(rom, lut, name))
    left = [jp for jp in seen if jp not in TABLE]
    print(f'-- {name}: {len(seen) - len(left)} done, {len(left)} to go'
          f' of {len(seen)}')
    for jp in left:
        print(f'{budget(seen[jp]):>14} | {jp!r}')


def cmd_preview(rom, lut, name, only=None):
    from comment_en import TABLE
    seen = unique(csv_data(rom, lut, name))
    for n, (jp, raw) in enumerate(seen.items()):
        if only is not None and str(n) != only:
            continue
        en = TABLE.get(jp)
        jp_lines = raw.split(b'\n')
        print(f'== {name} #{n}  {len(jp_lines)} lines  '
              f'{"translated" if en else "japanese"}')
        for i, jl in enumerate(jp_lines):
            line = (en or jp).split('\n')[i]
            print(f'  {line:<{len(jl) // 2}}  {len(wide(line)) // 2}/{len(jl) // 2}')


def cmd_coverage(rom, lut):
    corpus, miss = unproven(rom, lut)
    print(f'corpus: {len(corpus)} characters the game draws')
    if not miss:
        print('every character we write occurs in the game\'s own text')
        return 0
    print(f'unproven: {len(miss)} - not in the game\'s own text:')
    for c, n in sorted(miss.items(), key=lambda kv: -kv[1]):
        try:
            codes = ' '.join(f'0x{b:02X}' for b in c.encode('cp932'))
        except UnicodeEncodeError:
            codes = 'not Shift-JIS'
        print(f'  {c!r} (U+{ord(c):04X}, {codes}) x{n}')
    return 1


def main(argv):
    cmd = argv[1] if len(argv) > 1 else 'check'
    if cmd not in ('check', 'todo', 'preview', 'coverage'):
        print(__doc__)
        return 2
    rom, lut = load_rom()
    if cmd == 'check':
        return cmd_check(rom, lut)
    if cmd == 'todo':
        cmd_todo(rom, lut, as_csv(argv[2] if len(argv) > 2 else 'comment00'))
        return 0
    if cmd == 'preview':
        cmd_preview(rom, lut, as_csv(argv[2] if len(argv) > 2 else 'comment12'),
                    argv[3] if len(argv) > 3 else None)
        return 0
    return cmd_coverage(rom, lut)


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
