"""Makes game/data/book/letters.bin: from which small part of a picture native/films.h knows a letter that is painted in the book of the films or in the credits.
usage: uv run --with numpy tools/film_letters.py <folder> <game/data/book/letters.bin>
The folder has the player's own files that belong to it, cd/<film>.ANR and BOXES/*credits<1 to 6>.vga (tools/res_unpack.py), and what was read by eye, because it is not in this
repository: texts.json, for each film its lines: page and side (0 left), text, x, y of their upper edge, and the pictures (from 0) in which the page is still empty and full; and credits.json:
[row of the foot, text]. A line may have places: for a word (from 0) that is found wrong, where each letter begins.
In the table there are no words, only hashes of shapes and the letters they stand for."""
import collections
import glob
import json
import struct
import sys
import numpy as np
sys.path.insert(0, sys.path[0])
import anr

FOLDER, OUT = sys.argv[1:3]
UP, SMALL, BIG = 2, (6, 17), (16, 20)  # how far the looked at part begins above a line of the book, and its columns and rows; the big one tells the marks behind a letter
CREDITS_UP, CREDITS_SMALL, CREDITS_BIG = 22, (6, 28), (12, 28)
MARKS = ".,:;'…"
ACCENTS = dict(zip('éèêàäçïöü', 'eeeaaciou'))  # as wide as the plain letters
MORE = '\x01'  # only the big part tells which letter it is


def hashes(q, columns, rows):
    """Of the part whose upper left corner is at each pixel, 48 bits; 0 where there is little in it. As in native/films.h."""
    h, w = q.shape
    o = np.zeros((h - rows + 1, w - columns + 1), np.uint64)
    n = np.zeros(o.shape, int)
    with np.errstate(over='ignore'):
        for y in range(rows):
            for x in range(columns):
                c = q[y:h - rows + 1 + y, x:w - columns + 1 + x]
                o = o * np.uint64(0x100000001b3) + c + np.uint64(1)
                n += c > 0
        o ^= o >> np.uint64(29)
        o *= np.uint64(0xbf58476d1ce4e5b9)
    return np.where(n < 3, np.uint64(0), o >> np.uint64(16))


def place_words(text, ink, first, widths, space, most, near):
    """Where each word begins: the way through the runs of ink that fits the widths of the letters best. `near`: what a small gap before a word costs."""
    words = text.split(' ')
    wide = [sum(widths[c] for c in w) for w in words]
    starts = [i for i in range(len(ink)) if ink[i] and (i == 0 or not ink[i - 1])]
    gap = {}
    for s in starts:
        g = 0
        while s - g - 1 >= 0 and not ink[s - g - 1]:
            g += 1
        gap[s] = g
    layer = {first: (0., ())}
    for k in range(1, len(words)):
        new = {}
        for s in starts:
            for p, (cost, path) in layer.items():
                off = s - p - wide[k - 1] - space(gap[s])
                if s <= p or abs(off) >= most:
                    continue
                cost_now = cost + near(off, gap[s])
                if s not in new or cost_now < new[s][0]:
                    new[s] = (cost_now, path + (p,))
        layer = new
    return layer


# ---- the book

def book():
    texts = json.load(open(FOLDER + '/texts.json'))
    pages, lines = {}, []
    for film, all_lines in texts.items():
        wanted = {}
        for page in {l['page'] for l in all_lines}:
            of = [l for l in all_lines if l['page'] == page]
            wanted[page] = of[0]['empty'], of[0]['full']
        need = {i for pair in wanted.values() for i in pair}
        kept = {}
        for i, (_, palette, picture) in enumerate(anr.Animation(f'{FOLDER}/cd/{film}.ANR').frames()):
            if i in need:
                colours = np.frombuffer(palette, np.uint8)[:768].reshape(256, 3).astype(int)
                kept[i] = colours, np.frombuffer(bytes(picture), np.uint8).reshape(400, 320).copy()
        grey = lambda i: (kept[i][0] @ np.array([77, 151, 28]))[kept[i][1]]
        soft = lambda i: ((kept[i][0] * 255 // 63).astype(np.uint8).astype(np.float32) @ np.array([.3, .59, .11], np.float32))[kept[i][1]]
        for page, (empty, full) in wanted.items():
            a, b = grey(empty), grey(full)
            q = np.pad(((b * 10 < a * 7).astype(np.uint8) + (b * 20 < a * 7)).astype(np.uint64), ((8, 24), (4, 24)))
            pages[film, page] = hashes(q, *SMALL), hashes(q, *BIG)
            a, b = soft(empty), soft(full)
            for l in all_lines:
                if l['page'] != page or not l['text'].strip():
                    continue
                y0, x0, x1 = l['y'] - 4, max(l['x'] - 4, 0), min(l['x'] + 170, 160 if l['side'] == 0 else 314)
                dark = b[y0:y0 + 24, x0:x1] / np.maximum(a[y0:y0 + 24, x0:x1], 1) < .7
                ink = dark[4:16].any(0)
                from_ = max(l['x'] - x0 - 3, 0)
                lines.append(dict(key=(film, page), places=l.get('places', {}), text=l['text'].replace('...', '… ').replace('…  ', '… ').strip(), x0=x0, y=l['y'], ink=ink, first=from_ + int(np.where(ink[from_:])[0][0])))
    letters = sorted({c for l in lines for c in l['text']})
    number = {c: i for i, c in enumerate(letters)}
    w = np.array([4. if c == ' ' else 3. if c in "ijl.,'" else 8. if c.isupper() else 8.5 if c in 'mw' else 5. for c in letters])

    def fit(l):
        widths = dict(zip(letters, w))
        layer = place_words(l['text'], l['ink'], l['first'], widths, lambda g: widths[' '], 9, lambda off, g: off * off * .15 + max(0, 3 - g) ** 2 * 1.5)
        if not layer:
            return None  # with the first widths
        end = min(layer, key=lambda s: layer[s][0])
        starts = [*layer[end][1], end]
        ends = []
        for k, s in enumerate(starts):
            if k + 1 < len(starts):
                e = starts[k + 1] - 1
                while e > s and not l['ink'][e]:
                    e -= 1
            else:
                e, gap = s, 0
                for i in range(s, len(l['ink'])):
                    e, gap = (i, 0) if l['ink'][i] else (e, gap + 1)
                    if gap > 5:
                        break
            ends.append(e + 1)
        return starts, ends

    # The widths of the letters by least squares, from the words as they are placed with the widths so far.
    for _ in range(12):
        rows, b = [], []
        for l in lines:
            placed = fit(l)
            if placed is None:
                continue
            starts, ends = placed
            words = l['text'].split(' ')
            for k, (word, s, e) in enumerate(zip(words, starts, ends)):
                row = np.zeros(len(letters))
                for c in word:
                    row[number[c]] += 1
                rows.append(row)
                b.append(e - s + .9)
                if k + 1 < len(starts):
                    row = row.copy()
                    row[number[' ']] = 1
                    rows.append(row)
                    b.append(starts[k + 1] - s)
        a, b, weight = np.array(rows), np.array(b), np.ones(len(b))
        for _ in range(15):
            w = np.array([w[number[ACCENTS.get(c, c)]] for c in letters])
            w[number['…']] = 15.2
            x = w + np.linalg.lstsq(np.vstack([a * weight[:, None], .4 * np.eye(len(letters))]), np.concatenate([(b - a @ w) * weight, np.zeros(len(letters))]), rcond=None)[0]
            weight = 1 / np.maximum(abs(a @ x - b), .6) ** .5
        w = x
    small, big = {}, {}
    for l in lines:
        placed = []
        for k, (word, s, e) in enumerate(zip(l['text'].split(' '), *fit(l))):
            wide = np.array([w[number[c]] for c in word])
            scale = (e - s + .9) / wide.sum() if abs(e - s + .9 - wide.sum()) < 1.6 else 1.
            for c, x in zip(word, l['places'].get(str(k), s + np.concatenate([[0], np.cumsum(wide * scale)[:-1]]))):
                if c in MARKS and placed:
                    placed[-1][2] += c
                else:
                    placed.append([c, int(np.floor(x + .5)) + l['x0'], ''])
        for c, x, marks in placed:
            one, two = (int(h[l['y'] - UP + 8, x + 4]) for h in pages[l['key']])
            if one:
                assert small.setdefault(one, c) == c, (l['text'], c)
                if marks:
                    big[two] = marks
    return small, big, dict(zip(letters, w))


# ---- the credits

def credits():
    pictures = []
    for file in sorted(glob.glob(FOLDER + '/BOXES/*credits*.vga')):
        d = open(file, 'rb').read()
        w, h = struct.unpack('<HH', d[:4])
        pictures.append(np.frombuffer(d[4:4 + w * h], np.uint8).reshape(h, w))
    a = np.concatenate(pictures)
    q = np.pad(((a >= 2).astype(np.uint8) + (a >= 4)).astype(np.uint64), ((30, 30), (4, 30)))
    one, two = hashes(q, *CREDITS_SMALL), hashes(q, *CREDITS_BIG)
    lines = []
    for foot, text in json.load(open(FOLDER + '/credits.json')):
        ink = (a[foot - 22:foot + 1] >= 3).any(0)
        x = np.where(ink)[0]
        lines.append((foot, text, ink, int(x[0]), int(x[-1])))
    letters = sorted({c for l in lines for c in l[1]} - {' '})
    number = {c: i for i, c in enumerate(letters)}
    w = np.array([16. if c.isupper() else 6. if c in 'iljtfr' else 14. if c in 'mw' else 9. for c in letters])
    for _ in range(12):
        rows, b, placed = [], [], []
        for foot, text, ink, first, last in lines:
            widths = dict(zip(letters, w))
            words = text.split(' ')
            layer = place_words(text, ink, first, widths, lambda g: g, 1e9, lambda off, g: off * off * .1 + max(0, 7 - g) * 2)
            end = min(layer, key=lambda s: layer[s][0] + (last + 1 - s - sum(widths[c] for c in words[-1])) ** 2 * .1)
            starts = [*layer[end][1], end]
            for k, (word, s) in enumerate(zip(words, starts)):
                e = (starts[k + 1] if k + 1 < len(starts) else last + 1) - 1
                while not ink[e]:
                    e -= 1
                row = np.zeros(len(letters))
                for c in word:
                    row[number[c]] += 1
                rows.append(row)
                b.append(e - s + 2)
                placed.append((foot, word, s, e + 1))
        m, b, weight = np.array(rows), np.array(b), np.ones(len(b))
        for _ in range(15):
            x = w + np.linalg.lstsq(np.vstack([m * weight[:, None], .5 * np.eye(len(letters))]), np.concatenate([(b - m @ w) * weight, np.zeros(len(letters))]), rcond=None)[0]
            weight = 1 / np.maximum(abs(m @ x - b), 1) ** .5
        w = x
    spots = []
    for foot, word, s, e in placed:
        wide = np.array([w[number[c]] for c in word])
        for c, x in zip(word, s + np.concatenate([[0], np.cumsum(wide * (e - s + 1) / wide.sum())[:-1]])):
            spots.append([c, foot, int(np.floor(x + .5)), word])
    # A letter is always the same picture: the place near by where most of the same letters look the same.
    at = lambda foot, x: int(one[foot - CREDITS_UP + 30, x + 4])
    for _ in range(3):
        near = collections.defaultdict(collections.Counter)
        for c, foot, x, _ in spots:
            for k in range(-4, 5):
                near[c][at(foot, x + k)] += 1 / (1 + abs(k) * .15)
        for spot in spots:
            c, foot, x, _ = spot
            spot[2] = x + max(range(-4, 5), key=lambda k: near[c][at(foot, x + k)] if at(foot, x + k) else 0)
    small, big, steps = {}, {}, collections.defaultdict(list)
    for c, foot, x, word in spots:
        if c in 'OCQ':  # their left sides are the same
            big[int(two[foot - CREDITS_UP + 30, x + 4])] = c
            c = MORE
        assert small.setdefault(at(foot, x), c) == c, (word, c)
    for p, q in zip(spots, spots[1:]):
        if p[1] == q[1] and p[3] == q[3] and 0 < q[2] - p[2] < 30:
            steps[p[0]].append(q[2] - p[2])
    for c in steps:
        w[number[c]] = np.median(steps[c])
    return small, big, dict(zip(letters, w))


def packed(small, big, widths):
    """As Letters::read in native/films.h wants it: Latin 1, and 0x85 for three dots."""
    code = lambda s: sum((0x85 if c == '…' else ord(c)) << 8 * i for i, c in enumerate(s))
    widths = {c: v for c, v in widths.items() if c != ' '}
    o = struct.pack('<I', len(widths)) + b''.join(struct.pack('BB', code(c), min(255, max(0, round(float(v) * 8)))) for c, v in sorted(widths.items()))
    for table in (small, big):
        assert all(len(v) <= 2 for v in table.values())
        o += struct.pack('<I', len(table)) + b''.join(struct.pack('<Q', k << 16 | code(v)) for k, v in sorted(table.items()))
    return o


if __name__ == '__main__':
    tables = book(), credits()
    data = b''.join(packed(*t) for t in tables)
    open(OUT, 'wb').write(data)
    print([(len(t[0]), len(t[1])) for t in tables], len(data), 'bytes')
