"""Per-zone map of current (PC) English dialog line -> 2010 PS2 line, by order-preserving alignment, then exact-text fallback,
then the lines that were only reworded a little or had a typo fixed (dialog_near.py).

    python dialog_map.py [<out> [<version, for the hand-checked pairs> [<file to list the near matches in>]]]"""
import sys, struct, collections
from ffxidat import *
from align import align
from dialog_near import near_pairs, hinted, plain, reviewed, same_place

def zone_map(pc_lines, ps2_lines):
    aligned = align(pc_lines, ps2_lines)
    m = list(aligned)
    first = {}
    for j, s in enumerate(ps2_lines): first.setdefault(s, j)
    fb = 0
    for i, s in enumerate(pc_lines):
        if m[i] is None and s in first:
            m[i] = first[s]; fb += 1
    return m, fb, aligned

if __name__ == '__main__':
    ps2, pc = Install(PS2), Install(PC)
    version = sys.argv[2] if len(sys.argv) > 2 else ''
    rows, out, near, by_hand, big = [], [], collections.defaultdict(list), 0, 0
    accepted, by_review = reviewed(version), 0
    for z in range(0, 300):
        b = dialog(pc.read(en_dialog_id(z)))
        if not b: continue
        a = dialog(ps2.read(old_id(en_dialog_id(z), z)))
        if not a:
            rows.append((z, len(b), 0, 0, 0, 'zone not in PS2 install')); continue
        m, fb, aligned = zone_map(b, a)
        for i, j in hinted(version, z, b, a, m):
            m[i] = j; by_hand += 1
        pairs, skipped = near_pairs(b, a, aligned, m)
        big += skipped
        for i, j, alike in pairs:
            m[i] = j; near[plain(b[i]), plain(a[j]), alike].append((z, i, j))
        for i, j in same_place(m) if accepted else []:
            if (plain(b[i]), plain(a[j])) in accepted:
                m[i] = j; by_review += 1
        n = sum(1 for x in m if x is not None)
        rows.append((z, len(b), len(a), n, fb, ''))
        out.append((z, m))
    with open(sys.argv[1] if len(sys.argv) > 1 else 'dialog_map.bin', 'wb') as f:
        f.write(b'PS2DLG01' + struct.pack('<I', len(out)))
        for z, m in out:
            f.write(struct.pack('<HI', z, len(m)))
            f.write(struct.pack('<%dH' % len(m), *[0xFFFF if x is None else x for x in m]))
    tot = sum(r[1] for r in rows if r[2]); mp = sum(r[3] for r in rows)
    print('zones with dialog on PC: %d, also on PS2: %d, missing on PS2: %d' % (len(rows), len(out), sum(1 for r in rows if not r[2])))
    print('lines in shared zones: %d, mapped %d (%.1f%%), of which by text fallback %d' % (tot, mp, 100.0 * mp / tot, sum(r[4] for r in rows)))
    print('near matches: %d (%d different texts), hand-checked pairs: %d, reviewed: %d, gaps too big to compare: %d' % (sum(map(len, near.values())), len(near), by_hand, by_review, big))
    if len(sys.argv) > 3:
        with open(sys.argv[3], 'w', encoding='utf-8') as f:    # least alike first: the ones worth reading
            for (new, old, alike), where in sorted(near.items(), key=lambda x: x[0][2]):
                f.write('%.3f  %d line(s), first zone %d: %d -> %d\n  today: %s\n  older: %s\n' % ((alike, len(where)) + where[0] + (new, old)))
        print('near matches listed in', sys.argv[3])
    print('missing zones:', [r[0] for r in rows if not r[2]])
    worst = sorted((r for r in rows if r[2]), key=lambda r: r[3] / r[1])[:8]
    print('lowest coverage:', [(r[0], '%d/%d' % (r[3], r[1])) for r in worst])
