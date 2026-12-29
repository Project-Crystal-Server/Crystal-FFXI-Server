"""Second pass of dialog_map.py: today's dialog lines that were only reworded or had a typo fixed since the older install.

The exact passes leave such a line unmapped. This one pairs it with an unused older line when
  - both sit between the same two neighbours of the order-preserving alignment (never a lookalike from elsewhere),
  - the texts are at least NEAR alike, with the same control codes (parameters, choices, colours) in the same order,
  - a menu has as many options in both,
  - no number, name or meaning word (SENSE) differs: a wrong line is worse than no line.
Each older line is used once and the pairs keep their order. HINTS holds pairs checked by hand that the rules refuse, and
dialog_reviewed_<version>.tsv the texts accepted by review for lines at the same place in both files."""
import difflib, os, re

NEAR = 0.9
MAX_GAP = 4_000_000    # today's lines x older lines in one gap; larger ones are skipped and reported

SENSE = set("""no not never none nothing cannot without minor major superior inferior first second third one two three
four five six seven eight nine ten north south east west left right more less increase decrease increases decreases
increased decreased second seconds minute minutes hour hours day days week weeks up down open closed opens closes""".split())
CODE = re.compile(rb'\x7f.|[\x01-\x06\x08\x09\x0b-\x1f\x80-\xff]')
WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'+\-]*")
ROMAN = re.compile(r'[IVX]+$')

# older install version -> [(zone, today's line, start of today's text, older line, why)]
# Today's line numbers move with client updates, so a hint is skipped with a warning when the text there is another.
HINTS = {
    "20100904_2": [
        (4, 7478, "What story would you like to be told?", 4306, "menu; an option lost its (pt.1)"),
        (4, 7598, "It slithered up while I was looking for ore", 4426, "reworded"),
        (50, 4610, "You cannot use the runic portal without Imperial", 3657, "reworded; RUNIC_PORTAL, sent by the server"),
        (50, 4648, "I'm sorry, but we have orders from the Imperial Army", 3688, "reworded; was 'the Empire'"),
        (126, 7762, "Enter the Emptiness?", 4597, "menu; was 'Enter the vortex?'"),
        (210, 7626, "[First/Second] bonus!", 4446, "menu; an option was reworded"),
        (231, 13372, "It would seem to me that if he is traveling by airship", 9221, "reworded; was 'Sir Louverance'"),
        (245, 8688, "I've heard stories of a mysterious gem", 5398, "second sentence rewritten"),
        (245, 9405, "Luto mentioned something about the rarity", 6115, "a sentence was added"),
        (245, 9459, ", do you remember the story?", 6169, "reworded; the text starts with the player's name"),
        # Ru'Aun Gardens lines that the older install still has in Japanese; matched by their place in the file.
        (130, 7351, "Debug Menu!", 4179, "still Japanese"),
        (130, 7352, "J-j-jump to?", 4180, "still Japanese"),
        (130, 7353, "Chose an event!", 4181, "still Japanese"),
        (130, 7377, "Well, let's hope that that puts an end", 4204, "still Japanese"),
        (130, 7378, "And Lion...", 4205, "still Japanese"),
        (130, 7379, "If it wasn't for her", 4206, "still Japanese"),
        (130, 7380, "I speak for all of Vana'diel", 4207, "still Japanese"),
        (130, 7381, "Well, now that we got that out of the way", 4208, "still Japanese"),
        (130, 7382, "I think that if Lion was still here", 4209, "still Japanese"),
        (130, 7384, ". I, too, bid you farewell.", 4211, "still Japanese"),
    ],
}


def options(raw):
    """how many options a menu line has (they follow 0x0B, one per 0x07); 0 for other lines"""
    return raw.count(b'\x07', raw.index(b'\x0b')) + 1 if b'\x0b' in raw else 0


def plain(raw):
    """the text without control codes, line breaks as spaces"""
    return re.sub(r'\s+', ' ', CODE.sub(b' ', raw.replace(b'\x07', b' ')).decode('latin1').replace('\0', ' ')).strip()


def same_sense(a, b):
    """False if the texts differ in a number, a name (capital inside a sentence) or a SENSE word."""
    def words(t):
        out = []
        for m in WORD.finditer(t):
            before = t[:m.start()].rstrip(' "(')
            out.append((m.group(), bool(before) and before[-1] not in '.!?'))
        return out
    wa, wb = words(a), words(b)
    sm = difflib.SequenceMatcher(None, [w.lower() for w, _ in wa], [w.lower() for w, _ in wb], autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            continue
        left, right = wa[i1:i2], wb[j1:j2]
        for w, inside in left + right:
            if any(c.isdigit() for c in w) or w.lower() in SENSE or ROMAN.match(w) and w != 'I':
                return False
        # A changed name is fine only if it is a respelling of the word across from it.
        for one, other in ((left, right), (right, left)):
            for w, inside in one:
                if w[0].isupper() and inside and w != 'I' and not any(
                        difflib.SequenceMatcher(None, w.lower(), o.lower()).ratio() >= 0.8 for o, _ in other):
                    # A word written twice ("Moogles Moogles") is a typo, not a name.
                    if [x.lower() for x, _ in wa].count(w.lower()) and [x.lower() for x, _ in wb].count(w.lower()):
                        continue
                    return False
    return True


_likeness = {}    # most lines repeat in many zones


def likeness(a, b):
    """0 if the raw lines are no pair, else how alike they are (0..1)"""
    key = (a, b)
    if key not in _likeness:
        r = 0
        if 2 * min(len(a), len(b)) >= NEAR * (len(a) + len(b)) and CODE.findall(a) == CODE.findall(b) and options(a) == options(b):
            x, y = plain(a), plain(b)
            sm = difflib.SequenceMatcher(None, x, y, autojunk=False)
            if min(len(x), len(y)) >= 8 and sm.quick_ratio() >= NEAR and sm.ratio() >= NEAR and same_sense(x, y):
                r = sm.ratio()
        _likeness[key] = r
    return _likeness[key]


def near_pairs(pc_lines, ps2_lines, aligned, mapped):
    """[(today's index, older index, likeness)], and the number of gaps skipped as too big.

    aligned: the order-preserving map alone, whose pairs bound the gaps; mapped: with the exact-text fallback."""
    used = {x for x in mapped if x is not None}
    pairs, skipped, n, i = [], 0, len(pc_lines), 0
    while i < n:
        if aligned[i] is not None:
            i += 1; continue
        start = i
        while i < n and aligned[i] is None: i += 1
        lo = aligned[start - 1] + 1 if start else 0
        hi = aligned[i] if i < n else len(ps2_lines)
        new = [k for k in range(start, i) if mapped[k] is None]
        old = [j for j in range(lo, hi) if j not in used]
        if len(new) * len(old) > MAX_GAP:
            skipped += 1; continue
        found = []
        for k in new:
            for j in old:
                r = likeness(pc_lines[k], ps2_lines[j])
                if r: found.append((-r, abs((k - start) - (j - lo)), k, j))
        kept = []
        for r, _, k, j in sorted(found):
            if all((k < k2 and j < j2) or (k > k2 and j > j2) for k2, j2, _ in kept): kept.append((k, j, -r))
        pairs += sorted(kept)
    return pairs, skipped


def reviewed(version):
    """{(today's text, older text)} accepted by review for this version; empty if it has no list"""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dialog_reviewed_%s.tsv' % version)
    if not os.path.exists(path): return set()
    with open(path, encoding='utf-8') as f:
        return {tuple(l.rstrip('\n').split('\t')) for l in f if '\t' in l}


def same_place(mapped):
    """[(today's index, older index)] of the unmapped runs that are as long as the unused run between the same neighbours"""
    used, out, n, i = {x for x in mapped if x is not None}, [], len(mapped), 1
    while i < n:
        if mapped[i] is not None:
            i += 1; continue
        start = i
        while i < n and mapped[i] is None: i += 1
        if i == n or mapped[start - 1] is None or mapped[i] - mapped[start - 1] != i - start + 1: continue
        out += [(k, j) for k, j in zip(range(start, i), range(mapped[start - 1] + 1, mapped[i])) if j not in used]
    return out


def hinted(version, zone, pc_lines, ps2_lines, mapped):
    """[(today's index, older index)] of this zone's hints that still fit"""
    out = []
    for z, i, text, j, why in HINTS.get(version, []):
        if z != zone: continue
        if i >= len(pc_lines) or j >= len(ps2_lines) or not plain(pc_lines[i]).startswith(text):
            print('zone %3d: dialog hint %d -> %d skipped, the text there is another (%s)' % (zone, i, j, why))
        elif mapped[i] is None:
            out.append((i, j))
    return out
