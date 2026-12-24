#!/usr/bin/env python3
"""Rebuild d-drops.json: clearance items that stores marked down again in the last week.

A drop only counts when the same store lowers its own price. Averages move whenever another store joins the
list, so they are never used. Yesterday's prices are kept in a small memory file between runs (scrambled keys,
never published). The result says how many stores, not which ones, and holds no item numbers.

  python3 tools/drops.py --memory .memory/drops.json.gz
"""
import argparse, collections, concurrent.futures as cf, datetime as dt, gzip, hashlib, io, json, math, os, re, sys
from PIL import Image
from deals import FEED, PHOTO, bound_words, get, look, tidy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'd-drops.json')
NEAR = 'https://penny.mstep.org/data/near/%s.json'
STATES = ('AK AL AR AZ CA CO CT DC DE FL GA GU HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT NC ND NE NH NJ NM NV '
          'NY OH OK OR PA PR RI SC SD TN TX UT VA VI VT WA WI WV WY').split()
DAYS, MIN_STORES, SHOWN = 7, 3, 24
day = lambda d: dt.date.fromisoformat(d).toordinal()
iso = lambda n: dt.date.fromordinal(n).isoformat()


def dashed(p):
    return f'{p[:8]}-{p[8:12]}-{p[12:16]}-{p[16:20]}-{p[20:]}'


def read(files):
    """{(store, item): (price, regular, day read)}, {item: (name, photo)} from the state lists."""
    prices, items = {}, {}
    for d in files:
        items.update({i: (v[1], v[2]) for i, v in d['items'].items() if len(v) > 2 and v[2] and len(v[2]) == 32})
        for store, lists in d['stores'].items():
            for x in lists[0]:
                prices[store, x[0]] = (x[1], x[2], day(x[5]))
    return prices, items


def remember(memory, prices):
    """Compare with the last price read at the same store. A memory row is [price, day read, price before, day it dropped]."""
    newest = max(p[2] for p in prices.values())
    for (store, item), (now, _, read_on) in prices.items():
        k = hashlib.sha256(f'{store}/{item}'.encode()).hexdigest()[:14]
        was = memory.get(k)
        if not was or now > was[0]:
            memory[k] = [now, read_on, 0, 0]
        elif now < was[0]:
            big = was[0] - now >= 50 and now < was[0] * .95
            before = was[2] if was[2] and read_on - was[3] <= DAYS else was[0]
            memory[k] = [now, read_on, before, read_on] if big else [now, read_on, was[2], was[3]]
        else:
            was[1] = max(was[1], read_on)
    for k in [k for k, v in memory.items() if newest - v[1] > 21]:
        del memory[k]
    return newest


def cuts(memory, prices, newest):
    """{item: (stores, before, now, day)}, using the one pair of prices most stores share, so every number shown is real."""
    pairs = collections.defaultdict(lambda: collections.defaultdict(list))
    for (store, item), (now, _, _) in prices.items():
        m = memory[hashlib.sha256(f'{store}/{item}'.encode()).hexdigest()[:14]]
        if m[2] and newest - m[3] <= DAYS and now > 1:  # penny items are for members only
            pairs[item][m[2], now].append(m[3])
    out = {}
    for item, p in pairs.items():
        (before, now), days = max(p.items(), key=lambda x: (len(x[1]), x[0][0] - x[0][1]))
        if len(days) >= MIN_STORES:
            out[item] = (len(days), before, now, max(days))
    return out


def plain(name, bound):
    """(readable name, what it is, how good a pick it makes). Falls back to the store's own words, cut before the extras."""
    t = tidy(name, bound)
    if t:
        return t[0], t[1], 1.7
    n = re.sub(r'[™®©]', '', name).replace('’', "'")
    n = re.sub(r'\s*\([^)]*\)?', '', n)
    n = re.split(r'\s+[-–]\s+|\s+with\s+|\s+w/|\s+for\s+|\s+compatible\s+', n)[0].strip(' ,.-')
    short = re.split(r',\s+|\s+in\s+(?=[A-Z])|\s+and\s+', n)[0]
    n = short if len(short) >= 18 else n
    fits = len(n) <= 64 and len(n.split()) > 2 and not re.search(r'\b(?:parts?|in\.?|ft\.?)$|\d$', n, re.I)
    return n, ' '.join(n.lower().split()[-2:]), 1 if fits else 0


def same_id(name, photo):
    """The id the page gives this item when it loads the full list, so both lead to one item page."""
    h = 7
    units = name.encode('utf-16-le')
    for i in range(0, len(units), 2):
        h = (h * 31 + units[i] + 256 * units[i + 1]) % 2 ** 32
    d, s = h, ''
    while d:
        d, r = divmod(d, 36)
        s = '0123456789abcdefghijklmnopqrstuvwxyz'[r] + s
    return 'hd-' + photo[:8] + (s or '0')


def build(found, items, feed, old, newest, photos=None):
    at = {f: i for i, f in enumerate(feed['fields'])}
    listed = {}
    for v in feed['items']:
        listed.setdefault(v[at['photo']], v)
    bound = bound_words([v[at['name']] for v in feed['items']])
    rows = {}
    for r in old:  # last week's drops stay while the item is still listed at that price or lower
        v = listed.get(r[8].replace('-', ''))
        if v and newest - day(r[7]) <= DAYS and v[at['lowest_c']] <= r[4]:
            rows[r[8]] = (plain(v[at['name']], bound)[2], r[:9])
    measured = {r[8]: r[9:11] for r in old}
    for item, (n, before, now, when) in found.items():
        name, photo = items.get(item, ('', ''))
        v = listed.get(photo)
        if not v or not 1 < v[at['lowest_c']] <= v[at['common_c']] < v[at['usual_c']] or before >= v[at['usual_c']]:
            continue
        raw = re.sub(r'[™®©]', '', v[at['name']]).strip()
        pic = dashed(photo)
        good = plain(raw, bound)
        rows[pic] = good[2], [same_id(raw, photo), good[0], v[at['usual_c']], before, now, n, good[1], iso(when), pic]
    score = lambda x: x[0] * math.log10(x[1][5] + 2) * (1 - x[1][4] / x[1][3]) * (1 + .5 * math.log10(max(x[1][3] - x[1][4], 50) / 50))
    many, picked = collections.Counter(), []
    for good, r in sorted(rows.values(), key=score, reverse=True):
        kind, brand = r[6].split()[-1].rstrip('s'), ' ' + r[1].split()[0].lower()
        if not good or many[kind] >= 2 or many[brand] >= 2 or many[r[1]]:
            continue
        many[kind] += 1
        many[brand] += 1
        many[r[1]] += 1
        picked.append(r)
        if len(picked) == SHOWN + 4:
            break

    def photo(r):
        if r[8] in measured:
            return measured[r[8]]
        try:
            f = photos and os.path.join(photos, r[8] + '.jpg')
            raw = open(f, 'rb').read() if f and os.path.exists(f) else get(PHOTO % r[8])
            if f and not os.path.exists(f):
                open(f, 'wb').write(raw)
            im = Image.open(io.BytesIO(raw))
            return look(im)[1::-1] if im.size == (600, 600) else None
        except Exception as e:
            print('no photo:', r[1], type(e).__name__, file=sys.stderr)
    with cf.ThreadPoolExecutor(8) as pool:
        seen = list(pool.map(photo, picked))
    out = []
    for r, p in zip(picked, seen):
        if p and len(out) < SHOWN:
            v = listed[r[8].replace('-', '')]
            out.append(r[:9] + [p[0], p[1], v[at['lowest_c']], v[at['common_c']], v[at['stores']], v[at['since']]])
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--memory', required=True)
    a.add_argument('--photos')
    a = a.parse_args()
    feed = json.loads(get(FEED))
    if (dt.date.today() - dt.date.fromisoformat(feed['made'][:10])).days > 7:
        sys.exit('kept the old list: the clearance list is too old')

    def state(s):
        try:
            return json.loads(get(NEAR % s))
        except Exception as e:
            print('no list for', s, type(e).__name__, file=sys.stderr)
    with cf.ThreadPoolExecutor(6) as pool:
        files = [d for d in pool.map(state, STATES) if d and d.get('stores')]
    if len(files) < 40:
        sys.exit(f'kept the old list: only {len(files)} state lists loaded')
    prices, items = read(files)
    memory = {}
    if os.path.exists(a.memory):
        memory = json.loads(gzip.open(a.memory).read())
    first = not memory
    newest = remember(memory, prices)
    os.makedirs(os.path.dirname(a.memory) or '.', exist_ok=True)
    with gzip.open(a.memory, 'wt') as f:
        json.dump(memory, f, separators=(',', ':'))
    old = json.load(open(OUT))['items'] if os.path.exists(OUT) else []
    save(build(cuts(memory, prices, newest), items, feed, old, newest, a.photos), feed['made'])
    print(len(prices), 'store prices compared' + (', first reading, nothing to compare with yet' if first else ''))


def save(rows, made):
    text = json.dumps({'made': made, 'items': rows}, ensure_ascii=False, separators=(',', ':')).replace('],["', '],\n["') + '\n'
    if re.search(r'"\d{6,}"', text):
        sys.exit('kept the old list: it held something that looks like an item number')
    open(OUT, 'w').write(text)
    print(len(rows), 'price drops,', len(text) // 1024, 'KB')


if __name__ == '__main__':
    main()
